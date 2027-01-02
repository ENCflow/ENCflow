# estuary_compound — A flood, a storm surge, high waves and a tsunami overlapping at one river mouth

English mirror of [examples/estuary_compound/README.md](../README.md).

On the day of a typhoon, the river flood, the storm surge and the high waves all gather at the river mouth at the same
time. After an earthquake, a tsunami runs up the river. This example takes a simple river mouth, where one river flows into
the sea across a straight beach, puts these in and takes them out one at a time, and looks at how the water level and the
waves differ from the sum of the separate results.

The flood, the storm surge and the tsunami enter as boundary conditions of the shallow water flow, and the high waves
through the coastal wave field (`fn_wavefield`). The water level and the currents made by the waves, and the waves changed
by the currents, are solved in the same computation. It is the computation of "the example river mouth" in the primer
[Waves and currents on the coast](../../../docs/en/users_guide/coastal_waves.md); the shape and the forcing were chosen for
the explanation. It is not a particular river mouth.

**Summary of the results**

- **The river stands lower than the sum.** With flood, surge and high waves together, the water level 1.5 km upstream of the
  mouth is 2.0 m. Adding the separate rises gives 2.9 m.
- **The surge lets high waves onto the beach and into the river.** When the sea stands 1.5 m higher, the wave heights near
  the shore and in the river nearly double. The flood, in contrast, lowers the waves that enter the river.
- **The deeper the river, the farther up a tsunami goes, and here the result is higher than the sum.** When a flood and a high
  tide coincide, the highest level 3 km upstream of the mouth is 3.8 m. Adding the rise by the tsunami in the
  river without flow to the level on the day of the flood and the high tide gives only 3.0 m.
- **Solving the waves again only at long intervals makes a numerical swaying grow.** With 300 s, the level at the mouth sways by
  0.09 m with a period of 10 minutes, and eddies line up beside the jet. With 60 s it settles in about 40 minutes.
- **The steep front of the tsunami gets a viscosity that acts only there.** Without it, a numerical spike stands on the front, and
  the highest level comes out 0.5–0.6 m too high from 2 km upstream of the mouth.
- **What it was compared with**: the levels under a flood, and under a flood and a surge, agree within 0.02 m with a
  one-dimensional equation. The highest level of the tsunami running up the river in flood agrees within 0.05 m with a trial
  computation by another numerical method. The results with waves have been compared neither with theory nor with measurements.

**Contents**

