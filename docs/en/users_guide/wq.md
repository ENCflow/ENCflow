# Water Quality and Load Runoff (&list_wq)

> English mirror of docs/users_guide/wq.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

Handles load input, advective transport, decay, settling,
infiltration entrainment, Kd two-phase partitioning, and transport
through groundwater of a single substance. Usable for runoff analyses
of pollutant loads, radionuclide migration, basin-scale heavy-metal
transport, tracer experiments, and so on. Substances that evaporation
concentrates, such as salt, are handled by adding horizontal mixing, a
solubility and the dissolution of the precipitate
([concentration by evaporation, precipitation and dissolution](#concentration-by-evaporation-precipitation-and-dissolution-wq_csat-wq_kdis)).
Enable it with `fn_wq`. The primer
[The advection-dispersion equation: advection, diffusion and dispersion](advection_dispersion.md)
explains from the beginning how advection, diffusion and dispersion differ
and how a substance spreads. The equations of each process and the sources
of the representative values are in [Water-quality models](wq_models.md).

**Contents**

- [Substance properties](#substance-properties)
- [How loads are given (superposable)](#how-loads-are-given-superposable)
- [Horizontal mixing (wq_diff)](#horizontal-mixing-wq_diff)
- [River dispersion (wq_disp_l, wq_disp_t)](#river-dispersion-wq_disp_l-wq_disp_t)
- [Single-phase settling (wq_vs)](#single-phase-settling-wq_vs)
- [Two-phase partitioning of sorbing substances (Kd; e.g. heavy metals)](#two-phase-partitioning-of-sorbing-substances-kd-eg-heavy-metals)
- [Surface buildup + washoff (nonlinear L-Q)](#surface-buildup--washoff-nonlinear-l-q)
- [Concentration by evaporation, precipitation and dissolution (wq_csat, wq_kdis)](#concentration-by-evaporation-precipitation-and-dissolution-wq_csat-wq_kdis)
- [Transport through groundwater (infiltration → lateral flow → seepage)](#transport-through-groundwater-infiltration--lateral-flow--seepage)
- [Reservoirs and retention ponds](#reservoirs-and-retention-ponds)
- [Combination with paddy-field storage](#combination-with-paddy-field-storage)
- [Transfer by structures and withdrawals](#transfer-by-structures-and-withdrawals)
- [Sanitary risk of sewer surcharge (with the conduit continuum layer)](#sanitary-risk-of-sewer-surcharge-with-the-conduit-continuum-layer)
- [Output and monitoring](#output-and-monitoring)
- [Tests and examples](#tests-and-examples)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)

```
&list_wq
  wq_c0 = 0.0                    ! initial concentration (mg/L)
  wq_thalf = 8.0                 ! half-life of 8 days (example: I-131)
  ! point source: 2 g/s from cell (50,60)
  wq_pt_cell(:,1,1) = 50, 60
  wq_pt_load(1) = 2.0
/
```

The minimal input to "just try it" is **fn_wq with one initial
concentration or one load** (without decay, settling or partitioning the
substance is a conservative tracer = extent and dilution).

```
&list_wq
  wq_c0 = 100.0                  ! a 100 mg/L tracer on the initial water everywhere
/
```

How to read the results is summarized in [Output and
monitoring](#output-and-monitoring) at the end of this page (the [fields](#fields) of the
concentration C, the subsurface pool Cg and the surface buildup pool B, the [ledger](#ledger)
`result/wq.csv`, the columns of [probes and transects](#probes-and-transects),
[restart](#restart) and [checking the budget](#checking-the-budget)). Each feature section
also has a short note on the outputs that concern that feature.

![Substance budget of water quality (inputs, stores, transfers and removal)](../../figs/wq_budget_en.svg)

**Figure 1:** Where a single substance enters and where it moves (a), the two settling treatments
(b) and how to read the ledger (c). Orange marks external inputs, blue transfers from the surface
into the stores, green returns to the surface, and the grey dashed arrows removal from the system.
The `_g` names are mass columns [g] of `result/wq.csv`; the concentration C [mg/L] and the current
surface mass `mass_surface_g` [g] are different quantities. Conduit water is a fixed-concentration
input, not a path that carries mass from the inlets through the pipes and back. There is no
residual column; the closure is checked by adding and subtracting the columns
([checking the budget](#checking-the-budget)).

## Substance properties

Equations of decay, settling, partitioning, mixing and precipitation and the sources of the representative values: [supplement](wq_models.md) §2–§4, §7–§9.

| Parameter | Default | Meaning |
|---|---|---|
| f_wq | 1 | 0 temporarily disables while keeping the file |
| wq_c0 | 0 | Initial concentration (mg/L, uniform) |
| fn_wq_c0 | "" | Map file of the initial concentration (mg/L). Exclusive with wq_c0 ([initial concentration](#initial-concentration)) |
| wq_thalf / wq_k20 | - | Decay: half-life (day) or first-order decay coefficient (1/day). Mutually exclusive |
| wq_vs | — | Settling velocity (m/day). Single-phase treatment of total mass ([single-phase settling](#single-phase-settling-wq_vs)); mutually exclusive with wq_kd. Select the destination with f_wq_settle |
| wq_kd | - | Equilibrium partition coefficient (L/kg). Two-phase dissolved/particulate partitioning ([two-phase partitioning](#two-phase-partitioning-of-sorbing-substances-kd-eg-heavy-metals); requires f_suspend) |
| wq_diff | — | Horizontal mixing coefficient (m²/s). Adds a diffusion proportional to the concentration difference between wet cells ([horizontal mixing](#horizontal-mixing-wq_diff)). No mixing when omitted |
| wq_disp_l | — | Strength of the dispersion along the flow (multiple of depth × shear velocity). It decides the peak and the passage time of a substance that entered a river in a short time ([river dispersion](#river-dispersion-wq_disp_l-wq_disp_t)). When omitted, the same as wq_disp_t; no dispersion when both are omitted |
| wq_disp_t | — | Strength of the mixing across the flow (same unit). 0 when omitted |
| wq_csat | — | Solubility (mg/L). The excess, and the substance of cells that dry up, precipitate into the surface buildup pool and dissolve into unsaturated water ([concentration by evaporation, precipitation and dissolution](#concentration-by-evaporation-precipitation-and-dissolution-wq_csat-wq_kdis)). No upper limit on the concentration when omitted |
| wq_kdis | — | Mass-transfer coefficient of the dissolution of the precipitate (m/day). Needs wq_csat. When omitted, precipitate touched by water dissolves instantly up to saturation |
| f_wq_settle | 0 | Destination of settling. 0: lost to the riverbed, 1: to the surface buildup pool (resuspension cycle). 1 needs a positive wq_vs or wq_kd (stops at initialization otherwise) |
| f_wq_infil | 1 | Behavior at infiltration. 0: remains on the surface (for particulate substances), 1: entrained at the current concentration into the subsurface pool (for dissolved substances) |
| wq_rg | 1 | Retardation factor R (>= 1) for subsurface transport. Reduces the effective concentration of groundwater advection and seepage return to 1/R ([retardation factor](#retardation-factor-wq_rg)). Specifying it explicitly requires f_wq_infil=1 (combining it with 0 is stopped at initialisation with an error) |

**Outputs for this section**: `decay_g` (decay) and `settle_g` (settling) of the [ledger](#ledger).
The concentration [field](#fields) `C0001...` is the value after decay and settling and, with
two-phase partitioning, the sum of the dissolved and particulate phases.

### Representative values by substance (a starting point)

Because water-quality properties differ by orders of magnitude between
substances, ENCflow sets no defaults (with no decay, settling or
partitioning the substance runs as a conservative tracer) and lists
representative values instead. All of them span 1-2 orders of
magnitude, so bracketing with a low and a high case is the practical
approach (sources in developer.md §66; for the salt rows §145.3 and
§8 of the [supplement](wq_models.md#8-concentration-by-evaporation-precipitation-and-dissolution)).

| Substance type | Decay | Settling / partitioning | Subsurface | Notes |
|---|---|---|---|---|
| Conservative tracer (salinity, dye, turbidity index) | none | none | f_wq_infil=1, wq_rg=1 | Extent and dilution; the first thing to run |
| Salt (sodium chloride; lakes, reclaimed land and irrigated fields concentrated by evaporation) | none | wq_csat 3.6e5 mg/L (about 360 g dissolve in 1 L of water). Omit wq_kdis (dissolves at once when wetted) | f_wq_infil=1, wq_rg=1 | Give the mixing of lakes and bays with wq_diff. Seawater is about 35 g/L (wq_sea_conc). See [concentration by evaporation, precipitation and dissolution](#concentration-by-evaporation-precipitation-and-dissolution-wq_csat-wq_kdis) |
| Sparingly soluble salts (gypsum and the like) | none | wq_csat 2–3e3 mg/L (gypsum roughly 2-2.6 g/L) | same as above | Precipitates early during evaporation, and dissolves only up to the saturation concentration when the water returns |
| Coliforms / pathogen indicators (sewer surcharge, CSO) | wq_k20 1-5 /day (T90 = ln 10 / k gives 0.5-2.3 days; faster still, a few hours, in strong summer sunshine, slower, several days, in cloudy, rainy or winter weather) | none (wq_kd 1e3-1e4 to see attachment to turbidity) | f_wq_infil=0 (stays on the surface) | Concentrations in the [representative values for sewer surcharge](#representative-values-a-starting-point) |
| Organic pollution (BOD), ammonia | wq_k20 0.1-0.5 /day (Streeter-Phelps deoxygenation coefficient) | none | f_wq_infil=1 | Dissolved oxygen is not solved |
| Nutrients (nitrate), dissolved salts | none to 0.01 /day | none | f_wq_infil=1, wq_rg=1 | Returns through groundwater seepage |
| Turbidity / SS (particulate) | none | wq_vs 0.3-10 m/day (clay 2 um 0.3, silt 10 um 8; Stokes) | f_wq_infil=0 | f_wq_settle=1 for the resuspension cycle |
| Heavy metals (Zn, Cu, Pb; mainly particulate) | none | wq_kd 1e3-1e5 L/kg (Zn 1e3, Cu 3e3, Pb 1e4-1e5; requires f_suspend) | f_wq_infil=1, wq_rg 1e2-1e4 | [Two-phase partitioning](#two-phase-partitioning-of-sorbing-substances-kd-eg-heavy-metals) |
| Radiocesium (Cs-137) | wq_thalf 11019 day (30.17 yr) | wq_kd 1e3-1e4 L/kg (strong sorption to clay; requires f_suspend) | f_wq_infil=1, wq_rg 1e3-1e4 (R = 1 + rho_b Kd / theta; rho_b [kg/L], Kd [L/kg]) | Long-term catchment behavior |
| Pesticides, dissolved organics | wq_thalf 10-60 day | wq_kd 1-100 L/kg (Koc x organic-carbon fraction) | f_wq_infil=1, wq_rg 2-100 | Degradation rate depends on temperature and radiation |

## How loads are given (superposable)

The input paths are **superposed**, not mutually exclusive (they can be
combined, e.g. background load + specific sources). The input paths and their ledger
columns are summarized in the top row of Figure 1(a).

Number the point- and area-source groups from 1 without gaps (a gap in the numbering and a load
on a group without cells stop the run at initialization). Give loads and concentrations of 0 or
more, in time series too (negative values stop the run at initialization). The sea cells of the
sea mask hold no mass, so no load is put into them: a point or area source whose cells include a
sea cell stops the run at initialization, and the distributed source, the rainfall concentration
and surface buildup skip sea cells.

**Outputs for this section**: the input columns of the [ledger](#ledger) (point sources
`in_point_g`, area sources `in_area_g`, distributed source `in_map_g`, rain `in_rain_g`, segment
inflows and side-Neumann edges `in_edge_g`, water-level cells `in_stage_g`, the sea `in_sea_g`).
`in_sea_g` is added only in runs that give `wq_sea_conc`. The spreading of the substance that
entered is seen in the [field](#fields) `C0001...`.

### Point and area sources

The cell set of each group can also be given by file (`fn_wq_pt_cell`, `fn_wq_ar_cell`; one
cell per line as "i j"; exclusive with inline entry), and cell coordinates (i, j) are
**1-based** (beware of 0-based GIS numbering; see
[the coordinate systems chapter](coordinates.md)).

**Point sources (outfalls etc.)** - cell group + load (g/s, total over
the group)

```
  wq_pt_cell(:,1,1) = 50, 60          ! cells of group 1
  wq_pt_load(1) = 2.0                 ! constant load (g/s)
  !wq_pt_series(:,1,1) = 0.0, 2.0     ! or a time series (elapsed days, g/s)
```

**Diffuse sources (farmland etc.)** - cell group + unit load
(kg/ha/day)

```
  wq_ar_cell(:,1,1) = ...
  wq_ar_load(1) = 0.5                 ! constant unit load (kg/ha/day)
  !wq_ar_series(:,1,1) = 0.0, 0.5     ! or a time series (elapsed days, kg/ha/day)
```

### Distributed diffuse source (unit loads by land use)

Given as a cell-wise distribution over the whole domain.

| Parameter | Default | Meaning |
|---|---|---|
| fn_wq_map | "" | Distribution file of unit loads (kg/ha/day) |
| wq_map_factor | 1 | Multiplier on the distribution (for calibration) |
| f_wq_map | 0 | Interpretation of the distribution. 0: injected directly into surface water, 1: buildup rate into the surface buildup pool |

### Rainfall concentration (wet deposition)

Domain-wide input as "rainfall reaching the surface x concentration": `wq_rain_conc`
(constant, mg/L) or `wq_rain_series` (elapsed days, mg/L). The substance
rides on liquid rain only. Snowfall carries none, and snowmelt is clean
water ([snowpack and snowmelt](forcing.md#snowpack-and-snowmelt-list_snow)).
The substance of rain intercepted by the canopy
([rainfall interception](forcing.md#rainfall-interception-list_intercept))
leaves the system with the water and is not counted as a ledger input either. Like the rain water, the substance
of the rain reaches the surface before the infiltration, so rain soaking into the ground carries
the substance at the concentration of the rain ([Changes that altered results](wq_models.md#11-changes-that-altered-results-for-comparing-with-earlier-versions)).

### Concentration of water entering from boundaries and the sea

**Boundary inflow concentration** - per segment-inflow number of
[Boundary conditions](boundary.md), `wq_in_conc(n)` (constant) or
`wq_in_series(:,:,n)` (time series). Each step takes the concentration at the start
time of that step (the start time of the run for the first step, and the saved time for
the first step after a restart;
[Changes that altered results](wq_models.md#11-changes-that-altered-results-for-comparing-with-earlier-versions)).

**Boundary concentration of water-level cells** - the water-level (stage)
cells of [Boundary conditions](boundary.md) are outside water for the
substance (the same as the sea cells of the sea mask). Substance that flows
into a water-level cell leaves the system, and water entering from a
water-level cell carries the concentration `wq_stage_conc(n)` (constant) or
`wq_stage_series(:,:,n)` (time series = days elapsed, mg/L), per number of
the water-level cell group (the timing is the same as for the boundary inflow
concentration). When omitted, it is clean water (concentration 0). Use it to give the concentration of water entering through a backwater
or tidal boundary (that of a downstream lake or of the sea, for example).

**Concentration of water entering from the sea** - the sea cells of the sea mask of
[Tide and sea level](tide.md) hold no mass, and by default water entering the land from the
sea is clean. With `wq_sea_conc` (mg/L), the water that enters the land from sea cells with a
flood tide, a storm surge or a tsunami carries that concentration (about 35000 for the
salinity of seawater). Substance that left to the sea stays out of the system (water that
left with the ebb enters again with the given concentration at the next flood). Horizontal
mixing (wq_diff) does not act towards sea cells. Groundwater exchanges water with the sea
only in the subsurface saltwater zone of the [fresh-salt two-layer model](salt.md)
(`f_salt_gw = 1`), and carries no substance there either, so this concentration only affects
water that enters over the surface.

### Initial concentration

A uniform value is given by `wq_c0`, values that differ by place
by the map file `fn_wq_c0` (mg/L; the same format and orientation as the terrain); give one
of the two. The initial water (the depth of the initial condition) carries that concentration.
Use it, for example, to put a salt lake and fresh rivers in one run. Nothing is placed on sea
cells. Only surface water carries the concentration: the subsurface mass pool, retention ponds
and the pools of dams and lakes start at 0 (a dam with initial storage starts with clean water;
to see the load of baseflow, a spin-up run or a restart from a save is needed). When a cell
with a cross-section shape has initial water, the column amount is set to concentration ×
depth (not the rectangular-equivalent depth of the section), so the initial concentration and
mass differ from the given values (a known compromise).

### Time series and input limits

Times in the load and concentration time series are **elapsed days** from t=0. Time series are
interpolated linearly, and outside their range the end values are used. Point sources, area
sources and the rainfall concentration are read at the end of the step, and the segment-inflow
concentration and the boundary concentration of water-level cells at the start of the step. The
input limits are 20 groups each for point and area sources, 400 cells per group by inline entry
(no limit when given by file), 400 points per time series, 40 segment inflows and 50 water-level
cell groups.

## Horizontal mixing (wq_diff)

How mixing works: [primer](advection_dispersion.md#diffusion). Equation and the sources of the guide
values: [supplement](wq_models.md#7-horizontal-mixing).

With advection alone, the substance only moves with the water and does not mix with the
neighbouring water (dense water far from an inflow is merely pushed along by the fresh water).
With `wq_diff` [m²/s], a diffusive flux proportional to the concentration difference is added
between wet cells (mixing coefficient D). Use it to represent, with one coefficient, the
horizontal mixing by wind and eddies in lakes, bays and wide rivers. In rivers, the
[river dispersion](#river-dispersion-wq_disp_l-wq_disp_t), a mixing that follows the direction and
the strength of the flow, is also available (when both are given, they are added).

- It does not act towards dry cells, the sea cells of the sea mask, or the outside of the domain
  (a face that passes no water passes no substance), except at a side Neumann edge (next item). The
  edges of virtual walls (channel levees, seawalls, and the bunds and outlets of paddy plots) pass no
  mixing either, even during overflow (advection counts what the water flowing over the wall carries;
  an open breach is not a wall).
- A uniform concentration stays uniform, and mass is conserved. It is a transfer within the
  surface, so the ledger columns do not change, but it also acts towards water-level cells
  (water outside the system), and that part goes to `out_stage_g` and `in_stage_g`. At a side Neumann
  edge (type 3), water also mixes with the water that continues outside, and that part goes to
  `out_edge_g` and `in_edge_g`.
- It is explicit, so D has an upper limit set by the time step (D ≤ about 0.35 Δx²/Δt on
  the default square grid). A larger value stops at initialization and the limit is printed.
  This limit does not count the passage-width factor (an opening correction that can exceed
  1), so next to such links the solution can overshoot near the limit (the guide values of D
  are normally far below this limit).
- The value is a calibrated quantity. Guide values: transverse mixing in rivers is
  0.15–0.6 × depth × shear velocity (straight channels to gently meandering natural rivers);
  horizontal mixing in lakes and the sea grows with the size of the patch, about 0.6 m²/s at
  1 km, 8 m²/s at 10 km and 100 m²/s at 100 km (sources in the supplement; Figure 2).
- When computing with [time compression](time.md#time-compression-long-term-water-and-salt-balances), multiply D by the same factor.

![Guide values of the mixing coefficient and the size of the numerical diffusion of the transport](../../figs/wq_mixing_en.svg)

**Figure 2:** Guide values of the mixing coefficient D (transverse mixing in rivers, horizontal
mixing in lakes and the sea) compared with the numerical diffusion of the transport (first-order
upwind and the default MUSCL, along and across the flow), plotted against velocity × grid spacing
uΔx. A D smaller than the numerical diffusion barely changes the concentration field. The lines for
the direction across the flow give the largest value, reached where the flow is oblique to the grid. Where the flow
follows an axis of the grid or a direction of 45°, the numerical diffusion across it is almost 0
and the given mixing appears in the result as it is. For a river on a 10 m grid, where the flow is
oblique, the transverse numerical diffusion of MUSCL is 3–11 times the transverse mixing of the
river, so a given mixing changes the transverse spread little. With cells of up to 100 n times the
depth (n is the Manning roughness; 3 times for n = 0.03 and 1.5 times for 0.015), the numerical
diffusion is smaller than the mixing of a gently curving river even there. In a lake, mixing at
1–10 km scales exceeds the numerical diffusion and wq_diff works. The MUSCL values were measured
with a cloud of 2 cells (standard deviation) in uniform flow and are a guide
([supplement](diagonal_diffusion.md#scalar-flux) §3.5).

**What it cannot do, and limits of accuracy**

- Wind-driven currents and density-driven circulation themselves are not solved. The speed of
  mixing is given data, uniform over the domain (differences by place, depth or velocity
  cannot be given; a mixing that varies with the depth and the velocity is given by the river
  dispersion).
- On links that involve cells whose building porosity is below 1, and on links between a channel
  with a subgrid width and cells that are not channel cells, the open fraction of the link is
  estimated by the smaller of the porosities and plan-area fractions of the two sides (a rough
  guide; supplement §7.2). The shape of a cell with a cross-section shape enters only through the
  face depth (the rectangular-equivalent depth).
- Numerical diffusion remains even with the default transport scheme (per-link MUSCL), so a
  small D is buried in it (Figure 2; compare with the estimate in §1.2 of the
  [supplement](wq_models.md#12-numerical-diffusion)).
- It mixes with the same strength in every direction, so it cannot represent how a substance that
  entered a river in a short time (an accident or an injection) spreads along the flow by the
  velocity difference between the surface and the bed. A larger D also mixes too fast across the
  river ([supplement](wq_models.md#7-horizontal-mixing) §7.4). Give the spreading along the flow
  with the river dispersion.

Examples: [test/wqsalt](../../../test/wqsalt/en/README.md) (the variance of a substance in still
water grows as 2·D·t; virtual walls pass no mixing),
[examples/terminal_lake](../../../examples/terminal_lake/en/README.md) (the salinity distribution
of a lake with and without mixing),
[examples/canal_tracer](../../../examples/canal_tracer/en/README.md) (a tracer experiment in a
canal, compared also with runs that use only D in place of the river dispersion).

**Outputs for this section**: the [field](#fields) `C0001...`. The adopted D and the stability
number (1 or less) are printed at the start of the run.

## River dispersion (wq_disp_l, wq_disp_t)

How dispersion works: [primer](advection_dispersion.md#dispersion). Equations, the way of computing and the
sources of the guide values: [supplement](wq_models.md#7-horizontal-mixing).

A substance that entered a river moves partly with the fast water near the surface and partly with the
slow water near the bed, so it is stretched along the flow (dispersion). A depth-averaged computation
loses this spreading. With `wq_disp_l` and `wq_disp_t`, a mixing of different strength along and across
the flow is added, following the direction of the flow in each cell. The values say how many times the
depth × shear velocity, h u\*, the mixing coefficients are. h u\* is computed from the depth, the
velocity and the roughness of the moment, so when the discharge changes, the strength of the mixing
changes with the flow.

It decides the peak concentration and the passage time of a substance that entered the river in a short
time, by an accident or an injection. The longer the release, the smaller the difference it makes (the
length that serves as a guide is in the [supplement](wq_models.md#7-horizontal-mixing) §7.1).

| How the river is represented | wq_disp_l (along the flow) | wq_disp_t (across the flow) |
|---|---|---|
| Many cells across the width (cells of up to 50 n times the depth; n is the roughness) | 5.93 (the part due to the velocity differences over the depth) | 0.15–0.24 in straight channels, 0.6 in gently curving rivers, more in rivers with sharp bends ([supplement](wq_models.md#7-horizontal-mixing) §7.1) |
| One cell across (catchment runs, for example) | 40–800 in natural rivers (includes the part due to the velocity differences across the river). A formula for an estimate from the width, depth and velocity is in the [supplement](wq_models.md#7-horizontal-mixing) §7.3 | Leave out |

```
&list_wq
  wq_disp_l = 5.93               ! dispersion along the flow (multiple of h u*)
  wq_disp_t = 0.24               ! mixing across the flow (same unit)
  ! point source: 2 g/s from cell (50,60)
  wq_pt_cell(:,1,1) = 50, 60
  wq_pt_load(1) = 2.0
/
```

- With `wq_disp_t` alone, the strength is the same in every direction. With `wq_disp_l` alone, the
  mixing across the flow is 0. A `wq_disp_l` smaller than `wq_disp_t` and negative values stop at
  initialization.
- The faces that pass no substance (dry cells, sea cells, virtual walls and so on) and the exchange at
  side Neumann edges and water-level cells are those of the
  [horizontal mixing](#horizontal-mixing-wq_diff). A uniform concentration stays uniform, mass is
  conserved, and the concentration does not become negative.
- In a river one cell wide, the dispersion along the river has the given strength whatever the
  direction, the bends and the width (`fn_width`) of the river and the building porosity (`fn_gv`)
  ([test/wqdisp](../../../test/wqdisp/en/README.md)). With `f_opening_dynamic = 0`, however (also with 1 in a run
  without the channel mask `fn_rw`), it is weaker in rivers without levees
  ([supplement](wq_models.md#7-horizontal-mixing) §7.4). The dispersion along the flow does not enter a dead-end
  branch without flow.
- In cells where the dispersion is too large for the time step, it is reduced to what can be computed
  stably, with a warning (at the first time, and a summary at the end). On a square grid it is reduced
  when the coefficient along the flow exceeds 0.22–0.25 Δx²/Δt (22–25 m²/s with cells of 10 m and 1
  second, 280–310 m²/s with cells of 50 m and 2 seconds). When the warning appears, use a smaller time
  step.
- Leave the values as they are also with
  [time compression](time.md#time-compression-long-term-water-and-salt-balances): when the velocity
  grows, the dispersion grows by the same factor.
- When a river lies in a finer child grid of a [nested run](nest.md), give the values in the parameter
  files of both the parent and the child.

![How the river dispersion arises, and the concentration 10 km downstream in a river one cell wide](../../figs/wq_dispersion_en.svg)

**Figure 3:** How the river dispersion arises and what it does. (a) The fast water near the surface and
the slow water near the bed stretch the cloud of the substance along the flow (top). The computation
spreads it with the strength `wq_disp_l` along the flow and `wq_disp_t` across it, following the
direction of the flow in each cell (bottom). (b) Concentration 10 km downstream of a release of 10
minutes in a river one cell wide (cells of 50 m, 2 m deep, 1.2 m/s). With the dispersion, the result
nearly falls on the analytical solution of one-dimensional advection and dispersion. Without it, the
peak is about 3 times as high.

**What it cannot do, and limits of accuracy**

- There is one pair of values for the whole domain. A large `wq_disp_l` chosen for a river one cell wide
  also acts on the floodplain, and on rivers with many cells across, in the same run.
- The numerical diffusion of the grid is added to the given values
  ([supplement](wq_models.md#12-numerical-diffusion) §1.2). When the cells are larger than the depth, the
  substance spreads faster than the given values both along and across the flow. In the canal of the example
  canal_tracer (1.6 m deep), a run given 5.93 and 0.24 on cells of 4 m along the flow × 2 m across actually
  mixed 1.4 times as strongly along the flow and 3.8 times as strongly across it. On cells of 4 m × 1 m, the
  factors were 1.1 and 1.3. The values across the flow include the stronger mixing near the banks that comes with the
  [edge depth setting](dry_head_cap.md#42-5-the-same-edge-depth-in-both-directions-on-a-deeply-submerged-slope)
  that reduces the extra resistance of the bank slopes. In a river about 200 m wide (example missouri_dye;
  2.7 m deep, n = 0.015), a run given `wq_disp_t` = 0.6 on cells of 16 m along the flow × 4 m across mixed as
  strongly as 0.77 at 1–4 km downstream and 0.67 at 5–10 km. `f_scalar_flux = 1` in `&list_enc` (default 0)
  reduces the numerical diffusion across the flow (zero in flows along a grid axis or at 45°;
  [§3.5 of the page on numerical diffusion](diagonal_diffusion.md#scalar-flux)). The values up to here are
  without it. With 1, the factors of 1.4 and 3.8 above, on cells of 4 m × 2 m in canal_tracer, become 1.1
  and 0.8. When the river of the example missouri_dye is computed on square cells of 8 m without being
  straightened, the mixing at work is 2.53 and 1.70, and with 1 it falls to 0.94 and 0.74.
- Where a river one cell wide bends on the grid, the numerical diffusion of the advection becomes large.
  In the river of [test/wqdisp](../../../test/wqdisp/en/README.md) that repeats two cells east and one cell
  northeast (cells of 50 m, 1.2 m/s), it added about 18 m²/s on balance, and the peak 10 km downstream was
  0.82 times the analytical solution.
- When `wq_disp_l` is larger than about 6 times `wq_disp_t`, the spreading across the flow becomes larger
  than the given value in flows that follow neither the axes of the grid nor 45° (the price of keeping
  the concentration from becoming negative). The increase is larger while the cloud is narrower than a
  few cells.
- For about 100 depths downstream of the release, the substance is not yet mixed over the depth, and this
  form cannot represent it.
- It acts only on the transport of water quality. For suspended sediment, use
  [`susp_disp_l` and `susp_disp_t`](sediment.md#dispersion-of-suspended-sediment-susp_disp_l-susp_disp_t).
  It does not act on the salt-water layer or driftwood.

Examples: [test/wqdisp](../../../test/wqdisp/en/README.md) (comparison with the theory of the spreading and
with the one-dimensional analytical solution),
[examples/canal_tracer](../../../examples/canal_tracer/en/README.md) (a tracer experiment in a canal; with and
without the dispersion, and different cell sizes),
[examples/missouri_dye](../../../examples/missouri_dye/en/README.md) (a dye test in a large, gently curving river;
the spreading across the river),
[examples/spill_intake](../../../examples/spill_intake/en/README.md) (a spill into a winding river; different
mixing across the river and cell sizes).

**Outputs for this section**: the [field](#fields) `C0001...`. The two adopted values are printed at the
start of the run.

## Single-phase settling (wq_vs)

Equation: [supplement](wq_models.md#31-single-phase-settling-wq_vs).

`wq_vs` [m/day] applies settling to the total substance mass in surface water.
The implementation converts it to `v_s = wq_vs / 86400` [m/s] and removes
the fraction `min(v_s × Δt / v_h, 1)` of the column mass cq per step.
Here v_h is the section-equivalent rectangular water depth; no settling is
applied when it is at or below the dry threshold.

`f_wq_settle=0` removes mass to the untracked bed; `1` transfers it to the
surface buildup pool. `settle_g` records cumulative settling for either
destination. With destination 1, this is an internal transfer and must not
be added as a system loss when checking the combined mass in all stores.
Specifying `wq_kd` ([next section](#two-phase-partitioning-of-sorbing-substances-kd-eg-heavy-metals))
at the same time is an error.

**Outputs for this section**: `settle_g` of the [ledger](#ledger). With `f_wq_settle = 1` the
settled mass also appears in the [field](#fields) `B0001...` and in `mass_pool_g` of the ledger.

## Two-phase partitioning of sorbing substances (Kd; e.g. heavy metals)

Dissolved fraction, particulate settling and sources of Kd: [supplement](wq_models.md#32-kd-two-phase-partitioning-wq_kd).

Substances that sorb strongly onto suspended sediment, such as heavy
metals, are treated as an equilibrium two-phase (dissolved +
particulate) substance when `wq_kd` (equilibrium partition
coefficient, L/kg) is given. [Suspended sediment](geomorph.md)
(`f_suspend`) is required (the partitioning needs a sediment
concentration; without it the run stops with an error).

At each step and cell, use `Kd_SI = 10⁻³ × wq_kd` [m³/kg] and the
suspended-sediment mass concentration `Css = ρs × hs / v_h` [kg/m³] to obtain
the dissolved fraction `fd = 1/(1 + Kd_SI × Css)`. The product Kd_SI × Css is
dimensionless; convert the L/kg input before using it in this expression.
ρs is (1 + s) × 1000 kg/m³ from `fluv_sgrav` (s) of
[sediment and landform change](geomorph.md) (2650 by default).
Cells without suspended sediment and cells whose depth is at or below the
limit depth dd have fd=1 (entirely dissolved).

- **infiltration**, with `f_wq_infil=1`, entrains only the dissolved fraction fd into the
  ground (the particulate fraction does not enter the soil; it is
  filtered out at the surface and remains there); fd is computed from the depth after
  infiltration, however, so in cells whose depth falls to dd or less after infiltration (thin
  flows, cells that dry up by infiltration) the particulate fraction rides on the infiltration
  too (all of it when the cell dries up; the suspended sediment itself drops to the bed in the
  same cell),
- **settling** removes the particulate fraction (1 − fd) at the
  **same settling velocity as the suspended sediment** (`wq_vs` is no
  longer needed; specifying both is an error). The destination is
  `f_wq_settle`, and **1 (the surface buildup pool) is recommended** —
  combined with shear washoff (`wq_wash_kf`) it closes the cycle of
  resuspension during floods and bed accumulation during low flow.
- Advection carries both phases as one column amount with the water
  (dissolved and suspended particles move at the same velocity), and the
  ratio of the phases is set again every step from the suspended sediment
  in place. The transport of suspended sediment by waves and secondary
  flow, and the horizontal mixing of water quality (wq_diff), do not act
  on the other. The phases separate horizontally only at structures and
  withdrawals (which carry the dissolved part only) and in the two-way
  inflow of paddy-field storage (the particulate part drops onto the field
  surface).
- Capture by dams and lakes, absorption by retention ponds and pumps
  drawing from a pond apply no partitioning: the full amount, including the
  particulate part, moves. Suspended sediment is not captured and deposits
  in the ponded area, so for substances with a large Kd the removal by
  reservoirs is underestimated.

Kd varies by orders of magnitude with the substance, the sediment and
the water chemistry (pH etc.). Literature orders of magnitude are
roughly Pb: 10⁴–10⁶, Cu/Zn/Cd: 10³–10⁵, As: 10¹–10³ L/kg, but
**back-calculating from observed particulate/dissolved ratios in the
target basin is more reliable**. Sorption retardation in groundwater
is given separately by `wq_rg` ([retardation factor](#retardation-factor-wq_rg)).

Worked example: [test/kdpart](../../../test/kdpart/en/README.md) (a suspended-
sediment dam break plus a point source, with built-in checks of the
ledger closure and the monotonic response to increasing Kd).

**Outputs for this section**: the [field](#fields) `C0001...` is the sum of the dissolved and
particulate phases (there is no per-phase field). Particulate settling is followed with
`settle_g` of the [ledger](#ledger), and the infiltration of the dissolved phase with `to_gw_g`
and the [field](#fields) `Cg0001...` (`f_out_hg = 1`).

## Surface buildup + washoff (nonlinear L-Q)

Buildup and washoff equations and the correspondence with SWMM: [supplement](wq_models.md#5-surface-buildup-and-washoff).

A buildup-washoff mechanism where the load accumulated on the surface
is washed off by rainfall. It can represent a nonlinear
L-Q relation between discharge and load, and first flush. Buildup
proceeds every step regardless of weather and ponding (during rain it
acts together with washoff), and washoff acts only on cells with water
(cells where no water stays on the surface, such as the capture cells of
dams and lakes, are not washed and fill up to the limit). This pool (field B) is shared with
the settling destination (`f_wq_settle = 1`) and the precipitate (`wq_csat`;
[next section](#concentration-by-evaporation-precipitation-and-dissolution-wq_csat-wq_kdis)):
used together, they enter the same pool.

| Parameter | Default | Meaning |
|---|---|---|
| wq_bd_rate | — | Uniform buildup rate (kg/ha/day) (mutually exclusive with the distributed form f_wq_map=1) |
| wq_bd_max | — (unlimited) | Buildup limit (kg/ha). Omit for linear, unlimited buildup. Needs a buildup rate (wq_bd_rate or f_wq_map=1) |
| wq_bd0 / fn_wq_bd0 | — / "" | Initial pool (kg/ha) (uniform value / distribution; mutually exclusive) |
| wq_wash_kr | — | Raindrop washoff coefficient (1/m; corresponds to 1000 x the exponential washoff coefficient c1 [1/mm] customary in urban drainage models) |
| wq_wash_kf / wq_wash_tauc | — / — | Shear washoff coefficient (1/s) and critical shear stress (N/m^2) (required with kf) |
| wq_pool_frac | — (not split) | Fractions that split the pool into components washed off at different rates (up to 4; they add up to 1, e.g. `0.12, 0.88`). `wq_wash_kr` and `wq_wash_kf` then take one value for each component ([explained below](#splitting-the-pool-into-components-washed-off-at-different-rates-wq_pool_frac)) |

Washoff (`wq_wash_*`) needs a source for the pool (a buildup rate, an
initial pool or `f_wq_settle = 1`; stops at initialization otherwise).
The raindrop term is proportional to the intensity of rain reaching the
ground (the exponential washoff of the urban drainage model SWMM is
proportional to the runoff rate, so the two correspond on impervious
surfaces where runoff nearly equals rainfall).

As a guide, `wq_wash_kr` is 90 /m for road sediment of mixed grain sizes and 200 /m for fine sediment (values set from a
full-scale street experiment; [supplement](wq_models.md#5-surface-buildup-and-washoff) §5). The customary value of SWMM,
181 /m (4.6 /in), is rather large for mixed sediment.

Washoff acts only in cells deeper than the moving-front depth limit `dd` (1 mm by default). When computing a thin flow
around 1 mm deep, as on pavement, reduce `dd` and the lower limit of the depth in the friction term `dv` to about 0.1 mm
(with the defaults, washoff stops in the cells at the upstream end during weak rain;
[test/wqwash](../../../test/wqwash/en/README.md)).

### Splitting the pool into components washed off at different rates (wq_pool_frac)

The sediment leaving a road is concentrated at the start of the rain and then stays thin for a long time. One coefficient
does not match both this high concentration at the start and the total washed off. With the fractions in `wq_pool_frac` and
the same number of coefficients in `wq_wash_kr` (and `wq_wash_kf`), the pool is split into components washed off at
different rates.

```
&list_wq
  wq_bd0 = 50.0                  ! initial pool 50 kg/ha
  wq_pool_frac = 0.12, 0.88      ! 12 % is washed off quickly and 88 % slowly
  wq_wash_kr = 500, 60           ! raindrop washoff coefficient (1/m), one for each component
/
```

- There can be up to 4 components. The fractions must add up to 1, and the coefficients need one value for each component
  (0 for a component that the term does not wash off). `wq_wash_tauc` is common to all components. The run stops at
  initialization when the number or the sum does not match (with 5 or more values, it stops while reading the settings
  file, with `list_wq: cannot read namelist`).
- The initial pool, the buildup rate and the buildup limit are split by the fractions. The total buildup is the same as
  without the split.
- Only the pool on the surface is split. The concentration in the water is a single one that does not tell the components
  apart. Matter that settles back (`f_wq_settle = 1`) enters the components by the fractions. The split cannot be combined
  with the precipitate (`wq_csat`; stops at initialization).
- Set the fractions and the coefficients to match observations. The values above match sediment of mixed grain sizes to a
  full-scale street experiment ([example street_washoff](../../../examples/street_washoff/en/README.md)). To search for the
  fractions, run each component once as a single component, then multiply by the fractions and add; no further run is needed
  (the washoff formula is proportional to the mass, so the result is almost the same as that of one run).

**Outputs for this section**: the [field](#fields) `B0001...` (the load still lying on the
surface) and `in_bldup_g` (cumulative buildup), `wash_g` (cumulative washoff), `mass_pool_g`
(current pool mass) and `mass_pool1_g` and so on (current mass of each component) of the
[ledger](#ledger). A first flush is seen by overlaying the load `L` of a
[transect](#probes-and-transects) with the discharge time series.

A tank that stores the first runoff can be represented by a [pond](geoinfo.md#ponds) (`fn_rscap`) in a channel cell. The
pond takes in all the water that arrives until it is full, and then lets the rest pass. The stored matter is read from
`mass_rs_g` of the ledger. The [example first_flush](../../../examples/first_flush/en/README.md) shows how to choose the
volume and the place.

## Concentration by evaporation, precipitation and dissolution (wq_csat, wq_kdis)

Equations and the sources of the representative values: [supplement](wq_models.md#8-concentration-by-evaporation-precipitation-and-dissolution).

[Evapotranspiration](forcing.md) removes water only, so the substance of the water column
stays and its concentration rises (no setting needed). Without `wq_csat`, the concentration
has no upper limit, the substance of a cell that dries up stays there as the column amount of
the water column (it does not appear in the concentration field C; check the cq column of a
probe and the ledger), and all of it dissolves instantly when water returns.

With `wq_csat` (solubility, mg/L), the part that cannot stay dissolved is kept as a
**precipitate** in the [surface buildup pool](#surface-buildup--washoff-nonlinear-l-q) (field
B) and dissolved when water returns.

- **Precipitation**: in a wet cell, the excess of the concentration over the solubility moves
  to the pool. In a cell that has dried up (depth at or below the limit depth dd), all the
  substance of the water column moves to the pool.
- **Dissolution**: where a cell with precipitate has unsaturated water, it dissolves. Without
  `wq_kdis`, it dissolves instantly up to saturation (or until the precipitate is used up).
  With `wq_kdis` (mass-transfer coefficient k [m/day]), the concentration of water of depth h
  approaches saturation as dC/dt = (k/h)(Csat − C) (time constant h/k).
- **Infiltrating water**: water soaking into the ground (rain, ponded water) dissolves the
  precipitate by the room left up to saturation (at the rate of `wq_kdis` when it is given)
  and carries it to the subsurface mass pool (with f_wq_infil = 1 and a
  [groundwater](gwflow.md) model, which counts the infiltration; the path by which the
  precipitate of dry ground enters the soil with rain).
- **Groundwater**: the concentration that moves with groundwater (lateral flow, seepage, well
  pumping) is capped at the solubility. The part above the solubility, left when evaporation
  removed water only, stays in the soil and does not move.

The distribution of the substance left on an exposed lake bed or a dried-up field is seen in
the field `B0001...` (kg/ha).

![Concentration, precipitation and drying out by evaporation, and dissolution when water returns](../../figs/wq_evap_en.svg)

**Figure 4:** Concentration by evaporation (①), precipitation (②), drying out (③) and dissolution
when water returns (④), with a solubility `wq_csat`. In the example, water 1 m deep at half the
solubility dries out at an evaporation of 10 mm/day and 0.3 m of water returns on day 120; the
solid lines omit `wq_kdis` (dissolution up to saturation at once) and the dashed lines use
`wq_kdis = 0.01` m/day (time constant h/k = 30 days). The returning water can dissolve only up to
saturation, so 40 % of the precipitate stays undissolved in this example. The curves solve the
equations of §8 of the [supplement](wq_models.md#8-concentration-by-evaporation-precipitation-and-dissolution);
they are not model output.

**How to give easy and hard dissolution** - the difference between substances is given by the
solubility, and the difference in the state of the precipitate (hardened or covered) by
`wq_kdis`. Run one calculation per substance (a single substance). The concentration is the
mass per volume of water and the volume added by the dissolved substance is not counted, so
give the solubility as the amount that dissolves in 1 L of water.

| Target | wq_csat | wq_kdis | When water returns |
|---|---|---|---|
| Sodium chloride (halite) | 3.6e5 mg/L | omit | Dissolves at once where wetted; the salinity of the water jumps and then dilutes |
| Gypsum | 2–3e3 mg/L | omit | The water stays capped at the saturation concentration (roughly 2-2.6 g/L) and the precipitate remains for a long time |
| Hardened or covered precipitate | value of the substance | 1e-4–1e-2 m/day (calibrated) | Dissolves with a time constant of 100 days to 30 years in water 1 m deep |

**What it cannot do, and limits of accuracy**

- Reactions between substances, the order of precipitation (carbonates → gypsum → halite and
  so on), the change of solubility by other ions, and the change of solubility with
  temperature (mirabilite precipitating in winter, for example) are not represented. The
  solubility is a single constant.
- The concentration does not act on the flow (the sinking and stratification of dense water,
  and the reduction of evaporation by salinity, are not represented). Seawater and fresh
  water separated by density are the task of the [fresh-salt two-layer model](salt.md).
- Evapotranspiration acts after the water-quality step, so the output concentration can exceed
  the solubility by the evaporation of one step.
- The subsurface mass pool is one fully mixed soil layer, separate from the precipitate on the
  surface (B). Substance in soil under water returns to the surface only with water
  overflowing from the saturated soil layer (seepage); release by diffusion from the sediment
  is not represented. The dissolution rate (wq_kdis) is not applied to the subsurface pool.
- The scattering of the precipitate by wind (salt dust) and its burial by sediment are not
  represented.
- The surface buildup pool is shared with buildup (wq_bd_*), washoff (wq_wash_*) and the
  settling destination (f_wq_settle = 1); used together they enter the same pool. The
  substance of the pool, including what entered by buildup and settling, is treated as
  precipitate and dissolves into unsaturated water and infiltrating water (without `wq_kdis`,
  settling with f_wq_settle = 1 dissolves back in the same step in unsaturated water). It
  cannot be combined with two-phase partitioning `wq_kd` (stops at initialization). It does not
  act inside the fully mixed pools of dams and lakes, retention ponds, or the tanks of
  paddy-field storage.
- An initial concentration or a load above the solubility precipitates its excess within the
  step it enters.
- The substance of a thin water film at or below the limit depth moves to the precipitate, so
  in runs with `wq_kdis` the release of the substance is delayed in cells at the wet-dry edge.
- The boundary concentration of water-level cells and the concentration of water entering
  from the sea must not exceed the solubility (stops at initialization otherwise).

Examples: [test/wqsalt](../../../test/wqsalt/en/README.md) (evaporation → precipitation →
drying up, instantaneous dissolution and dissolution with a rate, dissolution by infiltrating
water and the cap on the subsurface concentration),
[examples/terminal_lake](../../../examples/terminal_lake/en/README.md) (the shrinking of a lake
whose inflow decreased, the rise of its salinity, the salt left on the exposed bed, and how it
dissolves when the level recovers),
[examples/irrigation_salt](../../../examples/irrigation_salt/en/README.md) (salt accumulating in
the soil of an irrigated field and the effect of a drain).

**Outputs for this section**: the [field](#fields) `B0001...` (precipitate) and `mass_pool_g`,
`precip_g` (cumulative precipitation) and `dissol_g` (cumulative dissolution, including the part
that infiltrating water dissolved and carried underground) of the [ledger](#ledger). `precip_g`
and `dissol_g` are added only in runs that give `wq_csat`.

## Transport through groundwater (infiltration → lateral flow → seepage)

Accompanying transport and retardation factor: [supplement](wq_models.md#4-infiltration-and-transport-through-groundwater).

With `f_wq_infil=1` (the default), the mass entrained into the
subsurface pool by infiltration **moves with the groundwater** when
[lateral groundwater flow](gwflow.md) (`f_gwlateral=1`) is enabled, and
**returns at saturation-excess seepage with the effective concentration
set by wq_rg** (equal to groundwater concentration when R=1).
No extra setting is needed — enabling
both water quality and lateral flow activates it. This closes the
"infiltration → groundwater flow → seepage into rivers" pathway, so
the dry-weather river quality dominated by baseflow can be handled in
one run. The infiltration carries its substance before the lateral
groundwater flow, so the subsurface concentration that the lateral flow
and the seepage carry includes both the water that soaked in during the
step and its substance.

- Only the dissolved treatment (`f_wq_infil=1`) is transported. Decay
  (wq_thalf / wq_k20) acts on the subsurface pool as well.

### Retardation factor wq_rg

`wq_rg` (R >= 1, default 1 = no
retardation) lumps the delay caused by equilibrium sorption in the
soil. The substance moves at 1/R of the groundwater velocity (and the
seepage water carries the dissolved 1/R side of the concentration).
For linear equilibrium sorption, R = 1 + ρb·Kd/θ (ρb: dry bulk
density [kg/L], θ: effective porosity [−], Kd: partition coefficient
[L/kg]; with ρb in kg/m³ use Kd in m³/kg), for example R ≈ 5×10³ for
ρb = 1.6 kg/L, θ = 0.3 and Kd = 10³ L/kg. Strongly
sorbing substances such as heavy metals have R of the order of
10²–10⁴, which effectively immobilizes the groundwater pathway — give
that judgement through R.

With R > 1, the subsurface pool concentration Cg/Hg includes the sorbed part, and the
concentration that moves with the water is Cg/(R·Hg).

### Paths that carry matter and paths that do not

![Groundwater paths that carry matter and paths that move only water](../../figs/wq_gwpaths_en.svg)

**Figure 5:** Groundwater paths that carry matter (①–④) and paths that move only water (⑤–⑩). The
carrying paths move the same fraction of matter as of the water that flows or is pumped, at the
concentration that moves with the water underground, Cg/(R·Hg). Paths that move only water change
the layer-1 concentration in appearance, and water returning to the surface through layer 2 or the
conduits is clean. The ledger closes on every path.

Only the lateral flow (②) and the saturation-excess seepage (③) of layer 1 (the soil layer) and
pumping from layer 1 (④; f_gwpump; it takes the same fraction of the dissolved part 1/R as of the
water out of the system and records it in the ledger column `out_intake_g`) carry mass. On the
following pathways water moves and the substance does not.

- ⑤ Percolation into the weathered-bedrock layer (f_gwlayer2), lateral flow in layer 2, and water
  returning from layer 2 to layer 1 (clean water enters)
- ⑥ Wells drawing from layer 2 (`gwp_layer = 2`; not counted in `out_intake_g`)
- ⑦ Infiltration water into the conduit layer (gwc_leak_layer=1) and leakage from the conduits into
  layer 1 (clean water enters)
- ⑧ The exchange between dams/lakes and groundwater
- ⑨ The exchange with the sea in the subsurface saltwater zone of the
  [fresh-salt two-layer model](salt.md) (`f_salt_gw = 1`)
- ⑩ Evapotranspiration (removes pure water only; this is the physically correct behavior and
  raises the concentration of the soil water; with a solubility `wq_csat`, the concentration that
  moves with the water is capped at the solubility)
- The seepage of the part by which landform change reduced the subsurface capacity, and the
  retained water taken in by deposition

Two consequences follow: (a) the layer-1 concentration Cg/Hg appears higher on pathways where
water leaves and lower on pathways where water enters, and (b) water that returns to the surface
through layer 2 or the conduits is clean water, so a configuration that reproduces baseflow with
f_gwlayer2 can underestimate the load carried through groundwater. The closure of the ledger is
not broken by any of these pathways.

### Checking the subsurface budget

The subsurface budget can be verified in `result/wq.csv` with
`to_gw_g` (infiltrated into the ground), `seep_g` (cumulative mass
returned by seepage) and `mass_gw_g` (current subsurface storage).
`to_gw_g − seep_g = mass_gw_g` holds with zero initial groundwater mass,
no subsurface decay and no other groundwater mass exchange. Otherwise,
include those terms. `decay_g` combines losses from all stores; it does
not provide the groundwater component separately. The budget of the whole system is in
[checking the budget](#checking-the-budget).

Worked example: [test/gwseep](../../../test/gwseep/en/README.md) (a closed sloping
domain with the path infiltration → lateral groundwater flow → seepage,
with built-in checks of the ledger closure and the immobilization at
wq_rg=1e12).

**Outputs for this section**: the [field](#fields) `Cg0001...` (g/m²; written with Hg by
`f_out_hg = 1`) and `to_gw_g`, `seep_g` and `mass_gw_g` of the [ledger](#ledger).

## Reservoirs and retention ponds

No extra setting is needed — this works automatically when
dams/lakes ([structures](structure.md)) or retention ponds (rscap;
[geographic information](geoinfo.md)) are present.

- **Dams and lakes (storage type)** are treated as **completely mixed
  reservoirs**. The mass entering with the captured water accumulates
  in the lake's pool, and the released water carries the storage
  concentration M/V (spills carry the same concentration). This
  represents the attenuation and delay of loads passing through
  reservoir chains such as tank cascades. Decay (wq_thalf / wq_k20)
  acts inside the pool as well, and evaporation from the ponded area
  removes water only, so M/V rises. A dam with initial storage starts
  with clean water (M = 0). No Kd partitioning applies; the full amount,
  including the particulate part, enters the pool. **In-reservoir settling is not
  implemented**, so for settling substances the release concentration
  is on the safe (high) side.
- The mass entering a **fixed-level lake** (no release cells) leaves
  the system together with the water (counted in the to_dam_g
  ledger).
- The mass of the water absorbed by **retention ponds (rscap)**
  accumulates in a per-cell pond pool. There is no path back to the
  surface by overflow or seepage (overflow after the pond fills is not
  absorbed); only decay and pumps drawing from the pond
  ([transfer by structures and withdrawals](#transfer-by-structures-and-withdrawals))
  take substance out of the pool. First-order
  decay also acts in this pool. Evaporation removes pure water, leaving
  mass behind and increasing concentration.

Worked example: [test/damwq](../../../test/damwq/en/README.md) (a slope with a
retention-pond patch and a constant-release dam, with built-in checks
of the ledger closure and the end-to-end preservation of a uniform
concentration).

**Outputs for this section**: the pools are lumped quantities, so there is no field; follow them
with `to_dam_g` (captured), `rel_dam_g` (released), `mass_dam_g` (current mass of the lake pool),
`to_rs_g` (absorbed by ponds) and `mass_rs_g` (current mass of the pond pool) of the
[ledger](#ledger). The concentration of the released water is read from C of a
[probe](#probes-and-transects) downstream of the release cells.

## Combination with paddy-field storage

No setting is needed; it works automatically when [paddy-field storage](paddy.md) (`fn_paddy`) is combined.

- **Subgrid tanks (representation A)**: each class of tank has a fully mixed pool of the substance. The substance of the
  rain on the paddy fields goes into the pools, outlet flow and levee overflow go to the surface at the tank
  concentration, and the decrease in depth leaves the system at the tank concentration. In the two-way mode
  (`f_pd_exchange = 1`), backflow through the outlets and water over the levees enter the pools at the surface
  concentration. First-order decay and single-phase settling (`wq_vs`, divided by the ponding depth) also act on the
  pools, and what settles goes to `settle_g` as a loss regardless of `f_wq_settle`.
- **Combined with two-phase partitioning (`wq_kd`)**: the particulate part of the water entering the tanks in the two-way
  mode drops onto the field surface with the suspended sediment (a loss in `settle_g`), and only the dissolved part enters
  the pools (settling inside the pools does not act). The decrease in depth of representation B carries only the
  dissolved part out of the system.
- **Resolved plots (representation B)**: the plot water stays surface water. Only the decrease in depth takes the
  substance out of the system at the concentration of the plot cells.
- The concentration of the ponding before the rain is given by `pd_wq_c0` in `&list_paddy`.

Details and limits are in
["Combination with water quality" of the paddy-field storage chapter](paddy.md#combination-with-water-quality-fn_wq).

**Outputs for this section**: `mass_paddy_g` (current mass of the pools of the tanks of A) and
`out_paddy_perc_g` (cumulative mass that left the system with the decrease in depth) of the
[ledger](#ledger), both added only in runs that give `fn_paddy`, and the mean concentration of each
class `c1`, `c2` in `paddy.csv`.

## Transfer by structures and withdrawals

No setting is needed. Pumps, culverts and diversions of
[structures](structure.md), sinks (negative rates) of internal sources in
[boundary conditions](boundary.md) and well pumping (f_gwpump) of
[groundwater](gwflow.md) carry the same fraction of the substance as of the
water they take, at the concentration of the intake source (moving only the water
would leave the substance on the intake side, making the intake cell more
concentrated and sending clean water to the destination; differences from earlier
versions in §11 of the
[supplement](wq_models.md#11-changes-that-altered-results-for-comparing-with-earlier-versions)).

- **Transfers with a destination** (pumps with an outlet, culverts in forward
  and reverse flow, diversions with a delivery side) add the carried mass to
  the surface water of the destination, split equally over the cells like the
  water. No ledger column changes (a move inside the surface; when pumping
  from a pond, a move from `mass_rs_g` to `mass_surface_g`).
- The mass taken out by **withdrawals out of the system** (pumps without an
  outlet, out-of-domain diversions, sinks of internal sources and well
  pumping) accumulates in `out_intake_g`. Positive internal sources are clean
  water (give loads with point sources `wq_pt_*`).
- **Concentration by intake source**: withdrawals from the surface take the
  concentration of the surface water of the intake cell, pumps drawing from a
  pond (rscap) that of the pond pool, pumps drawing from the conduit layer
  (`f_pump_src=1`) the fixed concentration `wq_gwc_conc` of the conduit water
  (the same approximation as surcharge and land-side outfalls, ledger column
  `in_gwc_g`; clean water when not given), and wells that of the layer-1
  groundwater (with a retardation factor R, the mobile dissolved part 1/R).
- **With Kd partitioning only the dissolved part fd** is carried. The
  particulate part stays on the intake side with the suspended sediment
  (structures carry no sediment; [structures](structure.md)). Pumps drawing
  from a pond carry the full amount in proportion, since the pool has no
  phases. Driftwood and debris are not carried either. The surface salt layer of the
  [fresh and salt water layers](salt.md) is not carried by default and is
  carried with the water when `f_salt_struct` is specified (it is not linked
  to the water-quality concentration).

**What it cannot do and the limits of accuracy**

- A transfer is instantaneous like the water; travel time, mixing and
  settling inside the pipe are not represented.
- Even a pump drawing turbid water sends no particulate substance to the
  destination, so for substances with a large particulate load (heavy metals
  with a large Kd and so on) the load downstream of a structure can be
  underestimated and the deposition on the intake side overestimated.
- The substance of the water a pond absorbed in the same step moves into the
  pond pool after the step, so it is not in what is pumped in that step. The
  concentration of the water pumped from a pond is lower by the relative
  amount "absorption in one step / storage of the pond", and what remains is
  higher by the same amount (1e-4 in the configuration of test/wqstruct; mass
  is conserved). The same holds for the substance of rain (`wq_rain_conc`) in
  the same step.
- There is no column per structure (`out_intake_g` is the total of the
  withdrawals out of the system). The load passing structures does not appear
  in the transect L either.

Worked example: [test/wqstruct](../../../test/wqstruct/en/README.md) (16 closed
compartments joined by structures and withdrawals; checks that water at
1 mg/L stays at 1 wherever it moves, the closure of the ledger and
`out_intake_g` = volume of water leaving the system × concentration).

**Outputs for this section**: `out_intake_g` (cumulative withdrawals out of the system) of the
[ledger](#ledger), and the [fields](#fields) `C0001...` and the subsurface `Cg0001...` on the
destination and intake sides.

## Sanitary risk of sewer surcharge (with the conduit continuum layer)

Evaluates the **spatial distribution of the sanitary risk (fecal
indicators such as coliforms)** when sewage erupting from manholes and
outfalls during pluvial flooding spreads through the town together with
the flood water. It serves to prioritize post-flood disinfection, public
information and evacuation guidance, and to compare countermeasures such
as storage pipes and outfall improvements.

The mechanism is a **"fixed supply-side concentration" approximation**:
the budget of bacteria inside the pipes is not solved; the water that
comes out of the sewer onto the surface (surcharge and landside outfall
discharge) is regarded as sewage of a constant concentration, and the
load of that volume times concentration is injected onto the surface.
Once on the surface it follows the ordinary water-quality computation
(advected with the flood water and dying off by first-order decay).
Dilution and transport inside the pipes are not solved, but since the
sewage concentration itself varies over 1-2 orders of magnitude, this
approximation is adequate for the practical questions "where, when, and
at what order of magnitude is the contamination".

![Fixed supply-side concentration approximation of sewer surcharge, and E. coli under decay alone](../../figs/wq_sewer_en.svg)

**Figure 6:** (a) The fixed supply-side concentration approximation. Conduit water is taken to have
a constant concentration `wq_gwc_conc`, and the water volume of surcharge, land-side outfalls and
pumps drawing from the conduits × that concentration goes onto the surface (ledger `in_gwc_g`). The
matter entering inlets is removed from the surface (`to_gwc_g`), and sewage that leaves to the sea
through sea-side outfalls is not counted. (b) How E. coli falls by first-order decay alone (no
dilution). Sewage at 10^6 CFU/100mL takes about 3.5 times T90 to fall to the B class of the
bathing-water criteria (300 CFU/100mL) by decay alone; actual concentrations fall faster by dilution
with stormwater and flood water. The curves in (b) plot the formula; they are not model output.

### Setup steps

**Step 1 - build the sewer network as a conduit continuum layer** (the
conduit continuum layer of [the groundwater chapter](gwflow.md); the
urban preset: inlet density given, no interlayer exchange). We recommend
running without water quality first and checking that the location and
magnitude of the surcharge are reasonable (the hydraulics dominate the
result).

**Step 2 - enable water quality and give the sewage concentration**:

```
&list_sysparam
  fn_wq = '-'               ! enable water quality (settings in the same file)
/
&list_wq
  wq_gwc_conc = 1.0e4       ! concentration of surcharge / outfall water (see the unit reading below)
  f_wq_gwc_in = 1           ! load of flood water swallowed by inlets is removed to the conduit side (default)
  wq_k20 = 2.303            ! first-order decay = ln(10)/T90 (example: T90 = 1 day)
  f_wq_infil = 0            ! keep on the surface instead of carrying it underground (pathogen indicators)
/
```

That is all: the concentration accompanies the surcharge and landside
outfall water (if the conduit continuum layer is not enabled, the run
stops at the first step). The discharge of pumps drawing from the
conduits (`f_pump_src = 1`) enters at the same concentration and is
counted in `in_gwc_g` of the ledger. Sewage that leaves to the sea
through sea-side outfalls (outfalls next to sea cells of the sea mask)
leaves the system without passing the surface, so no load is counted
for it. With `f_wq_gwc_in = 0`, water swallowed by inlets enters the
conduits but the substance stays on the surface, so the remaining water
becomes more concentrated.

### Reading the units (the coliform case)

The units of the water-quality module are nominally "g" and "mg/L", but
since it is a linear transport of a single substance **they can be
reinterpreted as any quantity**. For coliforms, the convenient
convention is "g = 10^6 CFU":

| Actual quantity | Reading | Value of wq_gwc_conc |
|---|---|---|
| Sewage 10^6 CFU/100mL | = 10^10 CFU/m3 = 10^4 units/m3 | 1.0e4 |
| Sewage 10^5 CFU/100mL | | 1.0e3 |
| Sewage 10^7 CFU/100mL | | 1.0e5 |

To convert the output concentration field C (nominal mg/L = units/m3)
back to CFU/100mL, use **C x 100** (1 unit/m3 = 10^6 CFU/m3 =
100 CFU/100mL). For example C = 50 means 5x10^3 CFU/100mL. The
bathing-water quality criteria of the Ministry of the Environment of
Japan (source in §6.2 of the
[supplement](wq_models.md#62-sewer-surcharge-wq_gwc_conc)) use
E. coli counts: a maximum of 20 CFU/100mL or less is quality AA, 100 or
less A, 300 or less B (all "suitable"); a maximum above 300 with a
geometric mean of 100 or less is C ("acceptable"), and a geometric mean
above 100 is "unsuitable". Compared with this, the value reads as
"water to avoid contact with".

### Representative values (a starting point)

| Quantity | Guide | Notes |
|---|---|---|
| Coliforms in dry-weather sewage | 10^5-10^7 CFU/100mL | Raw sewage. Sanitary sewers of separate systems are at the upper end |
| Wet weather (combined sewer overflow) | 10^4-10^6 CFU/100mL | About an order lower by stormwater dilution. Use this for combined-system assessments |
| T90 (90 % die-off time) | Sunny summer daytime: hours to 1 day / cloudy, rainy or winter: 1 to several days | Varies strongly with radiation, water temperature and turbidity. For flood assessments a longer, conservative value (1-2 days) is recommended |
| Conversion to the decay coefficient | k (1/day) = ln(10) / T90 (day) | T90 = 1 day → wq_k20 = 2.303 |

The ranges of the coliform concentration in sewage are customary guide
values that do not rest on one specific source.
Both the concentration and T90 are uncertain by 1-2 orders of magnitude,
so the practical approach is **not to commit to one value but to bracket
with a low and a high case** (the result is nearly linear in the
concentration).

### Reading the output

- **Concentration fields C0001...** (nominal mg/L): the spatial
  distribution of contamination. Convert to CFU/100mL as above and map
  to risk classes. No period-maximum concentration field is written,
  so "the area that was ever covered by contaminated water" is obtained
  in post-processing from the C series with a finer `dt_file`.
- **result/wq.csv**: the mass ledger. `in_gwc_g` = input from the sewer
  (surcharge, land-side outfalls and pumps drawing from the conduits),
  `to_gwc_g` = removed to the conduit side by
  inlets, `decay_g` = mass lost by die-off. Include initial mass, other
  inputs/exchanges and current storage when checking closure
  ([checking the budget](#checking-the-budget)). The CSV has
  no separate residual column (the exchange with the sea, open edges and
  water-level cells is in the five columns `out_sea_g` to `in_stage_g`).
- The concentration column C of the probe CSVs monitors the time series
  at specific points (shelters, wells, ...).

### What this approximation cannot do

- **Transport and dilution inside the pipes**: "sewage swallowed at an
  upstream inlet comes out at a downstream outfall" is not represented
  (the swallowed load is only removed in the ledger). Wet-weather
  dilution inside the pipes is not solved either, so for combined
  systems give the concentration of the overflow water directly in
  wq_gwc_conc.
- **Environmental dependence of the decay coefficient**: the time
  variation of T90 with radiation and water temperature is approximated
  by a constant coefficient (bracketing with low and high cases is
  recommended).
- The concentration is fully mixed (no vertical profile) and a single
  substance (to include viruses etc., run each substance separately).

Example: [test/sewer_wq](../../../test/sewer_wq/en/README.md) (a town with trunk and
branch sewers under 100 mm/h x 30 min of rain - the chain of surcharge →
flooding → spreading → decay. It is judged by agreement with the
reference results (Log.txt, wq.csv), and the closure of the ledger is a
by-hand check in the README. How the
network was built: [examples/sewer_hybrid](../../../examples/sewer_hybrid/)).

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section.

### Fields

Rasters in `result/`, written every `dt_file`.

| File | How | Contents |
|---|---|---|
| C0001... | automatic | volume-averaged concentration (mg/L = g/m³); meaningful in wet cells only, 0 in dry cells |
| B0001... | automatic (when there is a surface buildup pool: a buildup rate, an initial pool, f_wq_settle = 1 or wq_csat is specified) | surface buildup pool (kg/ha; geometric area basis). Includes the precipitate when wq_csat is specified; the total of the components when wq_pool_frac splits it |
| Cg0001... | rides on f_out_hg (with infiltration entrainment f_wq_infil=1) | subsurface mass pool (g/m²; geometric area basis = mass in the cell is Cg × A); groundwater concentration = Cg / Hg (mg/L; Hg is a column-equivalent water depth, so do not divide by θ; in cells with building porosity gv < 1 an approximation of order gv applies; with a retardation factor R > 1 it includes the sorbed part, and the concentration moving with the water is Cg/(R·Hg)) |

- Concentration `C = cq / v_h` [mg/L = g/m³] is a wet-cell quantity. cq is
  the column substance mass [g/m²]; the total surface mass is
  `Σ(cq × gv × wfrac × A)` [g] (A geometric cell area, gv effective area
  fraction, wfrac channel-width factor, 1 without the width feature).
  Summing concentrations does not give mass. Dry cells write C = 0; check
  residual mass in the ledger.
- There is no run-maximum concentration field; if needed, refine
  `dt_file` and take the maximum of the C series in post-processing.

### Ledger

`result/wq.csv` has the time `time_s` [s] and the mass columns [g] of the table below, written every
`dt_recrd`. `mass_*_g` are current stores at the record time; the others are cumulative. The
columns are in the order of the table (the last 4 rows are columns added only in runs that specify
them; the columns of runs without them do not change). The screen and Log.txt have no
water-quality column (the storage column S of the water budget is unchanged).

| Columns | Meaning |
|---|---|
| in_point_g, in_area_g, in_map_g, in_rain_g, in_gwc_g | cumulative surface inputs from points, areas, maps, rain and the sewer (surcharge, land-side outfalls and pumps drawing from the conduits) |
| in_bldup_g | cumulative input to the buildup pool, excluding the initial mass |
| wash_g, to_gw_g, seep_g | internal transfers by washoff, infiltration and seepage |
| to_gwc_g | inlet removal to the conduit side; no substance pool is tracked inside pipes |
| to_dam_g, rel_dam_g, to_rs_g | dam/lake capture, release and pond absorption; to_dam_g also includes losses to fixed-level lakes |
| decay_g | total cumulative decay in surface water, groundwater, buildup, dams, ponds and the pools of the paddy tanks |
| settle_g | cumulative settling; the surface part is a loss for f_wq_settle=0 and an internal transfer to the buildup pool for 1. Settling inside the paddy tanks and the particulate part dropped onto the field surface (Kd) are losses |
| mass_surface_g, mass_gw_g, mass_pool_g, mass_dam_g, mass_rs_g | current mass in surface water, groundwater, buildup, storage-type dams/lakes and retention ponds |
| out_sea_g, out_edge_g, in_edge_g, out_stage_g, in_stage_g | cumulative exchange with the outside: outflow to sea cells, outflow through open edges, inflow through open edges, outflow to water-level cells, inflow from water-level cells |
| out_intake_g | cumulative mass taken out of the system by withdrawals: pumps without an outlet, out-of-domain diversions, sinks of internal sources and well pumping |
| mass_paddy_g, out_paddy_perc_g | only in runs with paddy-field storage (`fn_paddy`): current mass of the pools of the paddy tanks (representation A), cumulative mass that left the system with the decrease in depth |
| precip_g, dissol_g | only in runs that specify the solubility (`wq_csat`): cumulative precipitation into the surface buildup pool, cumulative dissolution of the precipitate (the part dissolved into the water column and the part that infiltrating water dissolved and carried underground; the latter is also counted in `to_gw_g`) |
| in_sea_g | only in runs that specify the concentration of water entering from the sea (`wq_sea_conc`): cumulative inflow from sea cells onto land |
| mass_pool1_g, mass_pool2_g, ... | only in runs that split the surface pool into components (`wq_pool_frac`): current mass of each component (they add up to `mass_pool_g`) |

- The exchange with the outside of the system is recorded cumulatively in
  the five columns `out_sea_g` to `in_stage_g`: outflow to the sea cells of the sea mask
  (fn_sw) `out_sea_g`, outflow through open edges (free outflow, long-wave
  radiation, side Neumann and inflow-segment faces) `out_edge_g`, inflow
  through the same faces `in_edge_g` (mass entering at the boundary inflow
  concentration of an inflow segment and at the mirror-cell concentration of
  a side-Neumann edge; the horizontal mixing with the outside of a side-Neumann
  edge also goes to these two columns), outflow to water-level cells `out_stage_g` and inflow
  from water-level cells `in_stage_g`. The transport computation counts the
  mass crossing each face with the same flux that updates the concentration,
  so the ledger closes ([checking the budget](#checking-the-budget)). Water-level cells
  are outside water: every step their column mass is reset to the boundary
  concentration times the water depth, and the mass exchanged by the reset
  is counted (the current content of the water-level cells is included in
  `mass_surface_g`, which is 0 when the boundary concentration is 0). Groundwater exchanges
  water with the sea only in the subsurface saltwater zone of the
  [fresh-salt two-layer model](salt.md) (`f_salt_gw = 1`), and carries no substance there
  either, so there is no path by which subsurface mass leaves directly to the sea.
- The mass taken out of the system by withdrawals (pumps without an outlet,
  out-of-domain diversions, sinks of internal sources and well pumping)
  accumulates in `out_intake_g`
  ([transfer by structures and withdrawals](#transfer-by-structures-and-withdrawals)).
- The conditional columns follow `out_intake_g` in this order: `mass_paddy_g` and
  `out_paddy_perc_g` of [paddy-field storage](paddy.md) (`fn_paddy`;
  [combination with paddy-field storage](#combination-with-paddy-field-storage)), `precip_g` and
  `dissol_g` of the solubility `wq_csat`, `in_sea_g` of the concentration of water entering
  from the sea `wq_sea_conc`, and `mass_pool1_g` and so on of the surface pool split into components
  `wq_pool_frac`.
- Sea cells hold no mass (a sea area with an initial concentration
  is zeroed and no load is put into sea cells; sea cells are excluded
  from decay and from the ledger). Water
  that flows from the sea onto land is clean water (concentration 0) by default.
  Give the concentration of seawater with `wq_sea_conc` (the sea cells of the field C
  then show that concentration).

### Probes and transects

- The probe CSV gains the concentration `C` (mg/L) and the surface load
  `cq` (g/m²).
- The transect CSV gains the load `L` (g/s) and the cumulative load
  `Lcum` (kg) ([the measurement chapter](record.md)). Like structure
  transfers, transport through the conduit layer does not cross a transect.
  L is the water flux of the transect cells × the concentration of that
  cell (not the upwind concentration that the transport uses at faces), and
  Lcum is an approximation that adds up L at each recording interval, so it
  does not match the ledger. By default the transport carries substances
  with discharges rearranged so that they do not mix with the neighbouring
  columns ([§3.5 of the page on numerical diffusion](diagonal_diffusion.md#scalar-flux)),
  while L is computed from the water discharges before the rearrangement. In a
  run with cells of 8 m where the substance flows along a bank, the sum of L
  through a section was 0.97–1.03 times the released mass (0.99–1.01 times with
  `f_scalar_flux = 0`, without the rearrangement; trial runs).

### Restart

- The surface cq, subsurface cg, surface-pool bp and pond-pool crs masses
  and the dam/lake pool masses are saved in the private file `wq.dat`;
  save/restore is automatic (fn_wq must have been enabled at save time; the
  run stops if the number of dams differs from the saved one). The pools of
  the paddy tanks are saved in the private file of paddy-field storage,
  `paddy.dat`. A run whose surface pool is split into components
  (`wq_pool_frac`) can be restarted only with the same number of components
  as when it was saved (the run stops otherwise).
- A restart rebuilds `wq.csv`, and the cumulative columns count again from 0
  at the restart time (`mass_*_g` continue). Writing to the same result
  folder does not keep the rows from before the restart, so copy the file
  under another name if you need them.
- The segment-inflow concentration and the boundary concentration of
  water-level cells take the value at the saved time from the first step after
  a restart. Criterion 6 of [test/wqbound](../../../test/wqbound/en/README.md) confirms
  that the state of a restarted run is bit-identical to the straight run.

### Checking the budget

There is no separate residual column; check the closure by adding and subtracting the following.

- **Mass of the whole system**: the sum of the five `mass_*_g` columns (in runs with paddy-field
  storage, add `mass_paddy_g`; do not add `mass_pool1_g` and so on, which are the breakdown of
  `mass_pool_g`). Its value at the start of the run (at the restart time after a restart) is the
  initial mass.
- **Cumulative inputs**: `in_point_g` to `in_gwc_g`, `in_bldup_g`, `in_edge_g`, `in_stage_g` (in
  runs that specify the concentration of water entering from the sea, add `in_sea_g`).
- **Cumulative removals from the system**: `decay_g`, `settle_g` with `f_wq_settle=0`,
  `to_gwc_g`, `out_sea_g`, `out_edge_g`, `out_stage_g`, `out_intake_g` and capture by fixed-level
  lakes (in runs with paddy-field storage, add `out_paddy_perc_g`).
- **Closure**: initial mass + cumulative inputs − cumulative removals = current mass of the whole
  system.

Points to note:

- In runs with paddy-field storage and `f_wq_settle = 1`, the paddy part of `settle_g` (settling
  inside the tanks and the particulate part dropped onto the field surface) is a removal from the
  system (there is no column for the breakdown).
- Precipitation (`precip_g`) and dissolution (`dissol_g`) are internal transfers (their difference
  is the increase of the precipitate). Internal transfers (`wash_g`, `to_gw_g`, `seep_g`,
  `rel_dam_g`, `to_rs_g`, `settle_g` to the pool, and `to_dam_g` of storage-type lakes) are not
  counted twice.
- `to_dam_g` is the sum of the captures by storage-type and fixed-level
  lakes, so with a fixed-level lake read its part as a removal from the
  system.

## Tests and examples

- [test/wqbound](../../../test/wqbound/en/README.md): check that the ledger counts all the substance exchanged with the outside through sea cells, open edges and water-level cells (closure), that backflow from a water-level cell brings in water at the boundary concentration, and that the distributed source does not enter sea cells.
- [test/tracer](../../../test/tracer/en/README.md): measurement of the numerical diffusion of the scalar transport (first-order upwind and MUSCL): the spreading of a clean-water front and the lateral variance of a steady plume, compared with the values of the modified equation.
- [test/wqsalt](../../../test/wqsalt/en/README.md): checks of horizontal mixing (the variance grows as 2·D·t), precipitation by evaporation and dissolution of the precipitate (instantaneous and with a rate), dissolution by infiltrating water and the cap on the subsurface concentration, the concentration of water entering from the sea, and the map of the initial concentration.
- [test/wqdisp](../../../test/wqdisp/en/README.md): checks of the river dispersion: the spreading in uniform flows oblique to the grid and in rivers one cell wide against the theory, and the concentration 10 km downstream against the analytical solution of one-dimensional advection and dispersion.
- [test/wqwash](../../../test/wqwash/en/README.md): compares the buildup of the surface pool and its washoff by rain and flow with the exact solutions, and checks that one run with the pool split into components equals the sum of one run per component.
- [test/kdpart](../../../test/kdpart/en/README.md): Kd two-phase partitioning in a suspended-sediment dam break with a point source.
- [test/gwseep](../../../test/gwseep/en/README.md): budget check of transport through infiltration and lateral groundwater flow.
- [test/damwq](../../../test/damwq/en/README.md): check that completely mixed dam release and pond entrainment close the ledger and keep a uniform concentration uniform.
- [test/paddy](../../../test/paddy/en/README.md): checks of the pools of the paddy tanks (exact solution of first-order decay of the concentration, rain substance, concentration of the water entering by backflow in the two-way mode, settling and two-phase partitioning, save → restart) and of the substance taken out by the decrease in depth of resolved plots (closure of the ledger).
- [test/wqstruct](../../../test/wqstruct/en/README.md): checks that pumps, culverts, diversions, sinks of internal sources and well pumping carry the substance with the water (concentration, closure of the ledger, `out_intake_g`).
- [test/sewer_wq](../../../test/sewer_wq/en/README.md): regression of sewer surcharge in a town with a conduit network (agreement with the reference results; how the network was built: [examples/sewer_hybrid](../../../examples/sewer_hybrid/)).
- [examples/street_washoff](../../../examples/street_washoff/en/README.md): washoff of street sediment compared with the measurements of a full-scale street experiment (discharge into the gully pots, mass and places of the sediment left, concentration at the inlets).
- [examples/canal_tracer](../../../examples/canal_tracer/en/README.md): arrival, peak concentration and passage of a tracer released in a canal, compared with the measurements of an experiment in 1960; also the spreading of a release from the bank.
- [examples/missouri_dye](../../../examples/missouri_dye/en/README.md): how a dye released steadily into a large, gently curving river spreads across the river, compared with the measurements of a test in 1967 down to 10 km.
- [examples/spill_intake](../../../examples/spill_intake/en/README.md): when and how concentrated a substance spilled by a factory reaches water intakes 2 km downstream in a synthetic river with bends and pools, and how long the intake must stop, for different discharges, banks, a dam release and dead water along the banks.
- [examples/first_flush](../../../examples/first_flush/en/README.md): how much less pollution reaches the river from a synthetic town when the first flush is stored, for different volumes and places of the tanks and different distributions of the load.
- [examples/terminal_lake](../../../examples/terminal_lake/en/README.md): the shrinking of a lake whose inflow decreased and the rise of its salinity, the salt left on the exposed lake bed, and how it dissolves when the level recovers (comparison of mixing, solubility and dissolution rate).
- [examples/irrigation_salt](../../../examples/irrigation_salt/en/README.md): salt accumulating in the soil of an irrigated field and the effect of a drain (decades computed with time compression).
- [examples/coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md) (supplementary cases): a conservative tracer with a concentration of 1 on the surcharged water (`wq_gwc_conc = 1`), used to read the share of the flood water that came through the sewers (the surface concentration C) and the volume of surcharged water (`in_gwc_g`).
- Worked example of the format: [examples/List_samples/en/list_wq.txt](../../../examples/List_samples/en/list_wq.txt)
- Combined with groundwater, infiltration entrainment and the
  subsurface pool can be tracked
  ([the groundwater chapter](gwflow.md)).

## What it cannot do, and the limits of accuracy

Details for each function are in the "what it cannot do" lists of the sections
([horizontal mixing](#horizontal-mixing-wq_diff),
[river dispersion](#river-dispersion-wq_disp_l-wq_disp_t),
[concentration by evaporation](#concentration-by-evaporation-precipitation-and-dissolution-wq_csat-wq_kdis),
[transfer by structures](#transfer-by-structures-and-withdrawals)) and of
[sewer surcharge](#sanitary-risk-of-sewer-surcharge-with-the-conduit-continuum-layer). Those that concern the whole chapter
are the following.

- **One run handles one substance**: reactions between substances (BOD and dissolved oxygen, nitrification and so on) and
  changes of chemical species are not represented. For several substances, run one computation per substance. What can be
  split into components is only the surface pool of one substance
  ([components washed off at different rates](#splitting-the-pool-into-components-washed-off-at-different-rates-wq_pool_frac)).
- **Uniform over the depth, and the concentration does not act on the flow**: the water is taken as fully mixed over the
  depth, and stratification, the sinking of dense water and density currents are not represented (sea water and fresh
  water separated by density are handled by the [fresh-salt two-layer model](salt.md)).
- **There is numerical diffusion**: numerical diffusion remains with the default transport (MUSCL per link), and the
  arrival time of a concentration front and the peak concentration depend on the cell size (totals and integrals are not
  affected; [explanation](wq_models.md#1-state-variables-and-transport) §1). A small mixing coefficient wq_diff and a weak
  river dispersion are buried in the numerical diffusion.
- **The decay coefficient is constant**: the first-order decay coefficient is a constant value at 20 °C, and changes with
  water temperature or sunlight (including a temperature correction) are not represented
  ([explanation](wq_models.md#2-first-order-decay) §2).
- **The washoff formulas have no condition for stopping**: as long as rain, or flow above the critical shear stress,
  continues, the surface pool keeps falling toward 0. The fact that fine sand hardly moves in weak rain, an upper limit of
  the fraction that a single rain can wash off, and the sudden drop of the turbidity after the rain stops are not represented
  ([explanation](wq_models.md#5-surface-buildup-and-washoff) §5).
- **The pools are fully mixed**: dams and lakes, retention ponds, the tanks of paddy-field storage and the subsurface pool
  (one soil layer) are each a single fully mixed pool, and there is no settling inside dams and lakes
  ([reservoirs and retention ponds](#reservoirs-and-retention-ponds)). Transfers by structures are instantaneous, without
  travel time or mixing in the pipes. Transport and dilution inside sewer pipes are not computed either.
- **Water entering from boundaries is clean by default**: water that enters from the sea, through a long-wave radiation
  edge or from an internal source has concentration 0 (a concentration can be given with `wq_sea_conc` for the sea,
  `wq_in_conc` for segment inflow and `wq_stage_conc` for prescribed water level cells).
- **What has been verified**: the tests check the closure of the ledger (damwq, wqbound, wqstruct, gwseep, sewer_wq,
  paddy), the exact solution of first-order decay (paddy), the exact solutions of the buildup and washoff of the surface
  pool (wqwash), Kd two-phase partitioning (kdpart), the growth of the variance by mixing as 2·D·t and precipitation and
  dissolution (wqsalt), the spreading by the river dispersion and the one-dimensional analytical solution (wqdisp), and the
  theoretical value of numerical diffusion (tracer).
  Three comparisons with measurements have been made: the washoff of street sediment
  ([example street_washoff](../../../examples/street_washoff/en/README.md)), a tracer released in a straight canal
  ([example canal_tracer](../../../examples/canal_tracer/en/README.md)) and the spreading across a large, gently curving river of
  a dye released steadily ([example missouri_dye](../../../examples/missouri_dye/en/README.md)). The water quality of catchments
  and lakes, and of rivers with sharp bends or many pools, has not been compared with measurements. For the first flush of a whole town (the
  [example first_flush](../../../examples/first_flush/en/README.md)), the only thing checked is that the runoff fraction,
  the mean concentration and the load to the river fall within measured ranges. For a spill into a river with bends (the
  [example spill_intake](../../../examples/spill_intake/en/README.md)), the mixing across the river was set to the guide value
  in the literature, and the only things checked are that the substance spreads nearly as the theory with this mixing says
  (0.7 to 1.2 times the concentration at the far bank) and that the median strength of the exchange with the dead water falls
  within the range of experiments.

## References

The sources of the models, formulas and default values used in this chapter are collected in the references of [Water-quality models](wq_models.md#references).
