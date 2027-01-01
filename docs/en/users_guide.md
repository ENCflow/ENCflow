> English mirror of docs/users_guide.md. The Japanese file is the master copy.

# ENCflow User's Guide

This is the reference for looking up how to configure and run ENCflow.

**If you are new to ENCflow, run it once through the [tutorial](tutorial.md) first, and then come back here.**
The tutorial's "Learning path" says what to read in which order.
To see what ENCflow can compute and how it solves it before you run anything, read the
[overview of ENCflow](users_guide/overview.md) (primer).

You do not need to read everything. The chapters of the fields you are interested in are enough. How to read this
guide on your own computer, with its tables, figures and equations, is in
[Reading the documents on your own computer](reading.md).

This guide has three kinds of pages.

- **This page** (Part I): the skeleton of ENCflow and the rules for writing input.
  **We ask everyone to read this page.**
- **Chapter pages**: one page per topic, written so that you can get a run going casually first.
  Read them in the order "overview" → "just try it" → "recommended values by pattern" → the sections
  you need, and you can run it. "Just try it" gives the minimal input.
- **Explanation pages**: theory, equations, the basis of the defaults and detailed settings.
  Open "▸ Explanations" under a chapter in the table of contents to see pages such as "... explained".
  Primers for newcomers are marked "(primer)", and pages for intermediate to advanced users "(intermediate to advanced)".

How far the results agree with theory, experiments and field observations, and where they do not, is listed field by
field in [Verification and validation](validation.md). The checks and how to run them are in the
[test catalogue](../../test/README.en.md), and setups by phenomenon are in the
[examples catalogue](../../examples/README.en.md). Each chapter also links to the related checks and examples.

Words you do not know can be looked up in the [glossary](glossary.md), which lists, field by field, a short
explanation, the Japanese term and the page with the details.

## Table of contents