- [How they overlap](#how-they-overlap)
- [Set-up of the computation](#set-up-of-the-computation)
- [How to run](#how-to-run)
- [Results: flood, storm surge and high waves](#results-flood-storm-surge-and-high-waves)
- [Results: a tsunami running up the river](#results-a-tsunami-running-up-the-river)
- [Checks with changed settings](#checks-with-changed-settings)
- [What this model cannot represent and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Related documents](#related-documents)

## How they overlap

- **Flood and storm surge**: a high sea makes the river deeper, and the same discharge can flow with a gentler slope of the
  surface. The slope that is needed is inversely proportional to the 10/3 power of the depth (Manning's formula).
- **Storm surge and high waves**: the height of a broken wave is decided by the depth at that place. With more depth, high
  waves reach the places near the shore and the inside of the river.
- **High waves and the level at the mouth**: broken waves push water towards the shore and raise the level (setup). The rise
  is passed on into the river. The deeper the mouth, the less the waves break and the smaller the rise.
- **The flow of the flood and high waves**: waves that run against a current shorten and steepen, and break in front of the
  mouth.
- **A tsunami and the depth of the river**: the shallower the water, the more strongly the friction of the bed acts. The
  deeper the river, the less the tsunami weakens on its way up.

## Set-up of the computation

![Set-up](figs/setup.svg)

- **Shape**: the beach has a slope of 1/50 and becomes flat at a depth of 12 m. The river is 100 m wide. Its bed lies 2 m below
  the usual sea level at the mouth and rises upstream at 1/2000. Seaward of the shoreline a channel continues for 100 m, to
  the point where the sea bed is as deep as the river bed.
- **Grid**: 10 m, time step 0.5 s. The runs with a surge and high waves cover the river up to 1.7 km upstream, the tsunami
  runs up to 6 km.
- **Roughness**: Manning's n = 0.025.
- **Flood**: 400 m³/s enter at the upstream end of the river, increased over 10 minutes and then held.
- **Storm surge and high tide**: the level of the column of cells along the seaward edge is held at 1.5 m for the surge and at
  1.0 m for the high tide. Sea and river stand at that level from the start, because raising the level during the run makes
  the river sway for a long time.
- **High waves**: irregular waves with a significant wave height of 3 m and a representative period of 10 s enter at a right
  angle to the shore from the seaward edge (depth 12 m). They are solved again every 60 s with the depth and the velocity of
  that time.
- **Coupling of waves and flow**: the waves push the flow (`wf_flow = 2`) and the flow changes the waves (`f_wf_current = 1`).
  `wf_break_visc = 1`, by which the turbulence of breaking waves mixes the flow sideways (as strong as the default of
  XBeach), and a background eddy viscosity of 0.05 m²/s are included.
- **Tsunami**: after 60 minutes, when the river has settled, the level at the seaward edge is raised by 2 m and lowered again
  within 10 minutes, as a single crest of a sine. The initial surface of the river is the shape given by the one-dimensional
  equation.
- **Viscosity at the front of the tsunami**: the front of a tsunami running up a river becomes a steep step (a bore). In the tsunami
  cases a viscosity acts only at the front of the step (`f_bore_visc = 1`, used together with `f_adaptive_runge = 0`).
- **North and south ends of the beach**: sides that assume the same coast goes on outside for the waves (`wf_bc_side = 2`),
  walls for the flow. In the cases with high waves the flow beside the walls is weak (up to 0.11 m/s in the mean over the last
  20 minutes), and no seaward current forms along them.

There are 10 main cases.

| Case | Flood | Sea level offshore | High waves | Tsunami |
|---|---|---|---|---|
| `flood` | 400 m³/s | 0 m | — | — |
| `waves` | — | 0 m | 3 m, 10 s | — |
| `flood_surge` | 400 m³/s | 1.5 m | — | — |
| `flood_waves` | 400 m³/s | 0 m | 3 m, 10 s | — |
| `surge_waves` | — | 1.5 m | 3 m, 10 s | — |
| `all` | 400 m³/s | 1.5 m | 3 m, 10 s | — |
| `ts` | — | 0 m | — | 2 m |
| `ts_flood` | 400 m³/s | 0 m | — | 2 m |
| `ts_tide` | — | 1.0 m | — | 2 m |
| `ts_all` | 400 m³/s | 1.0 m | — | 2 m |

The case with the surge alone is not computed: the water does not move and the level is 1.5 m everywhere.

There are 6 cases for checks, each changing one thing in `all` or `ts_all`: `all_dt300` (the waves are solved again every
300 s; `dt_wave = 300`), `all_nomix` (no mixing; `wf_break_visc = 0`), `all_1way` (the flow does not change the waves;
`f_wf_current = 0`), `ts_all_novisc` (no viscosity at the front of the tsunami: `f_bore_visc = 0`, with
`f_adaptive_runge = 1`, which recomputes in four stages where the discharge changes abruptly), and `all_dx20` and
`ts_all_dx20` (20 m grid).

`param.txt` (case `all`) and `param_ts_all.txt` (case `ts_all`) are the annotated templates. The `param_<case>.txt` of the
other cases are written by `make_init.py`, which replaces lines of them.

## How to run

```bash
cd examples/estuary_compound
make                        # links, and the input and settings of all cases (make_init.py)
make run                    # the 10 main cases one after another (about 2 hours on one thread)
make check                  # the 6 cases for checks (about 1 hour on one thread)
python3 plot_results.py en  # figures in en/figs/ (without the argument: Japanese figures in figs/ and the tables; setup.svg can be drawn before the runs)
```

A single case is run by `./encflow param.txt` (case `all`). It takes about 11 minutes on one thread and about 3 minutes on 4 threads.
On one thread, the other cases take 5 to 10 minutes without high waves and 15 to 25 minutes with them.

## Results: flood, storm surge and high waves

Water levels and wave heights are means of the last 20 minutes. In the cases with river flow the river level sways by
less than 0.01 m during this time. Without river flow (`waves` and `surge_waves`) the swaying from the start of the run dies out
slowly, and 0.04 m and 0.06 m remain.

### Water level of the river

![Water level along the river and the rise added by the surge and by the waves](figs/levels.svg)

(a) Water level along the axis of the river. The circles are the one-dimensional equation. (b) The rise added by the surge and by
the high waves. Dashed: each of them alone; solid: on top of the river in flood.

| Case | At the mouth | 0.5 km upstream | 1 km upstream | 1.5 km upstream |
|---|---|---|---|---|
| `flood` (flood only) | 0.02 m | 0.46 m | 0.80 m | 1.11 m |
| `waves` (high waves only) | 0.25 m | 0.26 m | 0.26 m | 0.26 m |
| `flood_waves` | 0.30 m | 0.63 m | 0.91 m | 1.18 m |
| `flood_surge` | 1.50 m | 1.57 m | 1.66 m | 1.77 m |
| `surge_waves` | 1.64 m | 1.71 m | 1.71 m | 1.71 m |
| **`all` (all three)** | **1.68 m** | **1.82 m** | **1.90 m** | **1.99 m** |
| flood only + surge 1.5 m + high waves only | 1.77 m | 2.22 m | 2.57 m | 2.87 m |

- **The difference from the sum grows upstream.** It is 0.09 m at the mouth and 0.88 m at 1.5 km upstream. The
  level at the mouth is set by the sea, but upstream it is made by the slope of the surface.
- **The part that the surge adds to the river decreases upstream.** On top of the flood it is 0.86 m at 1 km
  upstream and 0.66 m at 1.5 km.
- **The high waves raise the level at the mouth too.** The rise is 8 % of the wave height offshore (0.25 m) and is
  passed on to the inside of the river at almost the same height. When the surge makes the mouth deeper, the rise at the mouth drops
  to 5 % (0.14 m). In measurements at 8 river mouths it was 10–15 % at narrow, shallow mouths and 2–4 % at
  deep, wide ones.[^nguyen07]
- **The rise at the water's edge of the beach is 0.42 m** (`waves`). A formula from measurements on a natural beach[^gt81] gives
  about 0.5 m.

### Waves and flow

![Wave height and flow around the river mouth](figs/waves.webp)

The colours are the significant wave height, the arrows the flow. The dashed line is the usual shoreline.

![Wave height on the beach and along the axis of the river](figs/wave_profiles.svg)

(a) Wave height on the beach more than 300 m away from the axis of the river. (b) Wave height along the axis of the river.

| Case | Beach, 50 m offshore | At the mouth | In the river, 100 m upstream | In the river, 500 m upstream |
|---|---|---|---|---|
| `waves` (high waves only) | 0.97 m | 1.27 m | 0.87 m | 0.57 m |
| `flood_waves` | 0.97 m | 1.05 m | 0.64 m | 0.39 m |
| `surge_waves` | 1.81 m | 2.04 m | 1.53 m | 0.80 m |
| **`all` (all three)** | **1.81 m** | **1.98 m** | **1.42 m** | **0.69 m** |

- **With the surge, the waves reach the shore.** 200 m seaward of the usual shoreline the height only changes from 2.5 m to
  3.0 m, but 10 m seaward it goes from 0.4 m to 1.4 m, because the depth increases by a larger factor where
  the water is shallow.
- **The flood lowers the waves that enter the river.** The flow at the mouth is 1.7 to 2.0 m/s. That is slower than the speed that
  stops waves with a period of 10 seconds (2.6 m/s in 2 m of water), so the waves are not stopped; they grow higher in front of the
  mouth and break there. 200 m seaward of the mouth they are 0.1 m higher than in `waves`, without the flow.
- **When all three coincide, the surge wins.** It increases the depth and slows the flood down to 1.2 m/s. The waves in the river
  (100 m upstream) are 1.6 times as high as with high waves alone.
- **Even without river flow, a current runs offshore through the channel in front of the mouth.** 50 m seaward of the mouth it is
  0.45 m/s (`waves`) and 0.56 m/s (`surge_waves`). The level at the water's edge is 0.2–0.3 m higher on the beach than at the mouth,
  so water gathers in the channel from both sides and runs out to sea. A rip current works in the same way.

## Results: a tsunami running up the river

![A tsunami running up the river](figs/tsunami.svg)

(a) Highest water level; the dashed lines are the levels just before the tsunami enters. (b) The rise added by the tsunami. Where the
bed was dry before (upstream of 4 km in the river without flow) it is the depth above the bed. (c) The level 3 km upstream of the
mouth against time.

The highest level is the output of the maximum depth of each cell (`H9999`) plus the height of the river bed. The rise above the level
just before the tsunami is as follows.

| Case | At the mouth | 1 km upstream | 2 km upstream | 3 km upstream | 4 km upstream | 5 km upstream |
|---|---|---|---|---|---|---|
| `ts` (no river flow, usual sea level) | 2.63 m | 1.77 m | 1.33 m | 0.95 m | 0.66 m | does not arrive |
| `ts_flood` (flood) | 2.68 m | 1.90 m | 1.58 m | 1.22 m | 0.82 m | 0.43 m |
| `ts_tide` (high tide) | 2.68 m | 1.97 m | 1.67 m | 1.34 m | 1.02 m | 0.79 m |
| **`ts_all` (flood and high tide)** | **2.70 m** | **2.22 m** | **1.95 m** | **1.72 m** | **1.40 m** | **1.06 m** |

- **At the mouth all cases are almost the same.** A tsunami of 2 m offshore grows to 2.6–2.7 m on the shoaling beach and enters the
  river.
- **The farther upstream, the more the depth of the river matters.** With flood and high tide together, the rise 3 km upstream is
  1.8 times that in the river without flow. Even 5 km upstream, where the tsunami does not arrive in `ts`, the river
  rises by 1 m.
- **A sum underestimates.** The level 3 km upstream just before the tsunami is 2.05 m. Adding the rise of 0.95 m in the
  river without flow gives 3.0 m, but the computation gives 3.8 m.
- **The highest level is higher upstream.** In `ts_all` it is 3.70 m at the mouth and 4.04 m at 5 km upstream, because the
  surface of the river in flood already rises upstream.
- **Another numerical method gives the same levels.** The highest levels in the river in `ts_flood` agree within 0.05 m with a trial
  computation by a method that carries a bore as a sharp step (a finite-volume method; developer.md §283).

## Checks with changed settings

The settings of the cases `all` and `ts_all` are changed one at a time to see how much the results move.

### Interval at which the waves are solved again

![Water level at the mouth against time with the waves solved again every 60 s and every 300 s](figs/sway.svg)

Every `dt_wave` the waves are solved again with the depth and the velocity of that time, and until the next solution the same force
pushes the flow. In `all_dt300` (300 s) waves and flow swing to and fro from one solution to the next. The level at the mouth sways
with a period of 10 minutes, twice the interval, and the swaying grows towards the end. In `all` (60 s) the first swaying is gone after
about 40 minutes.

The computation takes only about 20 % longer, because once the flow has settled a solution ends after a few iterations. When waves and
flow are coupled both ways, shorten the interval, and check that the time series shows no swaying with a period of twice `dt_wave`.

### Mixing, coupling and grid

![Flow around the mouth with changed settings](figs/settings.webp)

The flow at the end of the runs.

| Case | Level at the mouth | Level 1.5 km upstream | Wave height at the mouth | Wave height 100 m upstream | Range of the swaying |
|---|---|---|---|---|---|
| `all` | 1.68 m | 1.99 m | 1.98 m | 1.42 m | 0.002 m |
| `all_dt300` (solved again every 300 s) | 1.68 m | 1.98 m | 1.5–1.8 m | 0.8–1.4 m | 0.093 m |
| `all_nomix` (no mixing) | 1.68 m | 1.98 m | 1.95 m | 1.41 m | 0.006 m |
| `all_1way` (the flow does not change the waves) | 1.68 m | 2.00 m | 1.81 m | 1.54 m | 0.002 m |
| `all_dx20` (20 m grid) | 1.67 m | 1.98 m | 1.89 m | 1.42 m | 0.001 m |

- **With the interval of 300 s the wave height swings between two values from one solution to the next** (the ranges in the table).
  The mean level of the river differs from that of `all` by only 0.01 m.
- **Without mixing (`all_nomix`) the levels and the wave heights hardly change.** A small swaying remains in the jet, however, and
  the waves need 3 times as many iterations.
- **If the flow does not change the waves (`all_1way`), the waves come out too low at the mouth and too high in the river,** because
  the growing and breaking of waves that meet a current is missing. 500 m upstream they are 1.03 m high, 1.5 times
  as high as in `all` (0.69 m).
- **On a 20 m grid (`all_dx20`) the river level differs by no more than 0.01 m.** The wave height at the mouth is 0.1 m lower. The
  highest levels of the tsunami differ by no more than 0.02 m (`ts_all_dx20`).

### Viscosity at the front of the tsunami

![Water surface at the front of the tsunami and the highest water level with and without the viscosity at the front](figs/front.svg)

Without the viscosity at the steep front of the tsunami (`ts_all_novisc`), a numerical spike that is higher than the level behind it
stands on the first 1 to 3 cells. The level behind does not change: after 10 minutes the mean from 50 to 200 m behind the front is
3.65 m in both runs.

- **Without the viscosity, the highest level comes out 0.5–0.6 m higher from 2 km upstream.** The spike passes within a few seconds, but
  the output of the maximum depth of each cell (`H9999`) picks it up.
- **Without the viscosity, the front travels faster.** After 10 minutes it is 50 m farther up the river (2 % of the distance it has
  run up the river).
- **Within 1 km of the mouth the difference is no more than 0.08 m,** because the front of the tsunami is not steep yet.

How the viscosity at the front works and how to use it is explained in
[ENC grid and time integration](../../../docs/en/users_guide/encgrid.md) §6.5.

## What this model cannot represent and the limits of accuracy

- **The overlapped results have not been verified.** They were compared only with the one-dimensional equation for the level under a
  flood and a surge and with the range of the measured setup. They have not been compared with field records of the waves and the
  level on a day when all three coincided.
- **Single waves are not solved.** There is no run-up, no overtopping and no slow oscillation of the level (infragravity waves). There
  is one representative wave period, so the current does not stop only the short waves.
- **The waves in the river come out high,** because the weakening of the waves by bed friction (`wf_fw`) is left at its default
  of 0.
- **The wind of the typhoon is not included.** It neither builds up waves in the river nor piles up water.
- **The difference in weight between fresh and salt water is not included.** Sea water that creeps in along the river bed is added
  with `fn_salt`.
- **The river bed does not move.** A real flood washes away the bar at the mouth and changes the depth, the way the waves enter and the
  water level.
- **The tsunami is hydrostatic.** Bores whose front splits into a train of short waves do not appear. The tsunami has only one crest,
  and because the level at the seaward edge is prescribed, the waves that return offshore bounce back there. They bounce back at the
  upstream end of the river too (6 km from the mouth), so no values are shown beyond 5 km.
- **A little of the spike at the front of the tsunami remains even with the viscosity.** In `ts_all`, which has the viscosity at the
  front, the front after 10 minutes is about 0.1 m higher than the level behind it (about 5 % of the height of the step).
- **The river banks are high enough that the water does not spill over.** The lowering of the level by flooding of the land is not
  included.

## References

[^nguyen07]: Nguyen, X. T., Tanaka, H. and Nagabayashi, H. (2007): Wave setup at river and inlet entrances during the low pressure system in 2006. *Proceedings of Coastal Engineering, JSCE*, 54, 321–325. doi:10.2208/proce1989.54.321. (from the abstract)
[^gt81]: Guza, R. T. and Thornton, E. B. (1981): Wave set-up on a natural beach. *Journal of Geophysical Research*, 86(C5), 4133–4137. doi:10.1029/JC086iC05p04133. (from the abstract; rise at the water's edge = 0.17 × significant wave height offshore)

## Related documents

- Primer [Waves and currents on the coast](../../../docs/en/users_guide/coastal_waves.md) (explanations that use the river mouth of
  this example)
- [Coastal wave field](../../../docs/en/users_guide/wavefield.md) (force of the waves `wf_flow`, change of waves by currents
  `f_wf_current`, mixing `wf_break_visc`)
- [ENC grid and time integration](../../../docs/en/users_guide/encgrid.md) (the spike at the front of a bore and the viscosity
  that acts only there, `f_bore_visc`)
- [Boundary conditions](../../../docs/en/users_guide/boundary.md) (prescribed water-level cells, segment inflow)
- Example [coastal_compound_flood](../../coastal_compound_flood/en/README.md) (flooding of a town where heavy rain, a storm surge and a
  high water table overlap)
- Example [rip_current](../../rip_current/en/README.md) (rip currents that change with the coupling of waves and flow)
- Example [tsunami_meander](../../tsunami_meander/en/README.md) (comparison with flume experiments of bores running up a river)
- Tests [test/wfcurrent](../../../test/wfcurrent/en/README.md) (setup and longshore current),
  [test/wfdoppler](../../../test/wfdoppler/en/README.md) (waves against a current) and
  [test/borefront](../../../test/borefront/en/README.md) (bores carried by a uniform flow and the viscosity at their front)
- developer.md §283 (causes of the spike at the front of bores, and the trial computation by another numerical method; Japanese)
