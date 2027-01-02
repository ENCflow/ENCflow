> English mirror of docs/validation.md. The Japanese file is the master copy.

# Verification and validation

[User's guide index](users_guide.md) | [List of verification cases](../../test/README.en.md) | [List of examples](../../examples/README.en.md)

This page lists, field by field, what the results of ENCflow have been compared with, how far they agree and where they do not. Each
field has two tables.

- **Compared with analytical solutions and theory** (verification): are the governing equations solved correctly?
- **Compared with experiments and field observations** (validation): how far can those equations represent the real phenomenon?

After the tables come the cases that only check conservation or a property, and the examples that have nothing to compare with yet. If
the phenomenon you want to compute is in neither table, its computation has not been confirmed yet.

> **About this list**: the verification and validation work listed here is carried out in collaboration with AI agents. Care is taken to
> avoid mistakes, but the work has not been formally peer reviewed. When you set up and run your own case, use this list as a reference for
> how to configure it and for a rough idea of the accuracy to expect.

**Contents**

- [How to read the tables](#how-to-read-the-tables)
- [Summary by field](#summary-by-field)
1. [Shallow water, channels and inundation](#1-shallow-water-channels-and-inundation)
2. [Runoff, evapotranspiration and snow](#2-runoff-evapotranspiration-and-snow)
3. [Groundwater and the fresh–salt two-layer model](#3-groundwater-and-the-freshsalt-two-layer-model)
4. [Structures and urban drainage](#4-structures-and-urban-drainage)
5. [Tsunamis, bores and non-hydrostatic waves](#5-tsunamis-bores-and-non-hydrostatic-waves)
6. [Coastal waves, currents and littoral drift](#6-coastal-waves-currents-and-littoral-drift)
7. [Sediment and landform change](#7-sediment-and-landform-change)
8. [Debris flows, slope failure and avalanches](#8-debris-flows-slope-failure-and-avalanches)
9. [Driftwood and debris of buildings](#9-driftwood-and-debris-of-buildings)
10. [Water quality](#10-water-quality)
11. [Glaciers, lava and volcanoes](#11-glaciers-lava-and-volcanoes)
12. [Nesting, external coupling, and input and output](#12-nesting-external-coupling-and-input-and-output)

## How to read the tables

Checking a numerical computation involves two different questions[^ver][^val].

| | Verification | Validation |
|---|---|---|
| Question | Are the governing equations solved correctly? | How far can those equations represent the real phenomenon? |
| Compared with | Analytical solutions, theoretical values, independently made computations | Experiments, field observations |
| What it shows | Mistakes in the program, size of the discretisation error | The actual difference, including the errors of simplified equations, coefficients and input |
| What it does not show | Whether the equations fit the phenomenon | Which of these causes the difference, and whether the agreement holds outside the conditions compared |

Either one alone is not enough. Solving the governing equations correctly does not make the result agree with reality if the equations do
not fit the phenomenon. Agreement with an experiment may only mean that two errors cancel. When the canal tracer example
([canal_tracer](../../examples/canal_tracer/en/README.md)), for instance, is computed without the river dispersion (the spreading caused by
the velocity difference over the depth) and without rearranging the discharges that carry the tracer, the peak concentration comes close to
the measurement: numerical diffusion of the grid and too much mixing across the channel hide the missing dispersion. Read a comparison with
an experiment together with whether it still agrees when the grid and the settings change.

The numbers and words in the tables follow these rules.

- **Numbers**: summaries of the README of each case. "0.98 times" is computed ÷ compared value, "+3 %" and "−2 %" are differences from the
  compared value, and "within 1e-6" is a relative difference. Conditions, grids, figures and the literature compared with are behind the links
  in the "Cases" column. Where the numbers differ, those behind the link are right.
- **Independent computation**: the row compares with another program, another solution method or a finer grid, for a problem without an
  analytical solution. Both solve the same equations, so this does not show whether the equations fit the phenomenon.
- **Empirical relation** or **empirical range**: the row compares with a formula or a range that summarises many experiments or observations.
  The underlying data scatter widely, so this is a weaker check than reproducing one experiment.
- **Not judged**: the comparison is only shown and is not part of an automatic verdict. The other rows of verification cases (`test/`) have
  tolerances and an automatic verdict. The values of examples (`examples/`) are records of a run and are not rechecked automatically.
- **Names of settings**: a value written with, for example, `f_overfall = 1` was computed with that setting. The value with the default is
  given beside it.
- **Range of agreement**: agreement can be claimed only near the conditions, grids and settings compared. Find a row close to your own
  computation, and where the terrain, depth, velocity or grid spacing differs, do not assume that it agrees.

## Summary by field

An overview of what has been compared.

| Field | Analytical solutions and theory | Experiments and field observations |
|---|---|---|
| [1. Shallow water, channels and inundation](#1-shallow-water-channels-and-inundation) | Dam breaks, uniform flow, drops and weirs, narrow openings in walls, confluences, flow with drag, a flood benchmark (comparison with other models) | Flood from a dam failure (field), dam breaks in a bent channel and at a building, models of a city, a model of a road embankment, breaches of levees (models and field), a forest on a floodplain, tides travelling up a river (field) |
| [2. Runoff, evapotranspiration and snow](#2-runoff-evapotranspiration-and-snow) | Runoff of a V-shaped catchment and of slopes, unsaturated infiltration, storage function method, paddy fields, formulas of evapotranspiration and snowmelt | Infiltration and runoff of forested slopes and small catchments, snow in mountains (field) |
| [3. Groundwater and the fresh–salt two-layer model](#3-groundwater-and-the-freshsalt-two-layer-model) | Bank storage, groundwater mounds, drawdown around a well, tidal response, leaking cutoff walls, freshwater lenses, exchange of salt water, salt wedge in a river mouth | Pumping tests of wells (field), observed tide across the cutoff wall of a subsurface dam, tank experiment of a freshwater lens, observed salt–fresh interface of an island |
| [4. Structures and urban drainage](#4-structures-and-urban-drainage) | Culverts, flooding down stairs, crossings, dam operation, equilibrium of conduits, a surcharged sewer (comparison with other models) | Flume experiments on the discharge of culverts |
| [5. Tsunamis, bores and non-hydrostatic waves](#5-tsunamis-bores-and-non-hydrostatic-waves) | Standing waves, solitary waves, splitting of waves, waves made by a moving sea bed | Run-up of breaking waves, bores in meandering channels, model tsunamis in a harbour, through a forest and up a narrow valley, a dune eroded by a tsunami in a large flume, run-up of a tsunami on an island (field) |
| [6. Coastal waves, currents and littoral drift](#6-coastal-waves-currents-and-littoral-drift) | Shoaling, refraction and breaking, reflection, wave-induced levels and longshore currents, level at a river mouth during a flood, a storm surge and a tsunami, sediment transport formulas | Basin experiments of rip currents and of longshore currents, empirical relation of littoral drift |
| [7. Sediment and landform change](#7-sediment-and-landform-change) | Hillslope creep, weathering, dissolution, bed load and suspended load, bedrock incision, valley spacing | Movable-bed river model, shape of a reservoir delta (observed range) |
| [8. Debris flows, slope failure and avalanches](#8-debris-flows-slope-failure-and-avalanches) | Equilibrium concentration, uniform flow, factor of safety, onset of motion, avalanches, erosion of bedrock | Flume experiment of a fan, empirical relations for breach discharge and avalanche run-out |
| [9. Driftwood and debris of buildings](#9-driftwood-and-debris-of-buildings) | Backwater and capture of driftwood, clogged culverts, loss of trees, probability of ships adrift, lag, collisions and mooring lines of boxes and ships moved one by one | Flume experiments on the backwater of driftwood jams, a wave-basin experiment of boxes carried by a tsunami, models of a ship moored in the back-and-forth flow of a tsunami and of ships adrift in a bay |
| [10. Water quality](#10-water-quality) | Numerical diffusion, dispersion in a river and mixing across it, complete mixing, precipitation and dissolution of salt, washoff | Washoff of street sediment, tracer in a canal (field), spreading of a dye in a large river (field) |
| [11. Glaciers, lava and volcanoes](#11-glaciers-lava-and-volcanoes) | Spreading of an ice dome, spreading and stopping of lava, viscous flow down a slope | Laboratory viscous flow into an obstacle, rate of glacial erosion (measured range) |
| [12. Nesting, external coupling, and input and output](#12-nesting-external-coupling-and-input-and-output) | Discharge transects, waves crossing nested grids, BMI, GeoTIFF | Not applicable |

Most of the experiments and observations are laboratory experiments and scale models. Only eleven examples compare directly with field
observations.

- Flood from the failure of a dam in the US ([teton_dam](../../examples/teton_dam/en/README.md))
- Discharge and scour at the levee breach of a large river ([breach_mississippi](../../examples/breach_mississippi/en/README.md))
- Tides travelling up a river ([delaware_tide](../../examples/delaware_tide/en/README.md))
- Run-up and tide gauge records of a tsunami at an island ([okushiri_tsunami](../../examples/okushiri_tsunami/en/README.md))
- Tracer released in a canal ([canal_tracer](../../examples/canal_tracer/en/README.md))
- Spreading of a dye in a large, gently curving river ([missouri_dye](../../examples/missouri_dye/en/README.md))
- Freshwater lens of an island ([freshlens_island](../../examples/freshlens_island/en/README.md))
- Infiltration and runoff of forested slopes and small catchments ([vz_tani2023](../../examples/vz_tani2023/en/README.md))
- Snow in the mountains of the western US ([snowpack_snotel](../../examples/snowpack_snotel/en/README.md))
- Pumping tests in aquifers of sand and gravel in the US ([pumping_test](../../examples/pumping_test/en/README.md))
- Tide across the cutoff wall of a subsurface dam in Okinawa ([subsurface_dam](../../examples/subsurface_dam/en/README.md))

Floods of catchments caused by rain or snowmelt, flooding of cities (including by tsunamis), debris flows, volcanoes and glaciers have not yet
been compared with field records. Many of these examples simplify the terrain and the forcing to show how things work, and how well they would reproduce a
real disaster is not known. For practical use, compare the results with records of the place in question.

## 1. Shallow water, channels and inundation

Depths and velocities of uniform and gradually varied flow agree with theory to about 1 %. The systematic differences are the front advancing
onto a dry bed (it lags), the depth at the front of bores (too high with the default settings), strong bores oblique to the grid axes (they
lag with the default settings), the discharge over steps higher than the grid spacing (throttled too much with the default settings), the
discharge of narrow V-shaped valleys (somewhat small), the loss at confluences (too small with the default setting), the discharge through
narrow openings in a wall (too large with the default setting, the more so for narrower openings and thinner walls) and the level of rivers only a few cells wide (too high). In the benchmark of the UK Environment Agency,
most flood levels lie within the range of the results of other models that solve the same equations.
Compared with experiments, most depths agree to about 20 %, and the discharge over a road embankment agrees to about 4 % while the
tailwater has no effect. What does not agree is the discharge over an embankment with a high tailwater (too large), the slow flow at the
inside of bends and inside forests, the speed at which the flood of a levee breach spreads, the discharge just after a breach opens (too
large when only its width is given), and the discharge through the breach of a river whose bed is lower than the landside (half the
measured one on ground that cannot erode, and 0.7 times even when sediment transport scours the ground).
Field records of only two floods have been compared: a levee breach on a large river (the discharge through the breach) and a dam failure.
For the dam failure, the leading edge agrees within 46 minutes at 4 of the 5 places 36 to 115 km downstream, but the peak discharge
115 km downstream is about twice the record and comes about 11 hours early. A possible reason is that water which stays on the plain
without moving is not represented (if 0.3 m of water is assumed to stay on the land, the peak is 1.2 times the record).
For the tide travelling up a river, the amplitude of the main constituent (M2) agrees (0.94 times on average over nine stations), but the parts
with short periods (4 and 6 hours) that grow in shallow water and the lag of the diurnal constituents do not.

### Compared with analytical solutions and theory

| Subject | Compared with | Agreement | Cases |
|---|---|---|---|
| Dam break on a wet bed (bore) | Stoker's analytical solution | Distance travelled by the bore +1.2 % (−0.3 to +3.4 % depending on the time step), depth behind it −1.5 %, velocity +1.2 %. Not judged | [test/dambreak](../../test/dambreak/en/README.md) |
| Dam breaks, a river and an oblique uniform flow on cells that are not square | Stoker's analytical solution, the one-dimensional solution with radial symmetry, Manning's formula | Distance of the bore at an aspect ratio of 4: ±1.1 % (plane), −3.2 to +0.3 % (circular; −4.6 to +0.9 % on square cells). River discharge 0.996 times at 8. The uniform flow does not change | [test/rectcell](../../test/rectcell/en/README.md) |
| Bores oblique to the grid axes, and an oblique hydraulic jump | Stoker's analytical solution with a uniform velocity added | `f_advection_diagonal = 1`: bore speed −0.8 to +1.4 %, velocity along the front at most 3.0 % off (of the velocity behind the bore). Default 0: −5.7 to +1.6 %, up to 17 % | [test/obliquebore](../../test/obliquebore/en/README.md) |
| Front of bores carried by a uniform flow, and steady flow over a hump | Stoker's analytical solution with a uniform velocity added, runs without the viscosity | `f_bore_visc = 1`: spike 4–14 % of the jump (33–81 % without), front within 2.6 m after 160 s (`f_adaptive_runge = 1`: up to 48 m ahead). The steady depth does not change | [test/borefront](../../test/borefront/en/README.md) |
| Dam break spreading over a dry bed | Ritter's analytical solution | Centroid of the water within 1.7 %, depth distribution 1.3–2.0 % off. The front lags by 12–18 % (16–30 % with the default `f_front_velocity = 0`) | [test/dryfront](../../test/dryfront/en/README.md) |
| Small humps travelling on a uniform flow | Linear long-wave theory | With `f_time_center = 1` the crests are 1.6–2.2 % low. With the default the crest going downstream is 12 % high and the one going upstream 5 % low | [test/timecenter](../../test/timecenter/en/README.md) |
| Uniform flow in a straight channel | Manning's formula | Depth and velocity within 0.1 % (channels 1 and 5 cells wide) | [test/uniflow](../../test/uniflow/en/README.md) |
| Start of the flow on a uniform slope, and runoff of rain from a steep slope | Exact solution of a flow with only gravity and friction, formula of uniform flow | Velocity within 1.3 % of the uniform flow (9.6 % from an uphill flow). Thin flow within 0.2 % even with long time steps; with `f_adaptive_runge = 1` it can stop | [test/fricstep](../../test/fricstep/en/README.md) |
| Inflow distributed over a river section (segment inflow) | Formula that shares by a power of the depth, one-dimensional hydraulics (level surface across the section) | Shares within 0.001. A sway of the surface falls below 1 mm. Level difference across a compound river: 5 mm in a slow river, 373 mm in a fast one (the distribution becomes uniform) | [test/inflowdist](../../test/inflowdist/en/README.md) |
| Uniform flow along levees, seawalls and paddy ridges (walls on cell boundaries) | Manning's formula | Discharge within 0.011 %, rows next to a wall included, whatever the water behind it. With `f_wall_length = 0`, 0.77–0.82 times in the land rows next to a wall | [test/uniflow](../../test/uniflow/en/README.md) |
| Uniform flow that crosses open (lateral Neumann) edges obliquely | Analytical solution of a flow that decays by bed friction alone | Velocity within 2e-8 m/s, depth unchanged. The head of water leaving a column of prescribed level is 0.021 m too high | [test/stageside](../../test/stageside/en/README.md) |
| Open edge that no valid cell reaches, mouth of a pond, grid of one row | Water at rest, independence of the direction of the mouth, water balance | Depth and velocity do not move, and the same amount remains for every direction of the mouth. Water balance within 1e-7. The amount leaving the mouth is not compared | [test/openside](../../test/openside/en/README.md) |
| Flow and long wave across a periodic boundary that joins the north and south edges | Analytical solution of a flow that decays by bed friction alone, linear standing long wave | Velocity within a relative 3.1e-8, level of the standing wave within 0.6 % of its amplitude. Rotating the grid rows does not change the results | [test/periodic](../../test/periodic/en/README.md) |
| Uniform flow in a river with sloping banks, 4–5 cells wide | Manning's formula (sum over the depths) | Discharge 0.94–1.02 times with a flat bed, 0.67–0.92 times with sloping banks (depth 5–17 % larger). 0.79–0.99 times with the settings that match the edge depth | [test/rivsect](../../test/rivsect/en/README.md) |
| Lateral inflow into a one-cell-wide channel | Ordinary differential equation of spatially varied flow | Depth 0.998–1.000 times. Artificial head loss at a 90° bend 0.000 m | [test/bendloss](../../test/bendloss/en/README.md) |
| Water surface at a free overfall, and position of a hydraulic jump | 1-D theory of critical flow, gradually varied flow and the hydraulic jump | Pond depth ±1.2 %. The shelf before the drop is 4–10 % deeper, and the jump stands 50–112 m (1–2 cells) upstream | [test/brink](../../test/brink/en/README.md) |
| Discharge over weirs and cliffs made of terrain cells | Critical-flow theory | 0.83–1.02 times with `f_overfall = 1` (1.35 for one low step). With the default 0, 0.10–8.55 times, smaller for higher steps | [test/overfall](../../test/overfall/en/README.md) |
| Discharge through narrow openings in a wall (gates, breaches, gaps between buildings) | Independent computation (shallow water on a fine grid) | 0.96–1.06 times with `f_opening_dynamic = 4`, 0.93–1.23 times in walls oblique to the grid. 1.07–1.75 times with the default 3 | [test/gateflow](../../test/gateflow/en/README.md) |
| Overflow of levees, seawalls and paddy ridges (walls on cell boundaries) | Weir formula per unit length of the wall | Within 0.5 % of a value that depends only on the direction; for walls oblique to the grid that value is up to 8 % above the formula. Velocity in the land cells beside the wall within 0.6 % | [test/wallflow](../../test/wallflow/en/README.md) |
| Flow through a levee breached to the ground | Free-overflow formula; energy equation of the flow over a step | Coefficient of falling flow 0.350, as in the formula. Level of submerged flow within 0.026 m. Bed of a channel with a fully breached levee within 0.2 mm of one without a levee | [test/breachflow](../../test/breachflow/en/README.md) |
| Backwater caused by the loss at a confluence (90° and 135°) | 1-D momentum theory; independent computation (finite volumes, 90° only) | 0.33–0.88 times the theory, and 0.14–0.25 m below the independent computation. With `f_opening_dynamic = 4`, 0.68–1.31 times and 0.03–0.06 m below | [test/tjunction](../../test/tjunction/en/README.md)<br>[confluence_backwater](../../examples/confluence_backwater/en/README.md) |
| Reach of a tributary affected by the level of the main river (backwater) | 1-D gradually varied flow equation | Depth within 2 cm. Length of the affected reach within one cell (100 m) | [confluence_backwater](../../examples/confluence_backwater/en/README.md) |
| Cross-channel profile and discharge of flow down a V-shaped valley | Exact solution in which the velocity of each line of cells depends only on its flow depth | Discharge within 1 % with 4 neighbours, 0.84–0.97 times with the default 8 neighbours | [test/vchannel](../../test/vchannel/en/README.md) |
| Thin flow on a steep slope, and onset of bed-load erosion | Analytical solutions of the along-slope and horizontally projected formulas | Depth 1.002–1.004 times. Position where erosion starts +0.5 to +5 % | [test/slopefric](../../test/slopefric/en/README.md) |
| Long wave crossing a steep lake bed, and waves on a thin layer down a slope | Linear long-wave travel time, wave speed of the thin-layer equations | With `f_gravity_correction = 3`, travel time within 0.2–1.0 % and wave speed 1.007 times. With the default 2, travel time up to 1.10 times and wave speed +16 % | [test/steepwave](../../test/steepwave/en/README.md) |
| Spreading of a jet by eddy viscosity, and its reflection at a wall | Analytical solution of the diffusion equation | Largest difference 0.14 % of the initial velocity (0.05 % with half the grid spacing), 0.43 % beside the wall | [test/diffusion](../../test/diffusion/en/README.md) |
| Levels of the depression filling in the pre-processing | Independent computation (the same levels by another method) | Difference 0 | [test/filldep](../../test/filldep/en/README.md) |
| Uniform flow with the drag of vegetation or buildings, and backwater of a forest belt | Balance of forces with the drag, 1-D gradually varied flow equation | Depth and velocity of uniform flow within 1e-4. Height of the backwater within 0.4 % | [test/vegdrag](../../test/vegdrag/en/README.md)<br>[test/bldgdrag](../../test/bldgdrag/en/README.md) |
| Conveyance of channels made from occupancy fractions on a coarse grid | Manning's uniform flow, independent computation (fine grid) | Discharge 0.90–1.03 times for rivers oblique to the grid (1.6–3 cells wide). 0.40–1.03 times when the channel is chosen by 50 % occupancy | [coarse_channel](../../examples/coarse_channel/en/README.md) |
| The ten tests of a flood benchmark (UK Environment Agency) | Independent computations (range of the 6–13 participating shallow water models, Néelz and Pender 2013) | Time of the levels inside the range: 99–100 % (sill, plain, valley, town in a cloudburst), at least 81 % (hollows), 0–100 % (hump, gate, river, sewer). Speeds 34–100 % | [ea_2d_benchmark](../../examples/ea_2d_benchmark/en/README.md) |
| Water passing a sill or a hump, and spreading over a plain | Independent computation (1-D shallow water equations on a fine grid) | Level behind the sill 1 mm off, front on the plain within 1 m (at 390 m). Volume passing the hump +4 %, and +14 % on a finer grid | [ea_2d_benchmark](../../examples/ea_2d_benchmark/en/README.md) |
| Level of a river 92 m wide on a 20 m grid | Independent computation (1-D gradually varied flow) | 0.6–1.3 m high by default, 0–0.7 m with matched edge depths. Without the advection term, 0.1–0.35 m high at 200 m³/s and within the 1-D spread at 600 m³/s | [ea_2d_benchmark](../../examples/ea_2d_benchmark/en/README.md) |

### Compared with experiments and field observations

| Subject | Compared with | What agrees | What does not agree | Cases |
|---|---|---|---|---|
| Dam-break flow in a channel with a 90° bend | Laboratory experiment (Soares Frazão and Zech 2002) | Arrival of the front within 0.11 s at all 7 points. Level at the outer wall 12 mm off on average (mean level 120 mm) | The bore travelling back lags by about 0.3 m, the level at the outer wall after the bend is 16–30 mm low, and the slow flow at the inner wall is half as wide. With the default `f_overfall = 0` the front arrives at 2.2–2.7 times the measured time | [dambreak_bend](../../examples/dambreak_bend/en/README.md) |
| Dam-break flow from a gate hitting a building | Laboratory experiment (Soares-Frazão and Zech 2002, read from the figures of the benchmark report) | Depths around the building 14–18 mm off (rms; mean depths 63–86 mm), velocities 0.12–0.22 m/s off (means 1.1–1.3 m/s) | The hydraulic jump passes the points a few seconds early or late. The discharge through the narrow gate is 1.15 times the measured one, so the reservoir empties too early (a finer grid does not cure it) | [ea_2d_benchmark](../../examples/ea_2d_benchmark/en/README.md) |
| Flood between the buildings of a city | 12 runs of a 1/100 scale model (Testa et al. 2007) | RMSE of the depth at 8 points in the city 0.74–1.32 cm on average (about 20 % of the depth, like the shallow water computations in the literature) | Just below the inlet the depth is 1.2–1.8 times too large. The front is 0.2–1.1 s early. On coarse grids with buildings as porosity, the default drag gives maximum depths 16–30 % low | [toce_urban](../../examples/toce_urban/en/README.md) |
| Compound channel with a forest of cylinders on the floodplain | Field-scale flume experiment (Ji et al. 2026) | Water level within 3 mm (two roughness values were fitted to the drop of the water level and the share of the discharge) | The velocity inside the forest is 0.14 m/s, 3 times the measured 0.04 m/s. The lateral velocity profile of the main channel also differs | [floodplain_forest](../../examples/floodplain_forest/en/README.md) |
| Discharge over a road embankment | 360 runs of flume experiments at 1:9 (Kindsvater 1964) | While the tailwater has no effect, the discharge is 0.96–1.02 times the measured one (1.01–1.06 with a one-cell embankment and `f_overfall = 1`). Depth of the flow down the slope 0.95–0.98 times | With a high tailwater, up to 1.23 times (1.46 for rough surfaces, 1.42 on a finer grid). A one-cell embankment gives 1.5–1.7 times by default (up to 6.3 with a low tailwater), and a virtual wall 0.7–0.95 times | [embankment_flume](../../examples/embankment_flume/en/README.md) |
| Discharge through the breach of a sand levee along a channel | 6 runs of a laboratory experiment (Rifai et al. 2019) | With the measured width given, the discharge after the widening is 1.00–1.15 times the measured one (accurate to 6–7 %). With the measured terrain, the released volume agrees within 2 % | With only the width given, the discharge just after the opening is 1.7–2.4 times and the peak 1.2–1.9 times too large, and the channel level 1–5 cm low. The breach is scoured 3–8 cm too deep in tests with a sand bottom | [breach_flume](../../examples/breach_flume/en/README.md) |
| Flood from a dam failure (canyon, plain and river, 115 km) | Field records of the 1976 Teton Dam flood (Ray et al. 1978) | Arrival at 4 of the 5 places 36–115 km downstream (within 46 min). Maximum levels (80 % within 1 m) and flooded area in the first 50 km | The towns on the plain are reached 39–45 min late. Downstream the peak discharge is 1.5–2.0 times the record and 10–11 hours early, the level is about 2 m too high, and the water spreads too far | [teton_dam](../../examples/teton_dam/en/README.md) |
| Discharge and scour at the levee breach of a large river whose bed is lower than the landside | Field measurements on the Mississippi River in 1993 (USGS; discharge on 15 days, survey of the scour) | With the surveyed scour given, the total discharge is 1.07 times and the daily values differ by 14 % on average (one measurement is accurate to about 10 %) | 0.48 times over ground that cannot erode. With ground moved by sediment transport the scoured volume is 0.96 times the survey, but the channel deeper than 5 m is half as wide and two-thirds as long, and the discharge is 0.71 times. It also depends on the sand formula | [breach_mississippi](../../examples/breach_mississippi/en/README.md) |
| Tide travelling up a river (Delaware River) | Tidal constituents at nine stations (harmonic constants published by NOAA) | With matched edge depths the amplitude of M2 is 0.94 times on average and its lag differs by −4 minutes. The mean level rises by 0.23 m upstream (0.20 m observed) | M4 (6 hours) is 0.80 times and 25 minutes early, M6 (4 hours) is 1.47 times and 18 minutes early, and K1 and O1 (diurnal) are 41 and 56 minutes late. With the default setting M2 is up to 22 % too small upstream | [delaware_tide](../../examples/delaware_tide/en/README.md) |
| Flood from a levee breach and a flood-defence forest | Basin experiment (Shigeeda et al. 2002) | Delay of the front by the forest (0.13 m in both). RMSE of the depth 4–6 mm after 2 s | The front is 0.6–0.8 m behind and the flooded area is 73–76 % of the measured one. The sideways spreading of the flow caused by the forest does not appear | [breach_forest](../../examples/breach_forest/en/README.md) |

### Compared with neither

Cases that only check conservation or a property.

- [test/wave](../../test/wave/en/README.md) — A mound of water spreading over still water keeps its volume
- [test/chichibu](../../test/chichibu/en/README.md) — Regression of rainfall runoff in a real catchment, and its water balance (not compared with observations)
- [test/chichibu_cond](../../test/chichibu_cond/en/README.md) — Regression of the same catchment with a conditioned channel bed and channel roughness
- [test/chichibu_icmap](../../test/chichibu_icmap/en/README.md) — The balance of effective rainfall closes with a map of the interception ratio
- [test/bankcap](../../test/bankcap/en/README.md) — Channel water does not climb a high bank that is only wet
- [test/bankhalo](../../test/bankhalo/en/README.md) — Water levels equalise across deeply submerged levees
- [test/bankspill](../../test/bankspill/en/README.md) — The level at which water starts to spill does not depend on the time step
- [test/chutepool](../../test/chutepool/en/README.md) — The discharge of a steep channel falling into a deep pool equals the given one and does not oscillate
- [test/cascade](../../test/cascade/en/README.md) — The discharge of a steep channel with drops equals the given one. The head comes out 4.4–4.9 m too high (tolerance 10 m)
- [test/wetbank](../../test/wetbank/en/README.md) — A bank wetted by rain hardly changes the channel depth (0.2–2.0 %)
- [test/sliver](../../test/sliver/en/README.md) — Adding channel cells of nearly zero width hardly changes the channel level
- [test/wallpond](../../test/wallpond/en/README.md) — A pond behind a wall does not change the level in front of it
- [test/stairbank](../../test/stairbank/en/README.md) — Rising and falling flow have the same depth at the same discharge (at most 0.30 m apart). Corner cells still raise the level by 1.9–4.9 m
- [test/sublattice](../../test/sublattice/en/README.md) — Counter-rotating vortices at the grid scale decay while a smooth vortex remains
- [test/inflowadv](../../test/inflowadv/en/README.md) — Flow along an inflow boundary does not oscillate and gains hardly any head at the inlet (at most 0.032 m)
- [test/stg](../../test/stg/en/README.md) — The legacy STG grid conserves the volume of rain

Examples that have nothing to compare with yet.

- [retention_basin](../../examples/retention_basin/en/README.md) — Three ways to let water into a retention basin, and the floods it does and does not work for
- [levee_breach](../../examples/levee_breach/en/README.md) — Levee breach by overtopping, and houses swept away near the breach

## 2. Runoff, evapotranspiration and snow

Runoff from slopes and channels agrees with kinematic-wave theory, and vertical unsaturated infiltration agrees with another program.
Compared with observations on forested slopes, the time at which water reaches shallow depths agrees, while deeper soil gets wet earlier
than computed at some points. Snow in mountains comes out too small with the default coefficients, which melt too much in winter. A higher
melt threshold agrees at many stations, but no single set of coefficients fits all of them. Evapotranspiration is only checked to follow its
formulas, and floods of real catchments have not been checked against observations.

### Compared with analytical solutions and theory

| Subject | Compared with | Agreement | Cases |
|---|---|---|---|
| Rainfall runoff of a V-shaped catchment | Theoretical solution of the kinematic wave | NRMSE of the discharge 0.015–0.020, peak within 0.1 %. With 4 neighbours nothing flows out when a one-cell-wide channel is at 45° to the grid | [test/vshaped](../../test/vshaped/en/README.md)<br>[benchmark/v-shaped](../../examples/benchmark/v-shaped/en/README.md) |
| Rainfall runoff of a plane slope | Analytical solution of the kinematic wave | Equilibrium discharge agrees. 90 % of the equilibrium is reached 5–6 min late. Not judged | [test/hillslope](../../test/hillslope/en/README.md) |
| Vertical unsaturated infiltration and runoff of forested slopes and small catchments (7 events) | Independent computation (HYDRUS-1D, Tani 2023) | Peak discharge −7.2 to +4.0 %. One event computed without baseflow is 30 % low (median) | [vz_tani2023](../../examples/vz_tani2023/en/README.md) |
| 1-D column of unsaturated soil (Richards equation) | Gravity drainage, steady solution with a fixed pressure | Relative difference within 2e-15. Steady solution with a fixed pressure up to 0.11 mm from a numerical integration | [test/vzcol](../../test/vzcol/en/README.md) |
| Tank of the storage function method | Exact solution of linear storage, analytical recession, independent computation | Within 3.6e-7 | [test/sfzone](../../test/sfzone/en/README.md) |
| Outflow from the outlet of a paddy field | Exact solutions of the outlet laws, independent computation | Within 1.3e-4. 6.7e-4 when the plots are resolved on the grid | [test/paddy](../../test/paddy/en/README.md) |
| Soil Water Index | Independent computation (the same tanks with a fine time step) | Final value −0.33 %, maximum −0.28 %, time of the maximum 0.8 min off | [test/swi](../../test/swi/en/README.md) |
| Suppression of evapotranspiration by dry soil | Analytical solution | Relative difference 2.6e-13 | [test/evapdry](../../test/evapdry/en/README.md) |
| Formulas of potential evapotranspiration, rain–snow partition and snowmelt | Independent computation (the same formulas in Python) | Agree to the printed digits. Whether the formulas of potential evapotranspiration fit observations is not checked | [test/meteo](../../test/meteo/en/README.md)<br>[test/petmelt](../../test/petmelt/en/README.md) |
| Rainfall maps, interception and constant evapotranspiration | Accumulated rain, formula of effective rainfall | Mean depth within 4.0e-10. Storage agrees to the 14 printed digits | [test/prmap](../../test/prmap/en/README.md)<br>[test/icevap](../../test/icevap/en/README.md) |

### Compared with experiments and field observations

| Subject | Compared with | What agrees | What does not agree | Cases |
|---|---|---|---|---|
| Infiltration and runoff of forested slopes and small catchments | Artificial rainfall experiments and observations under natural rain (Kiryu, Mettman Ridge, Tatsunokuchiyama) | Without fitting, the rise of the hydraulic head at Mettman Ridge is within ±4 h. At Tatsunokuchiyama water reaches 10 cm depth at 8.1 h (observed 6.9–9.3 h) | At 30–50 cm depth at Tatsunokuchiyama the observed arrival is 12–58 h earlier than computed at 3 points and later at one. Runoff intensities are only plotted side by side | [vz_tani2023](../../examples/vz_tani2023/en/README.md) |
| Snow water equivalent in mountains | Daily values of 33 stations of the US network SNOTEL (10 years) | Differences between years (correlation 0.92). With a melt threshold of 2 °C the annual maximum is 0.87 times the observed one and the day the snow is gone differs by 1 day (all medians) | The defaults melt too much in winter: annual maximum 0.69 times the observed one, snow gone 16 days early. With 2 °C, 7 stations are worse than with the defaults, and at 2 stations west of the Cascade crest the annual maximum is 1.6 and 2.4 times the observed one | [snowpack_snotel](../../examples/snowpack_snotel/en/README.md) |

### Compared with neither

Cases that only check conservation or a property.

- [benchmark/v-valley](../../examples/benchmark/v-valley/en/README.md) — The runoff hydrograph does not change when the valley is at 45° to the grid
- [test/vzzone](../../test/vzzone/en/README.md) — Zones, shared soil columns, outlets and restarts conserve water

Examples that have nothing to compare with yet.

- [chichibu_flood](../../examples/chichibu_flood/en/README.md) — How a flood of a real catchment changes with the inputs and settings (not checked against observations)
- [source_area](../../examples/source_area/en/README.md) — Growth and shrinkage of the runoff source area of a mountain catchment
- [runoff_contrast](../../examples/runoff_contrast/en/README.md) — How runoff differs when only the soil and the land use change (same catchment, same rain)
- [snowmelt_frost](../../examples/snowmelt_frost/en/README.md) — Spring floods with snowmelt and frozen ground
- [paddy_dam](../../examples/paddy_dam/en/README.md) — Paddy-field dams and inland flooding of a lowland
- [paddy_basin](../../examples/paddy_basin/en/README.md) — Effect of paddy-field dams in a sloping basin (also set beside the estimation formula of the guide)
- [detention_infiltration](../../examples/detention_infiltration/en/README.md) — Detention ponds and infiltration facilities of development sites

## 3. Groundwater and the fresh–salt two-layer model

Lateral groundwater flow, bank storage and the tidal response agree with analytical solutions within 1 % (2–4 % under the conditions of the
examples). The depth of a freshwater lens agrees with observations on average at the size of an island, but its shape does not at the size
of a laboratory tank, where vertical flow matters. With the conductivity found from the tests, the drawdown caused by a pumped well agrees
with field tests to within about 20 % some distance away from the well at the end of pumping (after 2 to 18 days). For the first one to
several days it is too small. For the tide that travels from the sea to the cutoff wall of a subsurface dam, fitting one conductivity of the
aquifer brings the amplitudes in three wells to within 10 %, but the lags come out about 2 hours too long. The leakage of the wall found from the
tides is only 5 to 22 % of the published discharge. The salt wedge that creeps from the sea under a river agrees with the theory of
two-layer flow in the thickness of the fresh water at the mouth, and comes out about 1.5 cells too long. It has not been compared with
observations.

### Compared with analytical solutions and theory

| Subject | Compared with | Agreement | Cases |
|---|---|---|---|
| Bank storage during a flood | Solutions of Cooper and Rorabaugh and of Hall and Moench | Within 0.19 % and 0.60 % of the largest value. The example is 2–4 % high because its saturated layer gets thicker | [test/gwbank](../../test/gwbank/en/README.md)<br>[river_bank_storage](../../examples/river_bank_storage/en/README.md) |
| Groundwater mound beneath a recharge area | Hantush's solution | Within 0.15 % of the largest value | [test/gwmound](../../test/gwmound/en/README.md) |
| Decay and spreading of undulations of the water table | Solution of the linearised Boussinesq equation | Within 0.05 % | [test/gwlateral](../../test/gwlateral/en/README.md) |
| Saturation of a thin soil layer on a steep slope | Vertical arrival time, kinematic steady solution | Time of saturation 2.3 %, steady water table within 0.1 % (not compared with the observations of the original paper) | [test/gwtani](../../test/gwtani/en/README.md) |
| Seepage between a lake and an aquifer | Dupuit's steady solution | Seepage agrees to 4 digits (0.9450 m³/s). Head within 6.6e-7 m | [test/lake](../../test/lake/en/README.md) |
| Tidal response of a coastal aquifer | Jacob–Ferris solution, Philip's mean water table | Amplitude −0.25 to −0.58 %, rise of the mean water table +0.87 %. In the example the amplitude near the shore is 3 % small | [test/gwtide](../../test/gwtide/en/README.md)<br>[tidal_aquifer](../../examples/tidal_aquifer/en/README.md) |
| Freshwater lens of an island (steady) | Exact Dupuit–Ghyben–Herzberg solution | Slope of the discharge potential −2.8 % (circular island) and +0.4 % (elliptical island). Water table at the centre 1.1–2.6 % high | [test/freshlens](../../test/freshlens/en/README.md) |
| Exchange of water through a streambed | Analytical values of the discrete formula | Storage agrees to the 14 printed digits | [test/gwbed](../../test/gwbed/en/README.md) |
| Pumping from wells, and infiltration reduced by frozen ground | Analytical values | Agree to the printed digits | [test/pump](../../test/pump/en/README.md)<br>[test/frost](../../test/frost/en/README.md) |
| Drawdown around a pumped well | Solution of Theis (corrected for the thinning of the aquifer) | 0.97–1.02 times (drawdown of 2 cm or more). With cells of 80 m, 0.74–1.15 times from 3 hours to 1 day | [pumping_test](../../examples/pumping_test/en/README.md) |
| Exchange of fresh and salt water, and a salt current stopped by walls | Analytical values of the end state and of each path | End state within 8.3e-16, balance of the amount of salt 5.2e-8 | [test/salt](../../test/salt/en/README.md)<br>[test/saltledger](../../test/saltledger/en/README.md) |
| Salt wedge arrested by a river | Theory of two-layer flow (critical flow at the mouth, balance with the friction at the interface) | Fresh water at the mouth within 1 % (−6 % with the sea outside computed). Length 1.5–1.7 cells too long (21 % for 0.45 km). Salt water in still water advances at 80 % of the speed of the theory | [test/saltwedge](../../test/saltwedge/en/README.md) |
| Salt water left behind an underground cutoff wall | Condition of salt water at rest | With `f_salt_sill = 1` it stops 0.001 m above the crest of the wall. With the default 0 it falls to 0.93 m below the crest | [test/gwsill](../../test/gwsill/en/README.md) |
| Tide across a leaking cutoff wall, and flow through the wall | Periodic solution for a thin wall, exact steady solution, water balance | Landward amplitude within 0.52 %, lag within 0.019 h, steady water table within 0.0003 m. In the example, the ratio of the landward to the seaward amplitude is 0.997–1.001 times the solution | [test/gwwall](../../test/gwwall/en/README.md)<br>[subsurface_dam](../../examples/subsurface_dam/en/README.md) |

### Compared with experiments and field observations

| Subject | Compared with | What agrees | What does not agree | Cases |
|---|---|---|---|---|
| Drawdown caused by a pumped well (aquifers of sand and gravel) | Three field pumping tests (U.S. Geological Survey) | With K from the tests, the drawdown at the end (2–18 days) is 0.82–1.08 times, away from the well. The level in the well that reaches the bottom, corrected to its radius, agrees within 1 % | The drawdown is too small at first (0.08–0.80 times at 3–6 hours, 0.68–0.94 times at 1–2 days) and near wells that do not reach the bottom (0.63–0.89 times). The recovery is too slow. With K of laboratory tests, the drawdown of one test is about twice as large | [pumping_test](../../examples/pumping_test/en/README.md) |
| Tide across the cutoff wall of a subsurface dam (Okinawa) | Observed groundwater levels in two periods (read from figures of Shirahata et al. 2025 and 2024) | Amplitudes from the sea to the wall are 0.90–1.03 times in three wells (K was fitted). Ordinary wall: a ratio of 0.10–0.11 % with the design value, observed 0.07–0.44 % | The lags to the wall are about 2 h too long. Wall with a perforated pipe: the conductance fitted to the ratio differs 2–5 times between the periods and gives 5–22 % of the published discharge. The change of the seaward amplitude with time is not reproduced | [subsurface_dam](../../examples/subsurface_dam/en/README.md) |
| Freshwater lens forming in the sand of a tank | Laboratory experiment (Ishida et al. 2016) | The interface at the centre falls at 0.113 m/h (measured 0.112 m/h) | The interface falls flat and does not take the lens shape of the measurement (fresh water arrives 0.7 h early on average at the centre and 1.9 h early at the edge). Vertical flow and the capillary zone are not represented, so the tank cannot be reproduced | [freshlens_lab](../../examples/freshlens_lab/en/README.md) |
| Freshwater lens of Tarama Island | Field observation (salt–fresh interface, Ishida et al. 2010) | With mid-range literature values the depth at 19 points is off by +0.02 m on average, RMS 1.5 m | 1.4–2.9 m too shallow at the centre of the island and 1.2–2.8 m too deep at the edge. Within the range of the literature values the mean moves from 6.1 m too deep to 2.1 m too shallow | [freshlens_island](../../examples/freshlens_island/en/README.md) |

### Compared with neither

Cases that only check conservation or a property.

- [test/gwwidth](../../test/gwwidth/en/README.md) — In cells with a narrow channel, the exchange of water between the ground and the surface and the storage and evaporation of ponds balance
- [test/gwsect](../../test/gwsect/en/README.md) — The same balance closes in cells with a channel cross-section shape
- [test/gwdefault](../../test/gwdefault/en/README.md) — Writing or omitting the default values gives the same results

Examples that have nothing to compare with yet.

- [qanat](../../examples/qanat/en/README.md) — A qanat (underground gallery) and a pumping well
- [estuary_barrage](../../examples/estuary_barrage/en/README.md) — An estuary barrage, the salt wedge and salinization of the surrounding ground
- [coastal_salinity_recovery](../../examples/coastal_salinity_recovery/en/README.md) — Draining lowland flooded by a tsunami, and the recovery of the salinized aquifer

## 4. Structures and urban drainage

The checks show that culverts, weirs, dams and conduits follow the discharge formulas and operation rules they are given. The volume that
spills from a single sewer main is compared with the results of other models. Only the discharge of culverts has been compared with flume
experiments: it is somewhat lower than measured until the inlet is submerged, and too high for a short, deeply submerged culvert. No
comparison has been made with records of real structures and sewers.

### Compared with analytical solutions and theory

| Subject | Compared with | Agreement | Cases |
|---|---|---|---|
| Drainage through a culvert | The three ranges of the discharge law | −0.10 to +0.06 % | [test/culvert](../../test/culvert/en/README.md) |
| Water entering a basement down the stairs | Analytical drainage over a weir, independent computation (ordinary differential equation) | Volumes within 0.40 % and 0.55 % | [test/floors](../../test/floors/en/README.md) |
| Two rivers crossing at different levels | Honma's weir formula, equilibrium at equal levels | Discharge agrees to the printed digits. Volume moved 6749.97 m³ (equilibrium 6750 m³) | [test/crossing](../../test/crossing/en/README.md) |
| Releases of dam operation rules | Formulas of the rules, given time series | Relative difference within 6.0e-5 (rounding of the 4 printed digits) | [test/damops](../../test/damops/en/README.md) |
| Equilibrium of the layer that lumps a pipe network (conduit continuum layer) | Analytical solution of the weir formula, equilibrium head | Within 1.5e-4 until the pipes are full. Equilibrium agrees to the 14 printed digits | [test/conduit](../../test/conduit/en/README.md) |
| Conduits of land below the sea level | Equilibrium with the tide level | Stored depth agrees with 0.126 m to the 4 printed digits | [test/coastal_drain](../../test/coastal_drain/en/README.md) |
| Water spilling from a surcharged sewer main through a manhole | Independent computations (range of 6 participating models that solve the pipe in 1-D, Néelz and Pender 2013) | Volume 5,573 m³ (range 4,954–5,840 m³), peak 2.15 m³/s (2.00–2.23 m³/s). Levels on the streets on the way up to 1.5 cm below the range | [ea_2d_benchmark](../../examples/ea_2d_benchmark/en/README.md) |

### Compared with experiments and field observations

| Subject | Compared with | What agrees | What does not agree | Cases |
|---|---|---|---|---|
| Discharge and headwater of a box culvert | 198 measurements in flume experiments at 1:6 (Charbeneau et al. 2002, 2004) | Discharge within −14 to +6 % while the inlet is not submerged. With the design value 0.7 of the entrance loss coefficient, the shape with parallel wingwalls stays within −6 to +5 % when submerged | At headwaters above 1.5 barrel heights and with the default coefficients, the discharge is 0–20 % too high and the headwater 0–0.26 barrel heights too low (means for each shape). The effect of the inlet shape does not appear | [culvert_flume](../../examples/culvert_flume/en/README.md) |

In addition, the discharge into the gully pots of a full-scale street experiment is 1.04–1.11 times the measured one
([street_washoff](../../examples/street_washoff/en/README.md) in [10. Water quality](#10-water-quality)).

### Compared with neither

Examples that have nothing to compare with yet.

- [sewer_hybrid](../../examples/sewer_hybrid/en/README.md) — Storm drainage with the trunk main as a line and the branch network as an area
- [underground_mall](../../examples/underground_mall/en/README.md) — A street flood spreading down stairs and ramps into an underground mall and a subway station
- [coastal_compound_flood](../../examples/coastal_compound_flood/en/README.md) — Flooding of a coastal town by heavy rain, storm surge and a high water table together

## 5. Tsunamis, bores and non-hydrostatic waves

The one-layer non-hydrostatic correction reproduces the wave speed and dispersion of the equations it solves. It lacks a mechanism that
damps waves about to break, so undular bores and the run-up of breaking waves come out too large. For model tsunamis the shallow water
computation gives roughly the right water levels and eroded volume, but neither the local scour at the tip of structures nor flow that
shoots up when it hits a building. The total sand carried inland is 0.6–1.1 times the measured one with the default settings, but it settles
too far inland, and the amount changes 4–5-fold with the choice of the pickup formula and the settling coefficient. The run-up at the end of
a narrow valley comes out too low unless several cells span the valley. Only one real tsunami, that of 1993 at Okushiri Island, has been
compared with field data, apart from the order of magnitude of the thickness of deposits. The average run-up around the island agrees with
the measurements, but some coasts are off by 10–20 %, and at some points the computed run-up is more than three times the measured one.

### Compared with analytical solutions and theory

| Subject | Compared with | Agreement | Cases |
|---|---|---|---|
| Standing wave in a closed tank (hydrostatic) | Period of the shallow water equations (discretised and original) | +0.05 % and +0.11 %. 12.7 % shorter than the exact period that includes dispersion. Not judged | [test/nhwave](../../test/nhwave/en/README.md) |
| Standing wave in a closed tank (one-layer non-hydrostatic) | Period of the discretised one-layer equations, exact dispersion relation | −0.01 % and −2.4 %. Levels in the rows next to the walls are up to 14 % off. Not judged | [test/nhwave_nh](../../test/nhwave_nh/en/README.md) |
| Speed of a solitary wave | Speed of the solitary wave of the one-layer equations | +0.08 %. The crest grows to 1.076 times in 60 s. Not judged | [test/nhsolitary](../../test/nhsolitary/en/README.md) |
| Short waves on a current | Dispersion relation of the discretised one-layer equations, exact dispersion relation | −0.71 to +0.02 % from the discretised equations. From the exact relation −0.7 % on a following current, −2.9 % in still water and −10.9 % on an opposing current. Not judged | [test/nhcurrent](../../test/nhcurrent/en/README.md) |
| Solitary wave splitting on a shelf | Theory of soliton fission of the KdV equation | The leading crest is 18 % high and still growing. With the default cap on the edge depth it stays at 0.117 m (theory 0.172 m). Not judged | [test/nhshelf](../../test/nhshelf/en/README.md) |
| Train of waves splitting from a step of the water level | Asymptotic values of the KdV equation | Speed −1.2 %. The leading wave is 1.78–2.03 times the step (asymptotic value 2) and grows because of the time step. Not judged | [test/nhbore](../../test/nhbore/en/README.md) |
| Leading wave made by a moving sea bed | Linear theory of each model, exact linear solution of water waves | 1.01–1.04 times the linear theory. From the exact solution +4.8 % with the bed acceleration term and +45.6 % with the hydrostatic model. Not judged | [test/nhbottom](../../test/nhbottom/en/README.md) |

### Compared with experiments and field observations

| Subject | Compared with | What agrees | What does not agree | Cases |
|---|---|---|---|---|
| Run-up of a breaking solitary wave on a beach | Empirical relation (run-up law of breaking waves from the experiments of Synolakis 1987) | The breaking switch lowers the excessive run-up from 0.707H to 0.555H | 31 % above the run-up law of 0.424H (+9 % with a finer grid and time step, friction and eddy viscosity). Not judged | [test/nhbreak](../../test/nhbreak/en/README.md) |
| Bores running up meandering channels | Flume experiments (Kobayashi et al. 2019, 2021) | Broken bores with the hydrostatic model: height within 4 %, arrival within 0.03 s | The first wave of undular bores (relative to the theoretical bore height) is 0.4 too small on average with the hydrostatic model and 0.4 too large with the non-hydrostatic one. It grows along the channel instead of decreasing as measured | [tsunami_meander](../../examples/tsunami_meander/en/README.md) |
| Tsunami running up a narrow valley (Monai, Okushiri Island) | 1/400 scale model experiment (Matsuyama and Tanaka 2001) | Highest levels 0.95–1.03 times the measured ones. Highest run-up 9 % below the mean, 4 % above it with a 0.35 cm grid around the valley (both within the range of six trials) | Run-up on two lines beside the valley 16 and 8 % too low. The first rise is 0.2–0.3 s late and the train of short waves behind the main wave is missing. The highest run-up has not converged with the grid; with 2.8 cm it is 19 % too low | [monai_valley](../../examples/monai_valley/en/README.md) |
| Run-up of a tsunami on an island (Okushiri, 1993) | Field measurements: run-up at 120 points, two tide gauges, arrival reported by witnesses | Ratio of measured to computed run-up: mean 1.02 (guide 0.95–1.05), scatter 1.48 (guide 1.45). Arrival at Aonae agrees with the reported 4–5 minutes | 20 % too high on the eastern coast, a little more than 10 % too low on the northern one. 1.6–3.6 times the measured values at Matsue; 19.3 m in the valley of Monai against 31.7 m. Highest level at Esashi 0.7 m too high; arrival in Hokkaido 2–5 min later than reported | [okushiri_tsunami](../../examples/okushiri_tsunami/en/README.md) |
| Tsunami entering a harbour, and bed changes around the breakwaters | Basin experiment (Fujii et al. 2009) | Eroded volume 68.1 L (measured 66.5 L, no fitted coefficient). Position and depth of the erosion inside the main breakwater and off the entrance | The largest level is 7.9 cm on average, below the measured 9.0 cm. Scour at the tip of the main breakwater 1.4 cm (measured 4.9–5.4 cm). The deposited volume is half of the measured one (80 % with other formulas for pickup and settling) | [tsunami_harbor](../../examples/tsunami_harbor/en/README.md) |
| Dune eroded by a tsunami, and sand deposited on land | Nine experiments in a 205 m long wave flume (Yoshii et al. 2017, 2018) | Rms difference of the level 0.3–5.0 cm and of the velocity 0.12–0.80 m/s. Total sand carried inland 0.6–1.1 times the measured one (default settings) | The centroid of the deposit lies 5.4 m too far inland on average, and 2–9 times the measured sand overflows the end of the flume. Suspended concentration 0.6–0.7 % (measured 1.8–2.9 %). Scour behind the dune 20 % of the measured one or less | [tsunami_dune](../../examples/tsunami_dune/en/README.md) |
| Tsunami passing a model mangrove forest | 1/16 scale basin experiment (Tomiczek et al. 2020) | In the 6 trials with a forest, depth behind the forest −6 to −17 % and force on a building +3 to +36 % (drag set from the dimensions of the model) | In the 3 trials without a forest the depth is 2.1–2.6 times and the force 1.1–1.8 times the measured one, so the reduction by the forest does not agree | [tsunami_mangrove](../../examples/tsunami_mangrove/en/README.md) |

### Compared with neither

Cases that only check conservation or a property.

- [test/tide](../../test/tide/en/README.md) — In a run where a rising tide turns drainage into flooding, writing defaults or distributions differently changes nothing

Examples that have nothing to compare with yet.

- [tsunami_fault](../../examples/tsunami_fault/en/README.md) — Tsunami generated from a fault (the utility that computes the sea-bed displacement is checked against the table of Okada 1985)
- [tsunami_coast](../../examples/tsunami_coast/en/README.md) — Subsidence or uplift of the coast and the delay of the offshore tsunami
- [tsunami_deposit](../../examples/tsunami_deposit/en/README.md) — Sand and mud laid on a lowland by a tsunami, and the effect of a levee and a forest (field deposits are shown only for the order of magnitude)
- [tsunami_treeloss](../../examples/tsunami_treeloss/en/README.md) — Scour of the floor of a coastal forest by a tsunami, and trees that fall and are washed away
- [landslide_tsunami](../../examples/landslide_tsunami/en/README.md) — Tsunamis generated by landslides and debris flows entering water

## 6. Coastal waves, currents and littoral drift

The transformation of waves, and the changes of level and longshore currents they cause, agree with theory or independent computations
within a few per cent. The river level during a flood with a storm surge agrees with theory, and the highest level of a tsunami running up
a river in flood with a trial of another numerical method, but there is nothing to compare with when high waves are added. For rip
currents in an experiment the order of the trials by strength is right and the speed is 60–90 % of the measured one. For the longshore current in an experiment, the computation of the whole basin, given the pumped flow, gives
0.82–1.06 times the measured velocity in the surf zone, while the computation as an endless beach spreads the current too far
offshore. Littoral drift agrees with an empirical relation in order of magnitude only.

### Compared with analytical solutions and theory

| Subject | Compared with | Agreement | Cases |
|---|---|---|---|
| Shoaling, refraction and breaking | Linear theory, Snell's law, independent computation | Shoaling 5.7e-8. Direction of refracted waves up to 1.5° off (0.6° with finer direction bins). Breaking within 0.9–1.0 % of the offshore wave height | [test/wfshoal](../../test/wfshoal/en/README.md) |
| Waves spreading into the shadow of a breakwater | Independent computation (the same discrete equations with another solution method) | At most 2.8e-5 m (offshore wave height 1 m). Up to 0.074 m from geometrical optics at the edge of the shadow | [test/wfshadow](../../test/wfshadow/en/README.md) |
| Reflection of waves | Analytical solution of a vertical wall, independent computation (another solution method) | Within 2.4e-8 m and 6.3e-8 m. Coupled with currents, velocities computed on half of the domain differ from the full domain by 11–19 % | [test/wfreflect](../../test/wfreflect/en/README.md) |
| Wave set-down, set-up and longshore current | Formulas of Longuet-Higgins and Stewart and of Bowen et al., momentum balance | Set-down 0.17 %, slope of the set-up 0.95–0.99 times, longshore current within 0.9–2.9 % of its maximum | [test/wfcurrent](../../test/wfcurrent/en/README.md) |
| Change of waves on a current | Conservation of wave action, current speed that blocks the waves | 1.2e-7 on an opposing current, 1.05e-4 on a following current | [test/wfdoppler](../../test/wfdoppler/en/README.md) |
| Stirring and transport of sand by waves | Independent computation (formulas of Soulsby 1997 and Ruessink et al. 2012) | Within 6e-7 (turbulence at the bed 9.3e-6) | [test/wfsed](../../test/wfsed/en/README.md) |
| Sand transport in the swash zone | Formulas of Larson et al. (2004) and others | 4.9e-15 (within 2.6e-7 for a shoreline at 45° to the grid) | [test/wfswash](../../test/wfswash/en/README.md) |
| River level upstream of the mouth during a flood, a storm surge and a tsunami | One-dimensional equation of gradually varied flow (flood, surge), trial with another numerical method (tsunami) | Within 0.02 m, highest level of the tsunami within 0.05 m. The results with high waves added have nothing to compare with | [estuary_compound](../../examples/estuary_compound/en/README.md) |
| Decay and growth of undulations of a shoreline | Linear theory of Ashton and Murray (2006) | Decay rate 1.03 times, growth rate 0.80 times. Reversing the direction of the sand transport gives the exact mirror image | [test/wave_shore](../../test/wave_shore/en/README.md) |

### Compared with experiments and field observations

| Subject | Compared with | What agrees | What does not agree | Cases |
|---|---|---|---|---|
| Rip currents through the gaps of a sand bar | Basin experiment (Haller et al. 2002, 5 trials) | Order of the 5 trials by the strength of the rip current. Wave height off the bar 0.8–1.2 times | The rip current has 60–89 % of the measured speed. Wave height 1.0–1.8 times in the trough and 0.9–2.2 times in the gap. The shoreward discharge over the bar is 34 % of the measured one or less, or in the opposite direction | [rip_current_lab](../../examples/rip_current_lab/en/README.md) |
| Longshore current driven by oblique waves | Large-basin experiment (Hamilton and Ebersole 2001, 5 trials) | In the whole basin, computed with the pumped flow given, the velocity in the surf zone is 0.82–1.06 times the measured one in two trials. Height of irregular waves within 1.4 cm | Computed as a uniform beach, the maximum lies 2 m farther offshore and the velocity off the surf zone is 2.4 times the measured one. Regular waves are up to 17 % too low just before breaking. Without pumping, the circulation is 0.6 times the measured one | [longshore_lab](../../examples/longshore_lab/en/README.md) |
| Total littoral drift | Empirical relation (CERC formula, Komar and Inman 1970) | Direction and order of magnitude | The total is 1.56 times. The empirical relation scatters widely, so 0.2–5 times counts as a pass, which is a weak check | [test/wfsed](../../test/wfsed/en/README.md) |

### Compared with neither

Cases that only check conservation or a property.

- [test/wave_river](../../test/wave_river/en/README.md) — With the river-mouth rule `wave_vmax`, littoral drift by waves hardly moves the channel

Examples that have nothing to compare with yet.

- [rip_current](../../examples/rip_current/en/README.md) — Rip currents through a gap of a longshore bar and in the embayment of a wavy shoreline

## 7. Sediment and landform change

The individual formulas of bed load, suspended load, bedrock incision, hillslope creep and weathering behave as their theory says. The
discharges that carry the suspended sediment are rearranged so that the sand of a trench along the flow does not mix with the neighbouring rows
(`f_scalar_flux`, the default). Compared with a movable-bed model, the water level and the size of the changes computed
with mixed grain sizes agree, but the places where the changes happen do not. For the scour at the breach of a large river
([table in section 1](#1-shallow-water-channels-and-inundation)), the scoured volume is close to the survey, but the deep trench comes out too
narrow and too short. The long-term landform examples show how shapes arise and have not been compared with the dimensions or ages of real
landforms.

### Compared with analytical solutions and theory

| Subject | Compared with | Agreement | Cases |
|---|---|---|---|
| Hillslope creep | Analytical solution of linear diffusion (Gaussian hill) | 0.02 % of the height of the hill. Differences between directions below 0.3 % | [test/creep](../../test/creep/en/README.md)<br>[test/stencil9](../../test/stencil9/en/README.md) |
| Soil produced by weathering, and a steady hillslope | Analytical solution | Soil depth 1.6e-15. On the steady hillslope 0.12 % for the soil depth and 1.1 % for the curvature | [test/hillsoil](../../test/hillsoil/en/README.md) |
| Dissolution of limestone | Analytical values set by the amount of water | Within 5.5e-8 (1.2e-6 in the set-up whose ponded water changes) | [test/dissol](../../test/dissol/en/README.md) |
| Bed load on a steep gravel bed (partitioning of the resistance) | Formula of Ashida and Michiue | 0.9995–1.0008 times | [test/taupart](../../test/taupart/en/README.md) |
| Distribution of the bed load (a channel that becomes deeper, a straight channel) | Amount of deposit that follows from the uniform-flow transport rate; the cross-section keeps its shape | Deposit below the step 1.03 times. Sand moved sideways (rms): 0.6 cm when it follows the water flux, 5.0 cm with the geometric passage widths | [test/fluvroute](../../test/fluvroute/en/README.md) |
| Bed load leaving through a free-outflow edge (steep straight channels) | The bed does not move in uniform flow | The bed up to the outlet moves by ≤ 1.1 cm in 20 hours of bed time (≤ 4.4 cm with the geometric widths). A river narrower than a cell: the downstream half; its bed near the inlet is scoured by 0.5 m | [test/fluvroute](../../test/fluvroute/en/README.md) |
| Coarsening of a bed of mixed grain sizes (armouring) | Theory of static armour, class-wise formula of Ashida and Michiue | Lowering of the bed agrees. Sediment outflow 1.0002 times | [test/bedmix](../../test/bedmix/en/README.md) |
| Suspended sediment in a uniform channel flow | Equilibrium concentration, rate of approach to equilibrium | Equilibrium concentration within 1.5e-6. The rate of approach matches the discrete formula and is 1.0–1.2 % faster than the continuous solution | [test/suspend](../../test/suspend/en/README.md) |
| Pickup formulas of sand and the vertical concentration profile (fast flows, rivers) | Equilibrium concentration formula, discretised prediction of the rate of approach to it | Equilibrium concentration within 5.1e-6, rate of approach within 3.7e-4. The formulas themselves are not compared with measurements | [test/suspbeta](../../test/suspbeta/en/README.md) |
| Bed of a trench along the flow and mixing of suspended sediment across it (rearranged discharge) | That the trench does not change; theory of diffusion | The trench changes by at most 0.03 mm and the mixing is 0.9995 times the theory. Without the rearrangement the trench deepens by 0.08–0.12 m in 3 minutes | [test/scalarflux](../../test/scalarflux/en/README.md) |
| Sand moved by the turbulence in the wakes of stems | Formulas of the equilibrium concentration and of bed load | Equilibrium concentration within 2.4e-7, bed change by bed load within 5.4e-7. The formula of the coefficient itself is not compared with measurements | [test/vegturb](../../test/vegturb/en/README.md) |
| Suspended sediment carried by the secondary flow of a bend | Theoretical flux (formula applied to the computed flow) | 0.989–1.051 times; 0.993–1.039 without rearranging the carrying discharge. The larger deviations are grid errors (within 1.1 % on half the grid spacing). Smaller than the theory near the walls | [test/secsusp](../../test/secsusp/en/README.md) |
| Incision of bedrock by flowing water | Analytical solution of the self-cover, steady long profile | Self-cover 4.1e-8. The steady slope is 0.5–2.2 % gentler. Incision rate of the example within 2.2 % | [test/rockinc](../../test/rockinc/en/README.md)<br>[bedrock_cover](../../examples/bedrock_cover/en/README.md) |
| Erosion by rain of cliffs and slopes without surface flow (a formula of ENCflow's own) | Independent computation (1-D recomputation), analytical solution of each column | Agree to the printed digit (0.1 mm) | [test/splash](../../test/splash/en/README.md)<br>[test/splashstrata](../../test/splashstrata/en/README.md)<br>[test/splashsat](../../test/splashsat/en/README.md) |
| Spacing of valleys cut into a cliff | Linear theory (linearisation of the erosion formula of ENCflow's own; the fastest-growing wavelength is 4.4 times the correlation length) | Undulations 4 m long shrink to 0.67 times and those 20 m long grow to 2.59 times. In the example the grown valleys are 5–6 correlation lengths apart | [test/splashlc](../../test/splashlc/en/README.md)<br>[badland](../../examples/badland/en/README.md) |
| Slopes and stream of a V-shaped valley in rising mountains | Steady formulas of the slope and the stream | Height of the slope within 0.15 %, gradient of the stream within 0.4 % | [mountain_valley](../../examples/mountain_valley/en/README.md) |
| Progress of the fixation of a bar above the water | Analytical solution of the growth law | 4.0e-14 and 6.4e-13 | [test/fixation](../../test/fixation/en/README.md) |
| Share of suspended sediment trapped by a reservoir | Settling theory (particles sinking in the flow) | 0.71–0.80 times (0.86–0.90 times without entrainment) | [reservoir_sediment](../../examples/reservoir_sediment/en/sedimentation.md) |

### Compared with experiments and field observations

| Subject | Compared with | What agrees | What does not agree | Cases |
|---|---|---|---|---|
| Bed changes of the Joganji River | 1/100 movable-bed model (NILIM) | Median RMSE of the water level 12 mm (depth 2–5 cm). Size of the changes with mixed grain sizes | Places where the bed changes (pointwise correlation 0.1–0.2). The flow does not gather in one thalweg as measured, and the surface becomes too coarse | [joganji_flume](../../examples/joganji_flume/en/README.md) |
| Shape of the delta that fills a reservoir | Empirical range (observations of Japanese dams, Suetsugi 2022) | Gradient of the top surface 0.29 times that of the original bed (observed 1/4–2/3) | Gradient of the front 1/4, several times steeper than the observed 1/10–1/40 | [reservoir_sediment](../../examples/reservoir_sediment/en/sedimentation.md) |

### Compared with neither

Cases that only check conservation or a property.

- [test/fluvial](../../test/fluvial/en/README.md) — A collapsing water mound moves the bed and conserves the sediment
- [test/bankface](../../test/bankface/en/README.md) — Bed load does not pass through dry bank faces, and sediment is conserved
- [test/wallsed](../../test/wallsed/en/README.md) — Bed load and littoral drift do not pass the walls of levees and seawalls, and sediment is conserved on each side
- [test/bendsed](../../test/bendsed/en/README.md) — The outer bank of a bend becomes deeper than the inner bank
- [test/berode](../../test/berode/en/README.md) — The volume of bank erosion is proportional to the erosion coefficient
- [test/repose](../../test/repose/en/README.md) — A collapsing sand cone stops at a slope no steeper than the angle of repose
- [test/bedfines](../../test/bedfines/en/README.md) — The balance of fine sediment in the bed closes
- [test/sedfeed](../../test/sedfeed/en/README.md) — The balance of sediment fed at the inflow closes
- [test/dbmix](../../test/dbmix/en/README.md) — The balance of each grain size closes when debris flow and mixed grain sizes are combined
- [test/gvsed](../../test/gvsed/en/README.md) — Sediment and water balances close in cells with building porosity
- [test/wash](../../test/wash/en/README.md) — Erosion by raindrops and sheet flow conserves sediment
- [test/wetlw](../../test/wetlw/en/README.md) — The rule for lateral spreading suppresses roughness at the grid scale
- [test/splashslide](../../test/splashslide/en/README.md) — Valleys are cut into a consolidated cliff, while an unconsolidated cliff collapses without valleys (qualitative)
- [test/rockfall](../../test/rockfall/en/README.md) — Rockfall conserves the volume of rock and talus
- [test/sedinflow](../../test/sedinflow/en/README.md) — The sediment that enters equals water volume × concentration

Examples that have nothing to compare with yet.

- [meander](../../examples/meander/en/README.md) — Deformation of a sinuous channel (outer-bank retreat, inner bars and their fixation)
- [meander_cutoff](../../examples/meander_cutoff/en/README.md) — Cutoff of meander loops, with still water left in the old channel
- [delta](../../examples/delta/en/README.md) — Shape of a river delta (sand–mud ratio, vegetation, waves)
- [sediment_bypass](../../examples/sediment_bypass/en/README.md) — Reducing reservoir sedimentation with a bypass tunnel
- [badland_round](../../examples/badland_round/en/README.md) — Badlands with rounded crests
- [badland_storm](../../examples/badland_storm/en/README.md) — Erosion of a cliff where overland flow appears only during downpours
- [mesa](../../examples/mesa/en/README.md) — Mesas and buttes formed by a cap rock
- [karst](../../examples/karst/en/README.md) — Dolines on a limestone plateau
- [tower_karst](../../examples/tower_karst/en/README.md) — Rock towers left on a plain (tower karst)
- [stone_forest](../../examples/stone_forest/en/README.md) — A stone forest formed by dissolution along joints

## 8. Debris flows, slope failure and avalanches

Equilibrium concentration, uniform flow, the factor of safety of slopes and the onset of motion agree with their formulas. Compared with a
fan built in a flume, the length and the concentration agree, and the sorting of grain sizes and the amount eroded by clear water do not.
The checks of dam breaches and avalanches are weaker: the peak discharge of a breach is 0.5–1.4 times an empirical relation, and the
run-out of avalanches falls within the scatter of one. Records of real debris flows and avalanches have not been compared.

### Compared with analytical solutions and theory

| Subject | Compared with | Agreement | Cases |
|---|---|---|---|
| Equilibrium concentration of debris flow, and erosion of the bed | Formulas of the equilibrium concentration and the erosion rate | Within 3.7e-10 and 1.2e-8 | [test/debris](../../test/debris/en/README.md) |
| Factor of safety of a slope | Infinite-slope formula | Within 5.7e-8 | [test/slide](../../test/slide/en/README.md) |
| Depth of uniform flow of a water–sediment mixture | Analytical solutions of five resistance laws | Within 0.04 % | [test/dbslope](../../test/dbslope/en/README.md)<br>[test/volcano](../../test/volcano/en/README.md) |
| Mixture flowing down a concave slope | Steady 1-D ordinary differential equation | Within 0.6 % on average over each section. Near the inflow, rows differ by up to 69 % | [test/curvature](../../test/curvature/en/README.md) |
| Onset of motion of a mixture at rest | Analytical solution of a sliding rigid body | 0.9965–1.0017 times, whatever the direction of the slope | [test/dbonset](../../test/dbonset/en/README.md) |
| Avalanche that entrains the snow of its track | Ordinary differential equation in time | Within 0.42 % | [test/avalanche](../../test/avalanche/en/README.md) |
| Speed of a sediment layer moving under water (moving bed layer) | Analytical value of the Voellmy law | Within 0.14 % (−2.9 % and −7.4 % from the amount passing a section) | [test/bedslide](../../test/bedslide/en/README.md) |
| Erosion of bedrock by debris flows | Analytical solution of the self-cover, steady 1-D prediction | 1.7e-15. Long-term slopes 0.261 and 0.237 (predicted 0.263 and 0.236) | [test/dbrock](../../test/dbrock/en/README.md)<br>[debris_bedrock](../../examples/debris_bedrock/en/README.md) |

### Compared with experiments and field observations

| Subject | Compared with | What agrees | What does not agree | Cases |
|---|---|---|---|---|
| Fan built by a debris flow of mixed grain sizes | Flume experiment (Takahashi, Nakagawa and Yamashiki 1991, read from figures) | While the fan forms, the discharge (3.5–4.9 times the water supply) and the sediment concentration of 0.47 are within the measured range. The fan length of 85 cm is also close | Half-width 50 cm (measured 38), apex thickness 9 cm (5–6). No sorting of grain sizes. Clear water changes the volume of the thick part by −1.8 to +3.1 L depending on the formula (measured −1.9 L) | [debris_fan_flume](../../examples/debris_fan_flume/en/README.md) |
| Peak discharge of the breach of a landslide dam | Empirical relations (Costa 1988 and others) | 0.5–1.4 times Costa's formula | Depends more strongly on the impounded volume (power 0.6, against 0.43 in the formula). The empirical formulas differ from each other by 4–8 times, so this is a weak check | [debris_dam](../../examples/debris_dam/en/breach.md) |
| Run-out of a snow avalanche | Empirical relation (206 avalanche paths in Norway) | Angle of reach of the deposit 23.1–24.5° (empirical relation 22.2° ± 2.3°) | The choice of the friction coefficients alone moves it over 20.6–25.6°, beyond the range of the empirical relation | [snow_avalanche](../../examples/snow_avalanche/en/README.md) |

### Compared with neither

Examples that have nothing to compare with yet.

- [debris_fan](../../examples/debris_fan/en/README.md) — A debris flow from a slope failure down a valley to houses on a fan
- [ashfall_lahar](../../examples/ashfall_lahar/en/README.md) — Lahars caused by rain after an ashfall, and a check dam

## 9. Driftwood and debris of buildings

The backwater of jammed driftwood, the clogging of culverts, where and when trees are lost to the flow, and the probability distribution
of ships adrift agree with the formulas they assume. Compared with flume experiments on the backwater of driftwood jams, the default coefficients fit jams formed by wood that arrives
together with branches and leaves, but give too low a rise for jams packed as a box and too high a rise for jams of arriving logs only.
Compared with a wave-basin experiment of boxes carried by a tsunami, the debris arrives earlier than the boxes while they move onshore (the
inertia of the bodies is not included) and moves at almost the same speed while they return offshore. When the boxes are moved one by one
through the external coupling (BMI), the motion onshore agrees, but the width of the sideways spreading and the motion back offshore do not.
When a ship moored to a pier is moved in the same way, whether the tension of a line exceeds its breaking load mostly agrees with a model
test, but the tensions are too small. Compared with a model experiment of a group of ships adrift in a bay, the destinations show the same
tendency in shallow water, where ships run aground. In deeper water, where no ship runs aground, far too few ships go out to sea (the debris
model gives the same shortfall). A finer grid reduces the shortfall, but the ships then go out to sea too late. The probability maps of the
destination (`fn_drifters`) also rank the starting points as in the experiment in shallow water, and disagree in deeper water. How much wood is captured, the loss of
clogged culverts, the way trees fall, the movement of driftwood, and the movement of debris and ships in the field have been compared with
neither experiments nor observations.

### Compared with analytical solutions and theory

| Subject | Compared with | Agreement | Cases |
|---|---|---|---|
| Backwater and capture of accumulated driftwood | Gradually varied flow with resistance, solution of the capture rule | Rise of the water level 0.986–1.005 times. Captured share 1.005–1.009 times | [test/driftwood](../../test/driftwood/en/README.md) |
| Discharge of a culvert clogged by driftwood | Discharge law including the loss | Within 0.04–0.11 % | [test/driftwood](../../test/driftwood/en/README.md) |
| Where and when trees are lost by scour or by the force of the flow | Formulas of the root depth, the root strength and the moment of the flow | The places agree, the times agree within one step (5 s), and so does the volume handed to the driftwood. The formulas themselves are not compared with experiments | [test/vegloss](../../test/vegloss/en/README.md) |
| Spreading, grounding and arrival in zones of the probability of ships adrift | Analytical solutions of advection and diffusion, hand calculation for a tide, shares of the discharge | The spreading rate agrees to 7 digits and the shares at a fork to 6. Arrival probabilities are within 0.016, and grounding and refloating within 23 s in a 2-hour tide | [test/drifters](../../test/drifters/en/README.md) |
| Lag, friction and collisions of boxes moved one by one (BMI sample) | Solutions of the equation of motion, total hydrostatic force, conservation of momentum | The lag behind the flow agrees within 0.1–0.4 %. When the drag is returned to the flow, the momentum lost by the water is 0.92–1.00 times its impulse | [test/bmi_drift](../../test/bmi_drift/en/README.md) |
| Forces and mooring lines of ships moved one by one (BMI sample) | Worked examples of design criteria, solutions of the equation of motion, stretch and tension of the lines | The force of the flow is within 0.3 % of the worked examples. The periods of a moored ship and the speed of a ship driven by a side wind are within 0.01 %, and lines part within two time steps | [test/bmi_drift](../../test/bmi_drift/en/README.md) |

### Compared with experiments and field observations

| Subject | Compared with | What agrees | What does not agree | Cases |
|---|---|---|---|---|
| Backwater of a driftwood jam packed as a box | 548 flume tests at 1:30 and 1:6 (Schalko 2018) | With the measured packing ratio and fitted drag coefficients (1.7 for logs only, more with the share of branches and leaves), the median ratio is 0.98 and 0.99, and 89 % of the tests are within ±30 % | With the default coefficients, the median ratio is 0.80 for logs only and 0.34 with branches and leaves. The computed depth at the downstream end of the jam is lower | [woodjam_flume](../../examples/woodjam_flume/en/README.md) |
| Backwater of a driftwood jam formed by arriving wood | 41 points of flume tests of the same study (read from a figure) | For the 11 points with branches and leaves, the ratio with the default coefficients is 0.86–1.21 | For the 30 points with logs only, the median ratio with the default coefficients is 1.75 (a drag coefficient of 0.3 fits). The more wood, the more the computation exceeds the measurements | [woodjam_flume](../../examples/woodjam_flume/en/README.md) |
| Groups of boxes carried by a tsunami | Wave-basin experiment at about 1:20 with 1, 4 and 9 boxes (Rueben et al. 2014) | Without boxes, the front arrives within 0.3 s. The speed of the boxes returning offshore is within 0.03 m/s of the computed water on average | Moving onshore, the debris arrives 0.9–2.5 s earlier than the boxes (no inertia). Neither the difference by the number of boxes nor the sideways spreading appears | [tsunami_debris](../../examples/tsunami_debris/en/README.md) |
| Boxes carried by a tsunami, moved one by one (BMI sample) | The same wave-basin experiment: 1, 4 and 9 boxes, and 4 boxes with a fixed box | The error of the mean position onshore is 0.2 m (0.3–0.5 m with other settings of the flow), and more boxes are slower as measured (coefficients from the literature, layouts without the fixed box) | The sideways spreading is 40–70 % of the measured one and depends on the grid. The position after the return is off by −0.8 to +2.6 m at 57 s. Around the fixed box, the positions of single boxes are off by 1.5–1.9 m | [tsunami_debris](../../examples/tsunami_debris/en/README.md#moving-the-boxes-one-by-one-bmi) |
| Ship moored in the flow of a tsunami (BMI sample) | 26 tests of a 1:50 model ship, moored to a pier with eight lines, in a back-and-forth flow (Yoneyama et al. 2010) | Whether a tension exceeds the breaking load agrees in 25 of the 26 tests (force coefficients from design criteria, not fitted) | With the flow oblique or from the side, the tensions are 0.47–0.93 times and the motion away from the pier 0.58–0.85 times the measured ones. The fore-and-aft swing is 0.85–1.8 times, depending on the curve of the lines | [moored_ship](../../examples/moored_ship/en/README.md) |
| Group of ships carried by a tsunami (BMI sample) | Experiment with nine ships afloat in a 1:100 model of a bay, two water depths with 30 trials each (Heo et al. 2015) | In the shallow case, where ships run aground, 11, 0 and 59 % of the ships from three places go out to sea (14, 0 and 60 % in the experiment) | In the deep case, where no ship runs aground, none goes out to sea (23, 34 and 93 % do in the experiment; on a 1 cm grid most from the third place do, but one cycle late). The shares of the 270 ships depend on where they start; the mean difference is 4.7–33 points | [drifting_ships](../../examples/drifting_ships/en/README.md) |
| Group of ships carried by a tsunami (debris model, with the ships replaced by an amount of debris) | The same experiment in a model bay | In the shallow case, 0, 0 and 35 % of the debris from the three places goes out to sea (14, 0 and 60 % in the experiment) | In the deep case 1, 0 and 0 % does, far below the 23, 34 and 93 % of the experiment (as with the ships moved one by one). In the backwash of the shallow case, ships keep moving seaward by their momentum, while the debris slows down with the water | [drifting_ships](../../examples/drifting_ships/en/README.md#difference-from-the-debris-model) |
| Probability of the destination of ships carried by a tsunami (`fn_drifters`) | The same experiment in a model bay, ships whose starting points are known | In the shallow case, the three places rank in the same order by the share that goes out to sea (probabilities 29, 3 and 49 %, shares in the experiment 14, 0 and 60 %) | In the deep case the probabilities are 36, 17 and 48 %, against 23, 34 and 93 % in the experiment. With coefficients of the spread from 2 to 50, the third changes from 2 to 69 %. The default coefficient was chosen from this experiment | [drifting_ships](../../examples/drifting_ships/en/README.md#probability-maps-with-encflow-alone) |

Comparisons with experiments in which wood jams at bridges, with surveys of flood and tsunami debris, with records of ships carried by
tsunamis, and with surveys of trees lost from coastal forests are still missing.

### Compared with neither

Cases that only check conservation or a property.

- [test/bldgdebris](../../test/bldgdebris/en/README.md) — Destruction of buildings by flow and debris conserves the volume of debris
- [test/gvchange](../../test/gvchange/en/README.md) — Water volume is conserved when the void ratio changes as buildings disappear

Examples that have nothing to compare with yet.

- [bridge_wood_jam](../../examples/bridge_wood_jam/en/README.md) — Backwater and bypass flooding caused by driftwood jammed at a bridge
- [timberyard](../../examples/timberyard/en/README.md) — Timber washed from a timber yard into a town by a storm surge
- [tsunami_town](../../examples/tsunami_town/en/README.md) — Wooden houses destroyed by a tsunami, and where the debris goes

## 10. Water quality

The amount of transported substances is conserved to rounding. The total washoff from a street and the arrival time of a tracer in a canal
agree with experiments. With only the coefficients of dispersion and mixing from the literature, the peak concentration of the canal tracer
(at 0.9–2.7 km) and the spreading across a large river (down to 10 km) are close to the measurements. On grids too coarse to divide the river
width finely, however, numerical errors add to the spreading. Three things do not agree: the turbid first flush (less than half the measured
concentration when the sediment is one component), the peak concentration after a long distance (1.3–1.4 times the measured one 5.5 km down
the canal), and the concentration at a river bank (a small shift of the plume changes it greatly; 1.3 times the measured one at the
left bank at 10 km in the large river).

### Compared with analytical solutions and theory

| Subject | Compared with | Agreement | Cases |
|---|---|---|---|
| Artificial spreading of a dissolved substance (numerical diffusion) | Theory of the error of the first-order upwind scheme (modified equation) | 1.03–1.07 times along the flow, 0.93 times across it. The default MUSCL scheme spreads 0.07–0.20 times as much as the upwind scheme. With the carrying discharge rearranged it is 0 across the flow | [test/tracer](../../test/tracer/en/README.md) |
| Spreading of a cloud of a substance with the carrying discharge rearranged (f_scalar_flux) | Theory of the spreading with first-order upwind (exact solution in a uniform flow) | Agrees to four decimal places in eight directions. The spreading across the flow is 0 along an axis and at 45°; that along the flow grows by a factor of 1.3 at 45° | [test/scalarflux](../../test/scalarflux/en/README.md) |
| Concentration in a dam or pond (completely mixed) | Analytical values | Agree to all printed digits | [test/damwq](../../test/damwq/en/README.md) |
| Horizontal mixing, precipitation and dissolution of salt and the like | Analytical solutions of diffusion and dissolution | Spreading by mixing within 2.6e-9 (4.0e-8 along rivers narrower than a cell), dissolution within 1.6e-11. Output concentrations exceed the solubility by up to 1.7 % | [test/wqsalt](../../test/wqsalt/en/README.md) |
| Spreading of a substance in a river (dispersion along and across the flow) | Theory of the spreading, and the analytical solution of one-dimensional advection and dispersion | Five digits in uniform flow. In rivers one cell wide, the peak 10 km downstream is 1.02–1.04 times the solution; 0.82 times in a river that bends on the grid | [test/wqdisp](../../test/wqdisp/en/README.md) |
| Washoff of substances accumulated on the surface | Exact solution | Within 1e-7. Where the depth is 1 mm or less nothing is washed off, and 8 % more remains in the row at the upstream end | [test/wqwash](../../test/wqwash/en/README.md) |
| Spreading towards the far bank of a substance that entered a river with bends from one bank | Analytical solution of the diffusion across the river, in terms of the discharge | With the mixing coefficient worked out from the mean position of the distribution, the concentration 1–2 km downstream is within 13 % at the bank of the spill and 0.8–1.3 times at the far bank | [spill_intake](../../examples/spill_intake/en/README.md) |

### Compared with experiments and field observations

| Subject | Compared with | What agrees | What does not agree | Cases |
|---|---|---|---|---|
| Washoff of street sediment by rain | Full-scale street experiment (Naves et al. 2020) | Discharge into the gully pots 1.04–1.11 times (default roughness). Remaining sediment within 6 % in 7 of 10 conditions (coefficients set from the 50 mm/h rain) | The amount of fine sand under weak rain. The turbid first flush (less than half of the measured one with one component, 0.88–1.02 times with two). The sudden fall of the turbidity after the rain stops | [street_washoff](../../examples/street_washoff/en/README.md) |
| Tracer released in a canal | Field experiment (Coachella Canal 1960, Godfrey and Frederick 1970) | From 0.9 km on, arrival and peak only 1–7 % late. Peak concentration 0.98–1.23 times at 0.9–2.7 km (dispersion and mixing from the literature; only the roughness was fitted) | The peak is 0.73 times at 0.3 km (in one of the two tests) and 1.26–1.38 times at 5.5 km. The arrival at 0.3 km is 15–17 % late in one test. Without the river dispersion the peak is 1.59–1.88 times | [canal_tracer](../../examples/canal_tracer/en/README.md) |
| Spreading across a river of a dye released steadily at one point | Field test (Missouri River 1967, Yotsukura et al. 1970) | Started from section 1: standard deviation 0.81–1.11 times and peak 0.82–1.21 times the measured one at sections 2–10 (mixing from the literature) | Concentration at the left bank much too low from 3.6 to 6.8 km, and 1.3 times the measured one at 10 km. Started from the point on the bridge, the plume is 7.5 % of the width too far to the right. The loss of dye (about 40 %) is not computed | [missouri_dye](../../examples/missouri_dye/en/README.md) |

### Compared with neither

Cases that only check conservation or a property.

- [test/gwseep](../../test/gwseep/en/README.md) — Substances that infiltrate and seep back with the water are conserved
- [test/kdpart](../../test/kdpart/en/README.md) — The split between dissolved and particle-bound substances conserves the amount
- [test/wqbound](../../test/wqbound/en/README.md) — The balance with the sea, open boundaries and prescribed-stage cells closes
- [test/wqstruct](../../test/wqstruct/en/README.md) — Concentrations do not change when carried through pumps, culverts, diversions and withdrawals
- [test/sewer_wq](../../test/sewer_wq/en/README.md) — The balance closes for E. coli surcharged from a sewer, spreading and dying off

Examples that have nothing to compare with yet.

- [catchment_metal](../../examples/catchment_metal/en/README.md) — Heavy metals in a catchment (adding surface water, groundwater and tanks one at a time)
- [first_flush](../../examples/first_flush/en/README.md) — Volume and place of the tanks that store the first flush of a town (the load is chosen so that the concentration falls within the measured range)
- [irrigation_salt](../../examples/irrigation_salt/en/README.md) — Salt accumulating in the soil of an irrigated field, and the effect of a drain
- [terminal_lake](../../examples/terminal_lake/en/README.md) — A lake shrinking and becoming saltier as its inflow decreases

## 11. Glaciers, lava and volcanoes

The spreading of ice and lava agrees with similarity solutions within a few per cent, except at the edge of the ice. Against laboratory
experiments of a viscous flow running down a slope, the thickness without an obstacle is 3 % off, the thickness upslope of an obstacle
comes out too small and the front too slow. The measured range of glacial erosion rates spans orders of magnitude, so that comparison
hardly counts as a check. Real lava flows and glacier changes have not been compared.

### Compared with analytical solutions and theory

| Subject | Compared with | Agreement | Cases |
|---|---|---|---|
| Spreading of an ice dome | Halfar's similarity solution | Thickness 0.17 % off on average, up to 12.2 m at the edge of the ice (initial thickness 200 m) | [test/glacier](../../test/glacier/en/README.md) |
| Spreading and stopping of lava | Huppert's similarity solution, thickness at which a Bingham fluid stops, dome of a plastic material | Radius +3.7 %, stopping thickness +7.1 %, dome ±1.3 %. In the example height +1.4 % and radius −0.6 % (10 % higher at the centre with solidification) | [test/lava](../../test/lava/en/README.md)<br>[shield_volcano](../../examples/shield_volcano/en/README.md) |
| Thickness of a viscous flow down a slope | Similarity solution of the steady flow from a point (Smith 1973) | Within 0.3 % on the centre line 10–40 cm from the vent | [lava_lab](../../examples/lava_lab/en/README.md) |

### Compared with experiments and field observations

| Subject | Compared with | What agrees | What does not agree | Cases |
|---|---|---|---|---|
| Viscous flow down a slope into an obstacle | Laboratory experiments with syrup (Dietterich et al. 2015, 2017) | Thickness on the slope without an obstacle +3 % (7.3 mm, measured 7.1 ± 0.2 mm) | Thickness upslope of the obstacle −9 % for a 90° obstacle and −22 % for a wall across the flow. Speed of the front −9 to −16 %, half width +12 % | [lava_lab](../../examples/lava_lab/en/README.md) |
| Rate of glacial erosion | Empirical range (measurements, Hallet et al. 1996) | The mean of 4.8 mm/yr on the valley floor lies between small temperate glaciers (1 mm/yr) and large fast ones (10–100 mm/yr) | The measured range spans orders of magnitude, so this shows neither agreement nor disagreement | [glacier_valley](../../examples/glacier_valley/en/README.md) |

### Compared with neither

Examples that have nothing to compare with yet.

- [stratovolcano](../../examples/stratovolcano/en/README.md) — A stratovolcano growing by repeated lava flows, ashfall and erosion

## 12. Nesting, external coupling, and input and output

For nested grids, coupling with external programs (BMI) and file input and output, the checks are that the same computation gives the same
result, that values are passed on unchanged, that mistakes in the input stop the run and that a run ended early gives the same results
as a run up to that moment.

### Compared with analytical solutions and theory

| Subject | Compared with | Agreement | Cases |
|---|---|---|---|
| Discharge through a transect crossing the flow obliquely | Discharge of a uniform flow | 1 ± 1.1e-4 times. Transects at 45° or more given by cell indices miss one row at the wall (4.8 %) | [test/fluxline](../../test/fluxline/en/README.md) |
| Waves crossing the interface of coarse and fine grids (ratios 3 and 5) | Independent computation (uniform fine grid) | Reflection at the interface below 0.6 %. Inside the child grid of ratio 3 the error is 1/6 of that of the coarse grid alone | [nest_reflect](../../examples/nest_reflect/en/README.md) |
| Subsurface storage and snow read from outside (BMI) | Constant infiltration, discrete Green–Ampt formula | Within 4.4e-15 m | [test/bmi_vars](../../test/bmi_vars/en/README.md) |
| Reading and writing of GeoTIFF | Values read by an independent implementation (tifffile for Python) | All pixels agree | [test/gtif](../../test/gtif/en/README.md) |

### Compared with experiments and field observations

Not applicable. These are not physical computations, so there is no experiment or observation to compare with.

### Compared with neither

Cases that only check conservation or a property.

- [test/nest_twin](../../test/nest_twin/en/README.md) — Advancing two cases alternately in one program reproduces the separate runs
- [test/nest_identity](../../test/nest_identity/en/README.md) — Nesting a grid of the same size reproduces the run without nesting
- [test/bmi_nest](../../test/bmi_nest/en/README.md) — Reading and writing nested grids from outside gives the same results
- [test/bmi_dam](../../test/bmi_dam/en/README.md) — Dam releases given from outside equal those given as a time series
- [test/river_flowline](../../test/river_flowline/en/README.md) — The pre-processing that moves a channel mask onto the flow lines of the elevation rebuilds the same masks
- [test/recordxy](../../test/recordxy/en/README.md) — Coordinates in the headers of the records equal those of the cell centres
- [test/inputcheck](../../test/inputcheck/en/README.md) — Mistakes in settings files and tables are found and stop the run, and every correct way of writing them gives the same results
- [test/stopfile](../../test/stopfile/en/README.md) — A run ended early with the signal file gives the same results as a run whose end time was set to that moment, and it can be continued

## References

[^ver]: NASA Glenn / NPARC Alliance, [Verification Assessment](https://www.grc.nasa.gov/www/wind/valid/tutorial/verassess.html).
    Definition of verification (from the AIAA guide G-077-1998) and comparison with analytical and numerical solutions.
[^val]: NASA Glenn / NPARC Alliance, [Validation Assessment](https://www.grc.nasa.gov/www/wind/valid/tutorial/valassess.html).
    Definition of validation (from the same guide), and that validation is only possible for the range covered by experimental data.