**Part I: The big picture** (this page)
- [The skeleton of ENCflow](#the-skeleton-of-encflow)
  - [Overview of ENCflow](users_guide/overview.md) — what can be computed, how a flow is computed, how the processes are coupled, how results are checked, structure of the program, limits (primer)
  - [Program structure](users_guide/program_structure.md) — how the modules are divided, who owns the state, switching solution methods, parallelization, adding a process, verification, limits (intermediate to advanced)
- [How cells connect: the 8-neighbourhood and the 4-neighbourhood](#how-cells-connect-the-8-neighbourhood-and-the-4-neighbourhood)
- [Enabling features: the fn_\* principle](#enabling-features-the-fn_-principle)
- [How to read a parameter file](#how-to-read-a-parameter-file)
- [Running a computation](#running-a-computation)
- [User routines](#user-routines)
- [Finding features by task](#finding-features-by-task)

**Part II: Cross-cutting facilities**
- [Time management](users_guide/time.md) — time axis, time step, output intervals, calendar, cyclic forcing, time compression <details><summary>Explanations (2)</summary>
  - [Courant number and how to choose the time step](users_guide/courant.md) — grid and step, Courant number, velocity and wave speed, explicit and implicit methods, reading Cn_max, procedure for choosing dt (primer)
  - [Time-step design policy](users_guide/timestep_policy.md) — why mainly explicit with a fixed step, relation to variable steps and sub-cycling, solving the equations accurately vs reproducing the phenomenon (intermediate to advanced)
  </details>
- [Coordinate systems](users_guide/coordinates.md) — absolute vs. local coordinates, EPSG, geographic (lat-lon) grids
- [Input and output formats](users_guide/io.md) — output locations and file names, text / bil / GeoTIFF, output file organization, ending a run early, screen display columns
- [Writing user routines](users_guide/user_routines.md) — giving topography and initial conditions in code (procedure, index contract, pitfalls)
- [Suspend and restart](users_guide/restart.md) — state files, time continuation, use as initial conditions
- [Nesting (multi-level grids)](users_guide/nest.md) (fn_nest, &list_nest) — child grids solved inside a parent grid in the same run (multi-level, two-way, Flather radiation, non-hydrostatic band) <details><summary>Explanations (1)</summary>
  - [Nesting explained](users_guide/nest_models.md) — time interpolation, boundary-band methods, non-hydrostatic child grids, Flather radiation, the sponge, child-to-parent replacement and the conservation correction
  </details>
- [Parallel execution](users_guide/parallel.md) — OpenMP, MPI, reproducibility of results, real-number precision <details><summary>Explanations (1)</summary>
  - [Ranks, threads and core binding](users_guide/parallel_run.md) — the rule for ranks × threads and cores, the default thread count and core binding, the slowdown from too many threads, telling the causes apart from the symptoms, example settings
  </details>
- [Interoperability (BMI)](../../bmi/README.en.md) — advancing the run from Python or other models and exchanging state and inputs with it (BMI 2.0; built separately)

**Part III: Feature reference**
- [Shallow water computation](users_guide/swflow.md) (&list_enc, numerical parameters) — choice of grid and governing equations, numerical constants, adaptive Runge-Kutta, fluxes and stabilization, advection and diffusion terms, non-hydrostatic correction <details><summary>Explanations (14)</summary>
  - [The shallow water equations and the dynamic, diffusion and kinematic waves](users_guide/shallow_water.md) — terms of the shallow water equations, sub- and supercritical flow, uses of the dynamic, diffusion and kinematic waves, why the dynamic wave is the default, limits of the hydrostatic approximation (primer)
  - [Eight and four neighbours](users_guide/connectivity.md) — the 4- and 8-neighbourhood, the spurious depressions that a 4-neighbour computation makes in oblique valleys and their cause, exchange with cells that touch at a corner and its limits (primer)
  - [ENC grid and time integration](users_guide/encgrid.md) — passage widths of the eight-direction grid, continuity, cell-velocity reconstruction, pressure/friction/drag terms, adaptive Runge-Kutta, time centering, viscosity at the front of bores
  - [Choosing the diagonal share d](users_guide/diagratio.md) — conveyance, direction of the error, time-step limit and crosswind numerical diffusion as d changes, the best value for each criterion, the recommended value for each process (intermediate to advanced)
  - [Passage-width adjustment](users_guide/passage_width.md) — reassignment of the passage widths of blocked directions, how blockage is measured, the rule for wall corners at narrow openings, the view of effective resolution, known biases (intermediate to advanced)
  - [Steep-slope gravity correction](users_guide/steep_slope.md) — the effective gravity g cos²θ, slope-parallel friction and sediment shear, which gradient each edge uses, comparison with published studies (intermediate to advanced)
  - [Overflow and free overfall](users_guide/overflow.md) — where formulas are used and where the shallow water equations are solved, submerged and oblique overflow, levees made of terrain, telling a step from a steep slope
  - [Advection schemes](users_guide/advection.md) — the default computation in brief, the momentum control volume of the conservative form, stencils and the limiter, choosing a scheme, scalar transport
  - [One-cell-wide channels and the upwind donors of the advection term](users_guide/advection_donor.md) — physical and artificial braking, jumps at the wet/dry switch, the rule that treats thin donors as neutral, the difference in the Chichibu catchment
  - [The cap on the edge depth toward higher ground](users_guide/dry_head_cap.md) — why the edge depth toward higher ground is capped by the energy head, how the options differ, the velocity head of the entering flow, rivers with sloping banks, limits
  - [The lag of a flood front advancing over dry ground](users_guide/front_lag.md) — the theory of the front, how computed fronts deviate, the flows in which the deviation shows and the friction length, the relation to the diffusion wave, the lag in ENCflow, usage and examples
  - [Numerical diffusion by diagonal-edge fluxes](users_guide/diagonal_diffusion.md) — how much crosswind numerical diffusion the diagonal links cause, effects and countermeasures for scalar transport and momentum, choices by case (intermediate to advanced)
  - [Non-hydrostatic correction](users_guide/nonhydrostatic.md) — frequency dispersion, equations of the one-layer model, projection algorithm, active set, breaking, moving bottom, the models it drew on
  - [Diffusion term](users_guide/diffusion.md) — eddy-viscosity models (constant, zero-equation), nine-point Laplacian, treatment of walls, stability condition, shared use with the breaking eddy viscosity
  </details>
- [Geographic information](users_guide/geoinfo.md) (&list_geoinfo) — grid, terrain, roughness, masks, drag of buildings and forests, ponds, soil layer, seawalls <details><summary>Explanations (1)</summary>
  - [Choosing the drag of trees and forests](users_guide/vegetation.md) — C_D·a from stand data, layer heights, choosing C_D, conversion from permeability K, submergence, porosity, forest-floor roughness, typical values
  </details>
- [Initial conditions](users_guide/initial.md) (&list_initial) — depth, water level, depression filling, using a warmed-up field
- [Boundary conditions](users_guide/boundary.md) (&list_bound_edge/source/stage/inflow) — edge boundaries (free outflow, radiation, lateral Neumann, periodic), sources, prescribed stages, reach inflow
- [Tide and sea surface](users_guide/tide.md) (&list_tide) — how the tide level is given, inundation by storm surge and rising tide, drainage at low tide
- [Coastal wave field](users_guide/wavefield.md) (&list_wavefield) — shoaling, refraction, breaking and sheltering of offshore waves (phase-averaged), wave-driven flow and sediment transport, swash-zone transport, change of waves by currents <details><summary>Explanations (2)</summary>
  - [Waves and currents on the coast](users_guide/coastal_waves.md) — deep-water waves, long waves and those in between, currents made by breaking waves, tides, storm surges and tsunamis, river mouths, why overlapping hazards do not simply add up (primer)
  - [Coastal wave field explained](users_guide/wavefield_models.md) — wave action balance and the two-link upwind decomposition, refraction, breaking and friction, radiation stress and roller, change of waves by currents, sediment and the swash zone, the parts original to ENCflow
  </details>
- [Internal hydraulic structures](users_guide/structure.md) (&list_struct_pump/culvert/diversion/dam) — pumps, culverts, diversions, dams and lakes, several floors such as underground malls, rivers crossing at different levels <details><summary>Explanations (1)</summary>
  - [Hydraulics of structures and boundaries](users_guide/hydraulics.md) — the Honma weir formula, the three culvert regimes, pumps and diversions, dam operation rules, edge boundaries (free outflow, radiation, reach inflow)
  </details>
- [Channels](users_guide/channel.md) (&list_channel) — levees, channel width, making the channel mask, cross-section shape, breach <details><summary>Explanations (1)</summary>
  - [Channels explained](users_guide/channel_models.md) — crest and opening correction of the virtual walls, plan-area fraction of the subgrid width, equivalent depth of the section shape σ, breach crest
  </details>
- [Rainfall-runoff](users_guide/runoff.md) — choosing how to combine rainfall losses, flow through the soil and overland flow, minimal inputs, order of calibration, options that cannot be combined <details><summary>Explanations (1)</summary>
  - [How rain becomes runoff, and how models represent it](users_guide/runoff_guide.md) — paths from rain to river, effects of climate, geology and land use, lumped and distributed models, what "physically based" means, choosing a model (primer)
  </details>
- [Rainfall and weather](users_guide/forcing.md) (&list_precip / intercept / meteo / evap / snow) — precipitation, interception, air temperature and elevation corrections, evapotranspiration, snow accumulation and snowmelt <details><summary>Explanations (1)</summary>
  - [Rainfall and meteorology models explained](users_guide/forcing_models.md) — interception models, elevation corrections of temperature and precipitation, Hamon and Thornthwaite potential evapotranspiration, rain–snow partition and degree-day snowmelt
  </details>
- [Groundwater](users_guide/gwflow.md) (&list_gwflow plus model-specific settings) — infiltration, lateral flow, weathered bedrock layer, conduit continuum layer (sewer networks, fractured bedrock), pumping, frozen ground, streambed exchange, cutoff walls <details><summary>Explanations (1)</summary>
  - [Groundwater models](users_guide/gwflow_models.md) — bucket, Green-Ampt, Boussinesq lateral flow, weathered bedrock layer, conduit continuum layer, pumping, frozen ground, streambed exchange, thin cutoff wall
  </details>
- [Vertical unsaturated flow (VZ) runoff](users_guide/vz.md) (&list_vz / &list_vz_column / &list_vz_zone) — the rainfall-runoff response of mountain hillslopes from the one-dimensional Richards equation on shared reference columns (Tani 2023)
- [Storage function runoff of zones](users_guide/sfm.md) (&list_sfm / &list_sfm_zone) — rainfall runoff from a tank S = K·q^P per zone (Kimura 1961; can be combined with VZ)
- [Paddy-field storage and paddy-field dams](users_guide/paddy.md) (&list_paddy) — storage of paddy fields and the discharge laws of their outlets, tanks on the area fraction and resolved plots, how runoff changes with the adoption ratio
- [Soil Water Index](users_guide/swi.md) (&list_swi) — the operational sediment-disaster warning index (JMA 3-tank model; dedicated runs)
- [Fresh and salt water layers](users_guide/salt.md) (&list_salt) — salt wedges, seawater intrusion, freshwater lenses, tidal propagation and cutoff walls with a sharp interface <details><summary>Explanations (1)</summary>
  - [Fresh and salt water models](users_guide/salt_models.md) — the sharp interface (Ghyben–Herzberg), tidal response, salt wedges in river mouths, subsurface salt and its buoyancy, the sea boundary, surface–subsurface exchange
  </details>
- [Sediment and landform change](users_guide/geomorph.md) (&list_geomorph) — creep, bedload and meandering, suspended load, hillslope erosion, debris flow, rockfall, moving bed layer, longshore drift, weathering, uplift, bedrock incision, dissolution <details><summary>Explanations (9)</summary>
  - [A guide map to sediment and landform change](users_guide/geomorph_guide.md) — phenomena from the mountains to the sea, four common questions, tables from the phenomenon to the features, combinations, how far to trust the results, examples to run first (primer)
  - [Sediment carried by rivers and the change of the bed](users_guide/river_sediment.md) — bed load, suspended load and wash load, the threshold of motion, transport capacity, why the bed rises and falls, armouring (primer)
  - [Bars, meanders and the collapse of banks and levees](users_guide/river_banks.md) — how bars form, the flow in bends, the collapse of banks, meandering and braided rivers, levee breaches and scour holes (primer)
  - [Slope failures and debris flows](users_guide/debris_flow.md) — why slopes fail in rain, when a failure becomes a debris flow, concentration and speed, where it stops, relatives such as lahars and avalanches (primer)
  - [Sediment on coasts and at river mouths](users_guide/coastal_sediment.md) — the parts of waves and currents, longshore drift, movement of the shoreline, beach erosion and recovery, deltas, sand carried by tsunamis (primer)
  - [Erosion of slopes and landforms over long times](users_guide/landscape.md) — erosion by rain, creep, soil depth, how valleys grow, how rivers cut rock, cliffs and limestone (primer)
  - [Sediment transport, hillslope and long-term processes](users_guide/sediment.md) — creep, bedload and mixed grain sizes, longshore transport, suspended sediment, hillslope erosion, dry-slope erosion, rockfall and talus, weathering and uplift, dissolution, bedrock incision, MORFAC
  - [Debris flow, slope failure and moving bed layer](users_guide/massflow.md) — single-layer mixture, resistance laws, erosion and deposition laws, triggering and the safety factor, moving bed layer, curvature term, the models referred to
  - [Applications of sediment and landform change](users_guide/geomorph_applications.md) — setups for tsunami deposits, river-mouth deltas, volcanic flows, lahars, snow avalanches, sabo facilities and natural dams
  </details>
- [Trees washed out and overturned](users_guide/vegloss.md) (&list_vegloss) — trees lost by scour of the forest floor and by the force of the flow, the weaker drag, hand-over to the driftwood
- [Driftwood](users_guide/driftwood.md) (&list_driftwood) — wood recruitment (hydraulic washout / erosion entrainment), transport and deposition, and backwater from capture and jamming at structures (raster-field estimate) <details><summary>Explanations (1)</summary>
  - [Driftwood models explained](users_guide/driftwood_models.md) — transfer rules of the three ledgers, draft, area bases and volume budget, sources of the practical values, capture at structures and the drag of the jam
  </details>
- [Building destruction and debris](users_guide/bldgdebris.md) (&list_bldgdebris) — destruction of wooden houses by inundation flows and driftwood, debris transport and deposition, feedback to the void ratio (raster-field estimate) <details><summary>Explanations (1)</summary>
  - [Building destruction and debris models explained](users_guide/bldgdebris_models.md) — destruction criterion and rate, void-ratio feedback, volume budget, thresholds versus the literature, lag behind the water
  </details>
- [Where drifting objects go](users_guide/drifters.md) (&list_drifters) — probability maps of where ships, cars and containers that are swept away go, stranding, probability of reaching a zone <details><summary>Explanations (1)</summary>
  - [Where drifting objects go, explained](users_guide/drift_prediction.md) — destinations as probabilities, guide values of the spread, conditions that decide the result, how to use many runs
  </details>
- [Glaciers](users_guide/glacier.md) (&list_glacier) — accumulation, melt, ice flow, basal sliding and glacial erosion, avalanche redistribution
- [Lava flows](users_guide/lavaflow.md) (&list_lavaflow) — vent effusion, Bingham viscous spreading, stopping and solidification (as topography), flows that stop as they cool (temperature)
- [Prescribed bed motion](users_guide/bedmotion.md) (&list_bedmotion) — forcing z with a time history of ground displacement (tsunami generation from faults, coastal uplift/subsidence, breaching a resolved levee) <details><summary>Explanations (1)</summary>
  - [Prescribed bed motion explained](users_guide/bedmotion_models.md) — time interpolation of the displacement, fault displacement field and initial sea surface, relation to the non-hydrostatic correction, restart and MPI contract
  </details>
- [Water quality](users_guide/wq.md) (&list_wq) — load input, decay, settling, mixing and dispersion, concentration by evaporation, Kd partitioning, groundwater pathway, reservoirs, washoff, sewer surcharge <details><summary>Explanations (2)</summary>
  - [The advection-dispersion equation: advection, diffusion and dispersion](users_guide/advection_dispersion.md) — how advection, diffusion and dispersion differ, how a substance mixes in a river, choice of the coefficients, estimate of the peak concentration, numerical diffusion (primer)
  - [Water-quality models](users_guide/wq_models.md) — first-order decay, settling and Kd partitioning, transport via groundwater, buildup and washoff, reservoirs and sewer surcharge, mixing and dispersion, evaporative concentration, precipitation and dissolution
  </details>
- [Measurement](users_guide/record.md) (&list_record) — probes, flux transects, summary output, post-hoc measurement from distributed output
- [Use cases](users_guide/usecases.md) — lookup from a phenomenon to the chapters, the examples and the key settings for that use (unsupported phenomena are listed too)

**Appendix**
- [Glossary](glossary.md) — short explanations of the words in the documents, the Japanese terms, and the pages with the details
- [Full parameter index](users_guide/params_index.md) — reverse lookup from all 953 parameter names to their chapters
- [Verification and validation](validation.md) — comparisons with analytical solutions, experiments and field observations: what agrees, what does not, what has not been compared

---

## The skeleton of ENCflow

ENCflow computes surface water flow. You can add rainfall, groundwater,
sediment and other processes on the same grid as you need them.

How several phenomena are coupled in one computation, how the results are checked and what cannot be done are
explained on one page, [Overview of ENCflow](users_guide/overview.md) (primer). For those who read the source code or
add a process, there is [Program structure](users_guide/program_structure.md) (intermediate to advanced).

## How cells connect: the 8-neighbourhood and the 4-neighbourhood

On the ENCflow grid, a cell exchanges water with the 4 cells above, below,
left and right that share a side with it, and **also with the 4 diagonal
cells that touch it only at a corner (vertex)**. The 4 cells that share a side
are called the 4-neighbourhood, and the 8 cells with the diagonals added the
8-neighbourhood.

Many two-dimensional models exchange water only with the 4 cells that share a
side. In a valley oblique to the grid, the valley-floor cells are then linked
only at corners, and water ponds in depressions that the real terrain does not
have (spurious depressions), so the flow stops or is delayed. On unstructured
grids, the same happens with triangular cells. It does not happen on the
ENCflow grid.

What the words "8-neighbour", "4-neighbour", "8-connected" and "4-connected"
in these documents mean, how this works and where its limits are, is summed up
in [Eight and four neighbours](users_guide/connectivity.md).

## Enabling features: the fn_\* principle

**Start with just the settings you need.** Among feature settings, only
[geographic input](users_guide/geoinfo.md) (`fn_geoinfo`) is required.
Leave the others out to use their defaults or leave the feature disabled.
**You do not need to write a list of `fn_XXX=""` entries.**

To change the initial conditions or numerical settings, or add a feature
such as rainfall, add its `fn_XXX` entry to `&list_sysparam`.

- Settings in the **same file**: `fn_XXX="-"`
- Settings in a **separate file**: `fn_XXX="filename"`

Settings written in `&list_XXX` are read only if the matching `fn_XXX` is given
(`&list_geoinfo` is the exception). When the `fn_XXX` line is missing, one line at
start-up says so (`WARNING: … &list_XXX … is not read, because fn_XXX is not written …`),
and the run goes on without those settings. To switch a feature off and keep its
settings, write `fn_XXX=""`. The line does not appear then.

![Start small and add features as needed](../figs/config_structure_en.svg)

*Left: a minimal setup with flat terrain. Right: adding rainfall. Leave out the settings for features you do not use.*

**What happens when you leave an entry out?**

| Setting | When omitted |
|---|---|
| [Geographic input](users_guide/geoinfo.md) `fn_geoinfo` | Read `&list_geoinfo` from the same file (geographic input must still be provided) |
| [Initial conditions](users_guide/initial.md) `fn_initial` | Start dry |
| [Shallow water computation](users_guide/swflow.md) `fn_enc` | Compute water flow with the default numerical settings |
| [Boundary conditions](users_guide/boundary.md) `fn_boundary` | All four sides of the domain are impermeable walls (no water passes through) |

The additional features below stay disabled unless you specify their `fn_XXX` entries.

**Features you can add**

| Feature | Configuration-file entry | namelist group |
|---|---|---|
| [Nesting](users_guide/nest.md) | `fn_nest` | &list_nest |
| [Tide and sea surface](users_guide/tide.md) | `fn_tide` | &list_tide |
| [Coastal wave field](users_guide/wavefield.md) | `fn_wavefield` | &list_wavefield |
| [Wave-driven longshore transport](users_guide/geomorph.md#wave-driven-longshore-transport-fn_wave) | `fn_wave` | &list_wave (needs f_fluvial=1 in fn_geomorph) |
| [Internal hydraulic structures](users_guide/structure.md) | `fn_structure` | &list_struct_pump / culvert / diversion / dam |
| [Ponds](users_guide/geoinfo.md#ponds) | `fn_rscap` in the geographic information | &list_geoinfo |
| [Drag of trees and forests](users_guide/geoinfo.md#drag-of-trees-and-forests) | `fn_vegdrag1` in the geographic information | &list_geoinfo |
| [Channels](users_guide/channel.md) | `fn_channel` | &list_channel (+ breach) |
| [Precipitation](users_guide/forcing.md#precipitation-list_precip) | `fn_precip` | &list_precip |
| [Rainfall interception](users_guide/forcing.md#rainfall-interception-list_intercept) | `fn_intercept` | &list_intercept (+ model-specific) |
| [Weather forcing fields](users_guide/forcing.md#meteorological-forcing-field-list_meteo) | `fn_meteo` | &list_meteo |
| [Evapotranspiration](users_guide/forcing.md#evapotranspiration-list_evap) | `fn_evap` | &list_evap |
| [Snow accumulation and snowmelt](users_guide/forcing.md#snowpack-and-snowmelt-list_snow) | `fn_snow` | &list_snow |
| [Glaciers](users_guide/glacier.md) | `fn_glacier` | &list_glacier |
| [Lava flows](users_guide/lavaflow.md) | `fn_lavaflow` | &list_lavaflow |
| [Prescribed bed motion](users_guide/bedmotion.md) | `fn_bedmotion` | &list_bedmotion |
| [Groundwater](users_guide/gwflow.md) | `fn_gwflow` | &list_gwflow (+ model-specific) |
| [Fresh and salt water layers](users_guide/salt.md) | `fn_salt` | &list_salt |
| [Sediment and landform change](users_guide/geomorph.md) | `fn_geomorph` | &list_geomorph |
| [Trees washed out and overturned](users_guide/vegloss.md) | `fn_vegloss` | &list_vegloss (needs `fn_vegdrag1` in the geographic information) |
| [Driftwood](users_guide/driftwood.md) | `fn_driftwood` | &list_driftwood |
| [Building destruction and debris](users_guide/bldgdebris.md) | `fn_bldgdebris` | &list_bldgdebris |
| [Where drifting objects go](users_guide/drifters.md) | `fn_drifters` | &list_drifters |
| [Water quality](users_guide/wq.md) | `fn_wq` | &list_wq |
| [Soil Water Index](users_guide/swi.md) | `fn_swi` | &list_swi |
| [Vertical unsaturated flow runoff](users_guide/vz.md) | `fn_vz` | &list_vz (+ &list_vz_column / &list_vz_zone) |
| [Storage function runoff of zones](users_guide/sfm.md) | `fn_sfm` | &list_sfm (+ &list_sfm_zone) |
| [Paddy-field storage and paddy-field dams](users_guide/paddy.md) | `fn_paddy` | &list_paddy |
| [Measurement](users_guide/record.md) | `fn_record` | &list_record |

For examples to build on, see the [working setup in test/wave](../../test/wave/en/README.md)
or the [annotated parameter list](../../examples/List_samples/en/list_sysparam.txt).

## How to read a parameter file

A parameter file is a text file in Fortran **namelist format**.

```
&list_sysparam            ! start of a group
  dt = 0.01               ! "name = value" entries; ! starts a comment
  tt = 8.0
  fn_geoinfo = "-"        ! strings are quoted
/                         ! end of the group
```

- Entries may appear in any order; parameters you do not write take
  their default values.
- Arrays can be written line by line with subscripts, as in
  `prval(:,1) = 0, 15`.
- **A parameter name that does not exist (a misspelling) stops the run
  with an error**. When a parameter has been renamed in a version
  update, the same mechanism detects it and the error message points
  you to the new name.
- **Mistakes in the groups stop the run too, before the computation starts,
  and the message shows the line of the mistake**: a misspelt group name, a
  missing `/` at the end, a setting written outside the groups, and so on
  ([Messages about mistakes](#messages-about-mistakes)).
- Write explanations and notes behind a `!`. Text outside the groups is not
  read, so it does not need a `!`, but text in the form `name = value` is
  taken for a setting in the wrong place and stops the run.
- Close the quotation marks of a string on the same line.
- The last group is read even if the file does not end with a line break.
- Error messages and runtime output are in English (we prioritize the
  ability of users worldwide to search and ask about them; Japanese
  explanations are the documentation's job).

### Messages about mistakes

When a settings file has one of the following mistakes, the run stops before
the computation starts and shows a line such as
`ERROR: list_sysparam: line 12 of param.txt: …`. `line 12` is the number of the
line and `param.txt` the name of the file.

| Part of the message | Mistake and how to correct it |
|---|---|
| `there is no group named &list_…` | The name of the group is misspelt. If there is a similar name, it follows `did you mean` |
| `… has no / at its end` | The closing `/` is missing. If `full-width character` follows, the `/` is a full-width one |
| `the quotation mark is not closed` | A quotation mark is not closed on the same line |
| `a / outside quotation marks ends the group …` | A `/` outside quotation marks ends the group. Write `0.1` for `1/10`, put file names and dates in quotation marks, and write units (`m3/s`) behind a `!` |
| `… is outside the groups and is not read` | A setting stands behind the `/` that ends the group, or the `&` at the beginning of a group is missing or is a full-width `＆`. If it is a note, put a `!` in front of it |
| `put only one & …`<br>`put a half-width space or a line break …` | Two `&` were written, or an extra character such as a full-width space stands right after the name of the group |
| `… is written twice …` | There are two groups with the same name. Only the first one is read, so combine them into one |
| `Cannot match namelist object name …`<br>`Equal sign must follow …`<br>`Bad …` | A mistake inside a group. Near the word shown at the end, look for a misspelt variable, a missing `=` or quotation mark, a note without `!`, a full-width character, or too many values (these three are the words of gfortran and differ between compilers) |
| `End of file` | The group named after `ERROR:` is not in the file |

Only mistakes in the way of writing can be found. **The following are not
reported**.

- Wrong values (units, orders of magnitude, places). Look at
  [Z0000 and the amount of water in the output](users_guide/io.md) after the run.
- A `&list_XXX` left in the original file while `fn_XXX` names another file, and
  groups that the chosen model does not use.
- Groups whose name ends with `_` and a number, such as `&list_precip_1`. You can
  keep settings that you do not use in this way.

### How to read the basis of a default

The explanation page of each chapter (or the chapter page where there is
no explanation page) has a section "**Parameters and the basis of their
defaults**". Each cell of its "Basis" column starts with one of the labels
below. Use them to decide whether a default can be used as it is or must
be calibrated. Literature values carry a footnote, and the bibliography is
in the "References" section at the end of each page.

| Label | Meaning | What to do |
|---|---|---|
| **literature value** | a value from the literature or another model (source in a footnote) | usable as is; when your case differs from the conditions of the source, replace it from the source's tables |
| **customary value** | a standard value widely used in practice or textbooks (no single source) | usable as is; replace it when measurements exist |
| **verification case** | a value chosen with this model's test / examples (linked) | a choice of numerical behaviour; normally left alone |
| **derived** | follows from other parameters or from theory (the formula is given) | follows when the underlying quantity changes |
| **method** | a model option (flag) whose default is the recommended method | pick the method for your case from the chapter's "recommended values by pattern" |
| **empirical** | weak basis, a placeholder chosen during development | meant to be calibrated; check the sensitivity |
| **calibration** | has no universal value and is calibrated case by case | the default is only a starting point |
| **numerical** | a stabilisation, regularisation or iteration setting of the numerics | no physical meaning; normally unchanged |
| **given** | a quantity you supply for your case (default 0 or "none") | always supply it |
| **compatibility** | a default that keeps the earlier behaviour | for new runs, see the recommended values |

Hints on where to look when revising a default (tables from soil texture
to conductivity, from land use to roughness, and so on) follow each table
as "Where to look when revising the defaults".

To compare with results run with an earlier version, see the table
"**Changes that altered results (for comparing with earlier versions)**" at
the end (before the references) of the explanation page of each chapter, or
of the chapter page where there is no explanation page. It lists the bug
fixes, default changes and formula changes that altered results, newest
first, with the date, the effect on the results and the section of the
development record, and gives the settings that reproduce earlier results
for default changes (chapters without such changes have no table). The body
of each page describes only the behaviour of the current version, in the
present tense.

## Running a computation

```bash
./encflow param.txt
```

You run ENCflow by giving it a single parameter file. To set up the
executable, just place a link to `bin/encflow` (or a copy of it) in
the directory where you want to compute -- it works anywhere
([installation guide Sec. 3.4](install.md#34-run-your-computations-anywhere)).

The first line on the screen is **where you are** (the directory in which
you started the program).

```text
main: working directory: /home/taro/ENCflow/work/valley
reading list_sysparam in param.txt
```

The name of the parameter file, and the places of the input data and the
results written in it (`dir_data`, `dir_result` and so on), are relative
to this directory unless they begin with `/`. When a run stops with
`cannot open …`, look at this line first and check that you are where you
think you are. The path may contain your user name, so take care when you
show your screen to others (the line is not written to the log `Log.txt`).

Next come the configuration loading progress and
monitoring columns such as time, conserved quantity S, Runge-Kutta
application rate, and Courant number (how to read the columns:
[tutorial Step 1](../../tutorials/wave/en/README.md#running);
selecting columns: f_disp_\* -- see the
[input and output chapter](users_guide/io.md)).

Results are written to the output directory (default `result/`) as
distribution files (`H0001.txt` etc.), the computation log `Log.txt`,
and a copy of the parameters used. The file naming scheme and formats
are collected in the [input and output chapter](users_guide/io.md).

To end a run early and use the results up to that moment, type
`touch result/stop.txt` in another terminal. The run ends within about a
second, after writing the distributions of the maxima (`H9999.txt` etc.).
The command also appears on the screen at the start of the run
([Ending a run early](users_guide/io.md#ending-a-run-early)).
`Ctrl+C` (hold the `Ctrl` key and press `C`) stops a run as well, but then
only the distributions and the records up to that moment remain, not the
distributions of the maxima
([When a run is stopped part-way](users_guide/io.md#when-a-run-is-stopped-part-way)).

When a computation stops midway, ENCflow identifies the cause and
**stops with an explicit error** (it never silently continues with
invalid values). The message includes the offending parameter name
and file name, so check those first.

## User routines

For cases where you want to specify terrain or initial conditions by
formulas or code (idealized experiments, benchmarks), there is a
mechanism of user routines invoked by name.

```
&list_initial
  f_user_routine = "wave_hump"   ! identifier of a registered routine
/
```

The registered identifiers are listed at the top of
`src/user_geoinfo.f90` (terrain) and `src/user_initial.f90` (initial
conditions). To write your own, duplicate the `template` at the end
of each file, register an identifier, and rebuild. The procedure, the
variables you can use and the **index contract** (arrays are allocated
only over the window of the domain mask, so loops run over
`lbound`/`ubound`) are explained step by step in
[Writing user routines](users_guide/user_routines.md). User routines are
not used in ordinary computations with real data.

## Finding features by task

A short table of only the common combinations. Each phenomenon links to its key points and caveats in
[Use cases](users_guide/usecases.md), which has the full list by field (with examples, and the phenomena not yet supported).
Sediment and landform change covers many kinds of phenomena; the [guide map](users_guide/geomorph_guide.md) helps you
choose the features together with an explanation of how the phenomena work.

| What you want to do | Chapters |
|---|---|
| [Rainfall-runoff (flood runoff analysis)](users_guide/usecases.md#uc-runoff) | [Rainfall-runoff](users_guide/runoff.md) + [Rainfall and weather](users_guide/forcing.md) + [Groundwater](users_guide/gwflow.md) |
| [River flood inundation (fluvial)](users_guide/usecases.md#uc-river-flood) | [Geographic information](users_guide/geoinfo.md) + [Boundary conditions](users_guide/boundary.md) (+ [Channels](users_guide/channel.md), [Structures](users_guide/structure.md)) |
| [Levee breach flooding](users_guide/usecases.md#uc-levee-breach) | [Channels](users_guide/channel.md), or [Prescribed bed motion](users_guide/bedmotion.md) |
| [Pluvial flooding with sewer drainage and surcharge](users_guide/usecases.md#uc-sewer) | [Groundwater](users_guide/gwflow.md) |
| [Run-up of storm surges and tsunamis](users_guide/usecases.md#uc-surge-runup) | [Tide and sea surface](users_guide/tide.md) |
| [Fault tsunamis and coastal uplift and subsidence](users_guide/usecases.md#uc-fault-tsunami) | [Prescribed bed motion](users_guide/bedmotion.md) + [Boundary conditions](users_guide/boundary.md) |
| [Coastal wave height and direction](users_guide/usecases.md#uc-waves) | [Coastal wave field](users_guide/wavefield.md) |
| [River mouths where a flood, a storm surge and high waves overlap](users_guide/usecases.md#uc-estuary-compound) | [Boundary conditions](users_guide/boundary.md) + [Coastal wave field](users_guide/wavefield.md) |
| [Sea-water intrusion into aquifers and its retreat](users_guide/usecases.md#uc-intrusion) | [Fresh and salt water layers](users_guide/salt.md) + [Groundwater](users_guide/gwflow.md) |
| [Pollutant runoff, first flush](users_guide/usecases.md#uc-first-flush) | [Water quality](users_guide/wq.md) |
| [Rain-induced landslides → debris flows → inundation](users_guide/usecases.md#uc-landslide-debris) | [Sediment and landform change](users_guide/geomorph.md) + [Groundwater](users_guide/gwflow.md) |
| [Floods and debris flows with driftwood](users_guide/usecases.md#uc-driftwood) | [Driftwood](users_guide/driftwood.md) (+ [Sediment and landform change](users_guide/geomorph.md)) |
| [River-bed change, flushing of river-mouth bars](users_guide/usecases.md#uc-river-bed) | [Sediment and landform change](users_guide/geomorph.md) (+ [Tide and sea surface](users_guide/tide.md)) |
| [Runout of lava flows, lava fields](users_guide/usecases.md#uc-lava) | [Lava flows](users_guide/lavaflow.md) |
| [Snowmelt floods, snowmelt with rain](users_guide/usecases.md#uc-snowmelt) | [Rainfall and weather](users_guide/forcing.md) |
| Comparison with gauging stations / discharge transects | [Measurement](users_guide/record.md) |
| Splitting long runs / scenario branching | [Suspend and restart](users_guide/restart.md) |
| GIS data (GeoTIFF etc.) input and output | [Coordinate systems](users_guide/coordinates.md) + [input and output](users_guide/io.md) |
| Large-scale runs / cluster execution | [Parallel execution](users_guide/parallel.md) |
| Driving the run from Python / coupling with other models | [Interoperability (BMI)](../../bmi/README.en.md) |
