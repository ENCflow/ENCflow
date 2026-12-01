# Fresh and salt water layers (&list_salt)

> English mirror of docs/users_guide/salt.md. The Japanese file is the master copy.

[Back to the user's guide index](../users_guide.md)

Introduces a **salt-water layer** into the surface water and the shallow
groundwater (soil layer), approximately handling fresh/salt interactions
such as salt wedges, seawater intrusion, and freshwater lenses. Enable
it with `fn_salt`.

The model is a **quasi-static sharp-interface approximation** of the
same type as the sharp-interface (two-zone) methods established in
groundwater modeling (the idea of the SWI2 package of
MODFLOW[^bakker13]): the depth and subsurface storage
(h and Hg) remain the fresh+salt **totals**, and the "salt layer
thickness" (always the lowest part of the column) is tracked as part of
those totals. The density difference $`\varepsilon`$ appears only in the
driving head $`\Phi_s`$ of the salt layer; the momentum equation of the
shallow-water flow is unchanged ($`\eta`$: water level, $`\zeta`$:
interface elevation).

```math
\varepsilon = \frac{\rho_s - \rho_f}{\rho_f},
\qquad
\Phi_s = \eta + \varepsilon\,\zeta
```
Even with a horizontal water
surface, a tilted interface produces a hydrostatic pressure difference
at depth that moves the salt water (removing a partition in a pool ends
with a stably stratified state, which the model reproduces).

![Section of the fresh/salt two layers and the connection to the sea](../../figs/salt_layers_en.png)

Coastal section. The salt layer hss sits at the bottom of the surface water h and the salt zone hgs at the bottom of the subsurface storage hg of the soil layer; the interface elevation ζ sets the driving head of the salt water, Φs = η + ε·ζ. Sea cells are an all-salt boundary at tide level: underground the salt water is exchanged in both directions while fresh water only discharges, and at the surface the run-up seawater is tracked as salt water.

How to read the results (fields, ledgers, measurement columns, restart) is summarized in [Output and monitoring](#output-and-monitoring) on this page.

## What it can do

- **Seawater intrusion**: with sea cells (with tide) as a prescribed
  salt-water head, intrusion into and retreat from the aquifer. The
  equilibrium interface follows the Ghyben–Herzberg relation[^bear79]
  $`z_s = h_f/\varepsilon`$ (the interface depth below sea level is
  $`1/\varepsilon`$ times the freshwater head above it, about 40 for
  seawater).
- **Freshwater lenses** (with recharge) and the quasi-steady position
  of **salt wedges**. The steady freshwater lens of an island is checked
  against the exact Dupuit–Ghyben–Herzberg solution ([Tests and
  examples](#tests-and-examples)).
- **Storm-surge / tsunami run-up and where the seawater goes**: the
  run-up seawater flows over land as salt water (riding on the
  shallow-water advection).
- **Salt water entering the aquifer from rivers and the land surface, and
  seeping back out**: when both the surface and subsurface salt layers are
  enabled (the default of f_salt_exch), infiltration through the river bed or
  ground takes the bottom salt water first and seepage from the aquifer
  releases the upper fresh water first, so the exchange is split into fresh
  and salt water. This represents a salt wedge that has travelled up a tidal
  river entering the aquifer through the bed, and run-up seawater infiltrating
  farmland (salt damage) ([Exchange of salt water between the surface and the
  aquifer](#exchange-of-salt-water-between-the-surface-and-the-aquifer-f_salt_exch)).
- **Pumping-induced seawater intrusion**: well pumping (f_gwpump in
  [Groundwater](gwflow.md)) takes fresh water first and draws whatever
  the fresh thickness cannot supply from the saltwater zone (salt
  contamination of the well). The rise of the salt-water surface caused
  by pumping (an approximation of upconing) emerges automatically from
  the lateral flow and the dynamics of the saltwater zone.
- Mixing and entrainment (brackish water generation), the inertia of
  internal waves, and continuous concentration fields are **not
  handled** (the interface stays sharp).

## Just try it (minimal input)

Every parameter has a default, so **an empty &list_salt in fn_salt** is
enough to run (seawater 1025 and freshwater 1000 kg/m³ = 2.5 % density
difference). What it needs alongside: the sea mask fn_sw and the tide
fn_tide that make the sea the prescribed salt-water head
([the tide chapter](tide.md)), and f_gwlateral=1 when the subsurface
salt zone (f_salt_gw=1) is used ([the groundwater chapter](gwflow.md);
the lateral K and specific yield are shared).

```
&list_salt
/
```

## Overall configuration (&list_salt)

| Parameter | Default | Meaning |
|---|---|---|
| f_salt_surf | 1 | 1: surface salt layer (advection + bottom gravity current) |
| f_salt_gw | 1 | 1: subsurface (soil layer) salt zone. **Requires f_gwlateral=1** |
| f_salt_exch | 1 if both are enabled | 1: split the surface–subsurface exchange (infiltration, saturation-excess seepage) into fresh and salt water (seepage takes fresh water first). 2: the same, but seepage is mixed in the salt fraction before seepage (lower-bound sensitivity case). 1 and 2 require f_salt_surf=1 and f_salt_gw=1. 0 disables the split (water infiltrating and seeping out treated as fresh; for comparison with salinization via the river turned off) |
| f_salt_struct | 0 | Transfer of the surface salt layer by structures (pumps, culverts, diversions) and sinks of internal sources. 0: not carried (the salt water stays on the intake side). 1: bottom salt layer first. 2: by the mixing ratio (sensitivity case). 1 and 2 require f_salt_surf=1 ("Transfer of salt water by structures" below) |
| salt_rhof / salt_rhos | 1000 / 1025 | Fresh / salt densities (kg/m3); they set eps |
| salt_alpha | 1.0 | Barotropic advection share of the salt layer, alpha (the bottom layer carries less of the flow; 1 = concentration-proportional) |
| salt_ni | 0.025 | Interfacial Manning roughness of the bottom gravity current |
| salt_hss0 / fn_salt_hss0 | 0 / - | Initial surface salt-layer thickness (specified as part of the existing h; uniform value or a map). Not used when starting from a saved state ([restart](restart.md)) |
| salt_hgs0 / fn_salt_hgs0 | 0 / - | Initial subsurface salt storage (**added salt water** - also added to Hg; uniform value or a map). Not used when starting from a saved state (until 2026-11-30 it was added once more to the restored Hg; developer.md §149.1) |
| salt_eps | 1e-3 | Regularization amount for the dry test (m) |
| salt_eps_h | 1e-2 | Linearization width of the gravity-current sqrt law (head difference, m) |
| salt_diagratio | 1/3 | Diagonal partitioning (normally no need to change; the default is 1/3, the same as the default of `gw_diagratio`; 2/(2+sqrt(2)) before 2026-11-05). It shares the passage widths with the soil lateral flow (`f_gwlateral = 1`), so give the same value as `gw_diagratio` (a different value stops the run) |
| salt_nsubmax | 200 | Upper bound of the adaptive subcycling of the surface gravity current |

## Recommended values by pattern

The defaults are middle-of-the-road values that make the two layers
"run". When the target is known, start from the following (calibration
quantities).

| Type | f_salt_surf / f_salt_gw | salt_rhos (kg/m³) | Initial salt water | Used together with | Notes |
|---|---|---|---|---|---|
| Coastal aquifer salt wedge (Ghyben-Herzberg) | 0 / 1 | 1025 | fn_salt_hgs0 with the existing salt-water surface along the coast, or start fresh and wait for intrusion | f_gwlateral=1, K_sh 3600-36000 mm/h (sandy aquifer 1e-3 to 1e-2 m/s), sy0 0.2-0.3, sd0 = aquifer thickness 5-20 m | With recharge (rainfall + Green-Ampt) a freshwater lens appears |
| Freshwater lens of an island (effect of sea-level rise) | 0 / 1 | 1025 | Start from an aquifer that is salt over its full depth up to sea level (fn_salt_hgs0 = effective porosity × (sea level − base)) and run to the steady state | Rainfall + Green-Ampt (to give the recharge directly), f_gwlateral=1, the sea mask around the island + fn_tide | Reaching the steady state takes about ten times the volume of fresh water in the lens divided by the annual recharge (run until vol_gw_m3 in the ledger `salt.csv` settles). For a sea-level rise, restart from the saved state with a higher tide level (if the coastline moves, start again from the beginning for each sea level; see "Constraints and notes"). Example [examples/freshlens_island](../../../examples/freshlens_island/en/README.md) |
| Estuary / tidal-river salt wedge | 1 / 0 | 1025 (brackish inner bay 1005-1015) | 0 | fn_tide + segment inflow (river discharge) | Calibrate the wedge position with salt_ni 0.02-0.03 and salt_alpha 0.5-1 |
| Estuary barrage and salinization of the surrounding ground | 1 / 1 (f_salt_exch at its default 1) | 1025 | fn_salt_hgs0 for the aquifer under the sea | fn_tide + segment inflow + Green-Ampt + f_gwlateral=1. The barrage is a step in the terrain (crest above high water) | Example [examples/estuary_barrage](../../../examples/estuary_barrage/en/README.md). The land aquifer starts empty, so put a preliminary stage that fills it with fresh water from a flood and rainfall |
| Where storm-surge / tsunami seawater goes | 1 / 0 | 1025 | 0 | Tide (surge) or boundary incidence (tsunami) + seawalls | Mixing is not solved = extent of the salt-water run-up and where it drains. The amounts that entered and left are in the ledger `salt.csv` |
| Salinization of reclaimed lowland (intrusion and drainage) | 1 / 1 | 1025 | fn_salt_hgs0 with the existing salt-water surface | Drainage pumps ([structures](structure.md)) + f_salt_struct = 1 | Run-up or ponded seawater enters the aquifer by infiltration, and groundwater containing salt water returns to the surface by seepage (f_salt_exch; section below). For runs in which a pumping station drains seawater, specify f_salt_struct = 1. Concentration by evaporation is not represented (follow the salinity with [Water quality](wq.md)). Example [examples/coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md) |
| Stratified brackish lake / reservoir (halocline position) | 1 / 0 | 1010-1020 | salt_hss0 = lower-layer thickness | - | Sharp interface: no mixed layer or entrainment |

## Connection to the sea

Sea cells (the sea mask of [Tide and sea surface](tide.md)) automatically
become an "all salt, water level = tide level" boundary:

- **Subsurface**: salt water is exchanged in both directions between
  the aquifer and the sea according to the head difference; fresh water
  only discharges to the sea (there is no fresh water in the sea).
  Tidal variations are reflected directly in the boundary head. The
  thickness through which the exchange passes is the mean of the layer
  thicknesses of the land cell and the sea cell (for fresh water flowing
  out to the sea, the mean of the landward fresh-water thickness and 0 on
  the sea side = half the landward thickness; from 2026-11-30. Before that
  it was the landward fresh-water thickness itself, and freshwater lenses
  came out a few percent too thin; developer.md §149.2). In a land cell
  whose soil is full and ponded (such as a coast with seepage), the head is
  evaluated on the same state as the lateral flow of the subsurface salt
  zone (the copy taken just before the lateral flow of layer 1; from
  2026-11-30. Before that it was the state after the lateral flow, so the
  head of the same cell disagreed between the two flows, salt water that
  came in from the sea kept circulating inland and out again, and the
  inland interface came out 0.1–0.2 m above the Ghyben–Herzberg position;
  developer.md §149.6).
  When the ponded water has a surface salt layer, its weight is also counted
  in the landward head (see [Constraints and notes](#constraints-and-notes)
  below. The water column on the sea side is all salt water, so counting the
  landward ponded water as fresh made the sea-side head higher at the same
  water level, and salt water kept flowing in under the computed sea; from
  2026-12-01, developer.md §151).
- **Surface**: seawater that runs up over land at high tide or in a
  storm surge is tracked as salt water (and salt water that returns to
  the sea disappears). The salt layer of the sea cells is aligned from the
  initial state with the water column hsea0 after the tide is applied, and
  is always entirely salt water.

## Exchange of salt water between the surface and the aquifer (f_salt_exch)

For the water exchanged between the surface (river channels, ponded water)
and the aquifer of the soil layer — vertical infiltration (Green-Ampt and
bucket in [Groundwater](gwflow.md), including the replacement by the river-bed
exchange capacity f_gwbed) and saturation-excess seepage — the groundwater
calculation moves the total amount and this module splits it into fresh and
salt water following the sharp-interface picture (own simplification;
developer.md sec. 47.5).

- **Infiltration takes the bottom salt water first**: the surface salt layer
  is always at the bottom and it is the salt water that touches the river bed
  or the ground, so infiltrating water is taken from the salt layer first
  (fresh water follows only when more infiltrates than the salt layer holds).
  Salt water that enters the ground is placed at the bottom of the aquifer
  (immediate overturn).
- **Seepage releases the upper fresh water first**: water overflowing from the
  aquifer comes from the upper fresh water, and only what the fresh water cannot
  supply leaves as salt water into the bottom of the surface layer. If the
  aquifer is entirely salt, the seeping water is salt water.

This represents the path by which a salt wedge in a tidal river enters the
aquifer through the bed and spreads into the banks, and the salt-damage path
by which run-up seawater infiltrates farmland. It is enabled by default
(f_salt_exch=1) when both the surface and subsurface salt layers are used.
Setting 0 treats water infiltrating and seeping out as fresh (the infiltrated
share of salt water disappears at the surface through the consistency clamp,
and seeping salt water disappears too), which allows a comparison with the
river pathway of salinization "switched off".

Notes for reading the results:

- **Salinization right below the river bed is on the high side
  (f_salt_exch=1)**: combined with the immediate overturn, the exchange becomes
  one-directional — salt water enters from the bed at high tide and the upper
  fresh water of the aquifer leaves at low tide (in reality part of the
  infiltrated salt water returns before it sinks). The aquifer under a bed
  covered by the wedge can become entirely salt within days to tens of days.
- **Lower-bound sensitivity case (f_salt_exch=2)**: seeping water is released
  mixed in the aquifer's salt fraction Hgs/Hg before seepage (the limit in which
  infiltrated salt water mixes and returns before it sinks; infiltration is split
  as in 1). Computing both 1 and 2 shows the magnitude of salinization via the
  river as a range ([examples/estuary_barrage](../../../examples/estuary_barrage/en/README.md)).
- The exchange split conserves the salt-water volume (relative 1e-13 in the
  closed-domain checks, schematic experiments C1–C4 of
  [test/salt](../../../test/salt/en/README.md)).
- Evapotranspiration, percolation into layer 2 (f_gwlayer2) and exchange with
  the conduit layer are outside the scope and remain implicitly fresh.

## Transfer of salt water by structures (f_salt_struct)

The pumps, culverts and diversions of [structures](structure.md) and the sinks of internal sources
in [boundary conditions](boundary.md) do not carry the surface salt layer by default
(`f_salt_struct = 0`). All the water they take is treated as fresh, the salt water stays on the
intake side, and the part by which the depth falls below the salt layer disappears
(`lost_surf_m3` of the ledger). For runs that drain seawater through pumping stations or sluices,
specify one of the following (our own simplification; developer.md §146).

- **`f_salt_struct = 1` (bottom layer first)**: the intake is taken to be at the bed of the
  channel, and of the depth taken, the part up to the thickness of the salt layer is carried as
  salt water (fresh water follows only when more than the salt layer is taken). It is the
  counterpart of subsurface wells taking the upper fresh water of the aquifer first.
- **`f_salt_struct = 2` (by mixing ratio)**: of the water taken, only the fraction of the salt
  layer in the intake cell, Hss/H, is carried as salt water (water that is layered being mixed as
  it is taken; a sensitivity case for the range against 1).

The salt water carried is added to the salt layer of the outlet cells with the same distribution
as the water. The part of structures without an outlet (drainage out of the domain) and of sinks
leaves the system and goes to `out_struct_m3` of the ledger. Pumps drawing from retention ponds
(rscap) and from the conduit continuum layer carry no salt water (the salt layer is part of the
surface water). Salt water that enters the capture band of a dam or lake is not carried and goes
to `lost_surf_m3`.

**Outputs for this section**: `out_struct_m3` and `lost_surf_m3` of the ledger `salt.csv` ([Output and monitoring](#output-and-monitoring)). The verification is [test/saltledger](../../../test/saltledger/en/README.md).

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section.

**Fields** (rasters in `result/`, every `dt_file`)

| File | How | Contents |
|---|---|---|
| Hss0001... | rides on f_out_h (f_salt_surf=1) | surface salt-layer thickness (m); part of the depth H (bottom layer) |
| Hgs0001... | rides on f_out_hg (f_salt_gw=1) | subsurface salt storage (m, column equivalent); part of Hg |

**Ledgers and log** (budget checks)

- Salt water is water, so the S columns of Log.txt (S_surf / S_grnd /
  S_total) show the fresh + salt total.
- The ledger of salt-water volume is `result/salt.csv` (every `dt_recrd`; in m³; sea cells
  excluded). It holds 2 columns of current amounts and 14 columns of cumulative inflows and
  outflows.

| Columns | Meaning |
|---|---|
| vol_surf_m3 / vol_gw_m3 | volume of the surface salt layer / of the subsurface salt water (current amounts) |
| in_sea_m3 / out_sea_m3 | amount that entered the surface from the sea / left the surface to the sea (shallow-water advection) |
| in_edge_m3 / out_edge_m3 | amount that entered / left through open edges |
| out_stage_m3 | amount that left to water-level cells |
| infil_m3 / seep_m3 | amount moved from the surface to the ground by the split of infiltration / from the ground to the surface by the split of seepage (f_salt_exch) |
| in_sea_gw_m3 / out_sea_gw_m3 | at the subsurface sea boundary, amount that entered from the sea / left to the sea |
| out_pump_m3 | salt water pumped by wells (the part mixed in when fresh water was insufficient, including the part filled by inflowing salt water after the pumping) |
| out_struct_m3 | amount carried out of the system by structures and sinks (f_salt_struct = 1, 2) |
| lost_surf_m3 | amount removed by the surface consistency clamp (the part by which the depth fell below the salt layer through evapotranspiration, withdrawals, or absorption by ponds and dams) |
| lost_gw_m3 | amount removed by the subsurface consistency clamp (the part by which the subsurface storage fell below the salt water through evapotranspiration, percolation into layer 2, or exchange with the conduit layer) |
| gvadj_m3 | the difference in volume on the ground side arising from the conversion of the surface-ground transfer (0 within round-off, because the transfer is converted to match the volumes, also in cells with a building porosity; until 2026-11-29 it was not 0 in cells whose porosity is below 1; developer.md §148.7) |

  The balance closes as: surface volume = initial + in_sea − out_sea + in_edge − out_edge
  − out_stage − infil + seep − out_struct − lost_surf, and subsurface volume = initial + infil
  − seep + gvadj + in_sea_gw − out_sea_gw − out_pump − lost_gw (within the precision of the
  CSV; [test/saltledger](../../../test/saltledger/en/README.md)). The cumulative columns start
  from 0 on a restart. The replacement in the bands of [nesting](nest.md) is not counted.
- `lost_surf_m3` and `lost_gw_m3` are amounts that a model holding only the volume of salt water
  could not represent. Evaporation removes water only, so in reality the salt stays and
  concentrates, but here it appears as the volume by which the salt layer shrank. To follow the
  salinity and precipitation, use [Water quality](wq.md).

**Measurements** (probe and transect columns)

- No salt-specific column. For a point time series pick the same cell of
  `Hss0001...` at each output time.

**Restart**

- Handled automatically through the private file `saltwater.dat` (fn_salt
  must have been enabled at save time).

**How to read and check**

- Fresh-layer thickness = H − Hss; subsurface fresh water = Hg − Hgs. The
  subsurface interface elevation is ground − soil thickness + Hgs / sy0.
- Check the quasi-steady intrusion against the Ghyben–Herzberg relation
  $`z_s = h_f/\varepsilon`$ (about 40 times the fresh head) as a function of
  distance from the coast (procedure of [test/salt](../../../test/salt/en/README.md)).
- Where the run-up sea water ended up is read from the last frame of
  `Hss0001...` (salt water left after drainage) and from the columns of `salt.csv` (the amount
  that returned to the sea, infiltrated into the ground, or was carried out by structures).

## Constraints and notes

- f_salt_gw=1 requires the lateral flow of the soil layer
  (f_gwlateral=1 in [Groundwater](gwflow.md)); K_sh and the specific
  yield are shared.
- The saltwater zone follows the lateral flow of layer 1, the sea-side
  boundary, pumping, and — with f_salt_exch=1 — infiltration and
  saturation-excess seepage (section above). Evapotranspiration, percolation
  into layer 2 (f_gwlayer2) and infiltration water into the conduit layer
  (gwc_leak_layer=1) are implicitly treated as fresh (and so are infiltration
  and seepage with f_salt_exch=0). When the fresh water is exhausted and
  Hg < Hgs, the consistency clamp (Hgs ≤ Hg) reduces the salt water, so the
  salt-water volume is not a conserved quantity. The amounts removed can be checked in
  `lost_surf_m3` and `lost_gw_m3` of the ledger `salt.csv`.
- Structures and sinks do not carry the surface salt layer by default (`f_salt_struct`; section
  above).
- The gravity current of the surface salt layer does not put more salt water into a cell than
  its free capacity (depth − salt layer), counted as the total entering from several directions
  at once. When water that is entirely salt flows (storm-surge and tsunami inundation), the salt
  layer does not exceed the depth.
- The cap of the [river-bed exchange capacity](gwflow.md) (f_gwbed) also
  applies to the salt-zone flux at the boundary between river and non-river
  cells, in the same form (capacity × passage width × saturated salt
  thickness).
- In cells with a building porosity (fn_gv) and with a subgrid channel width (fn_width), the gravity
  current of the surface salt layer is counted in the same way as the water: the edge discharge is
  multiplied by the edge passage ratio (the harmonic mean of the porosities of the two cells) and by the
  width cap of edges between channel cells ([channel models](channel_models.md) §2; the same as the
  shallow-water flow), and the change of the salt-layer thickness is counted as a column in the voids
  between the buildings and on the channel's plan area, so the volume of surface salt water is conserved
  when the salt layer flows between cells of different porosity or channel width (lockgv and lockwf of
  [test/saltledger](../../../test/saltledger/en/README.md)). The exchange by infiltration and exfiltration
  is also converted to match the volumes (exingv of the same test). Until 2026-11-30 the gravity current
  counted neither the porosity nor the channel width, and the volume was not conserved (developer.md
  §148.8, §148.9).
- In cells with a cross-section shape σ ([channel models](channel_models.md) §3), the exchanges such as
  exfiltration distribute the salt layer as a rectangular-equivalent thickness, while the gravity current's
  water level and the consistency clamp treat the salt layer as a height (our own simplification, left as
  it is; the size of the mismatch has not been checked; [handoff 00aq](../../handoff/00aq.md)).
- The gravity current of the surface salt layer (salt water spreading along
  the bottom) lets only the salt water above the **sill** of each cell boundary
  cross. The sill is the higher of the two ground elevations, or the crest of a
  [channel](channel.md) levee (fn_bank / bank0) or seawall (fn_seawall) virtual
  wall if there is one (even with salt and fresh water on the two sides of a
  wall, salt water does not cross while the interface is below the crest). The
  shallow-water advection (salt carried by overtopping and tidal flow) also
  respects the walls. The time-dependent
  lowering of the crest by a breach (&list_channel_breach) is not followed by
  the gravity current (salt carried by the water through the breach still passes
  by advection; only the part creeping along the bottom is stopped). Give the
  crest of an estuary barrage or sluice across the river as terrain (a step in
  ground elevation), not as a virtual wall
  ([examples/estuary_barrage](../../../examples/estuary_barrage/en/README.md)).
- When both the surface and the subsurface salt layers are used, the
  groundwater head of a cell whose soil is full and ponded (water table +
  ponded depth) also gets the weight of the salt layer at the bottom of the
  ponded water, converted to a fresh-water head: ε × salt-layer thickness
  (ε = (ρs − ρf)/ρf; the salt-layer thickness is capped at the water depth).
  This is the pressure at the bottom of the ponded water, ρf·g·(depth − salt
  layer) + ρs·g·salt layer. The lateral flow of the soil layer (the total),
  the subsurface salt zone and the sea boundary use the same value, and where
  the aquifer is entirely salt it takes the same form as the driving head of
  the gravity current of the surface salt layer (under a river bed carrying a
  salt wedge, a 3 m salt layer of seawater raises it by 0.075 m). It is not
  added to vertical infiltration ([Green-Ampt](gwflow.md) does not include the
  ponded depth itself in the infiltration capacity). It is not added in runs
  without the subsurface salt zone (f_salt_gw=0). The higher viscosity of
  seawater than fresh water (about 7.5 % at 20 °C and a salinity of 35 g/kg) is not represented in any
  flow. From 2026-12-01 (developer.md §151).
- The flux of the subsurface salt zone is evaluated on the state just before
  the lateral flow of layer 1, and when flowing in the same direction as the
  total, the composition of the water leaving a cell is aligned with the salt
  fraction of the upwind cell (the fluxes of the total and of the salt do not
  disagree, so the salt-water volume is kept at intrusion fronts and seepage
  faces too; developer.md sec. 47.7).
  When the groundwater update interval dt_gwflow is longer than dt, the
  subsurface salt processing runs at the same interval with the same
  effective time step.
- The thickness of a freshwater lens has a discretization error roughly
  proportional to the cell size. With the radius of a circular island
  resolved by 11 cells, the gradient of the discharge potential of the
  fresh water (Strack[^strack76]) is 2.8 % smaller than the exact solution
  (the lens is slightly too thin), and 5.8 % with twice the Δx (a
  first-order error of the rule in the item above that aligns the
  composition of the water leaving a cell with the salt fraction of the
  upwind cell; it does not arise where the fresh water reaches the base of
  the aquifer). The water table at the centre also differs from the exact
  solution by a few percent depending on where the staircase coastline
  effectively lies (between the outer edge of the land cells and the
  centre of the sea cells) ([test/freshlens](../../../test/freshlens/en/README.md)).
- In the land cells next to the sea, even in the steady state, salt water
  comes in from the sea and goes out again within the same step (about
  1.5 % of the outflow of fresh water to the sea on a circular island).
  The net is zero, but `in_sea_gw_m3` and `out_sea_gw_m3` in the ledger
  `salt.csv` keep growing in the steady state, and the salt-water volume
  takes longer to settle (developer.md sec. 149.2 and 149.6).
- In a land cell at a corner where the edge of the computational domain
  (outside the domain mask) meets the sea, the conductance of the exchange
  with the sea is 5/6 (the exchange with the sea does not move the share
  of a diagonal blocked outside the domain to the axial sides). This does
  not happen on an island surrounded by the sea on all sides.
- If the sea mask is changed when restarting from a saved state (turning
  land submerged by a sea-level rise into sea), the newly created sea cells
  keep a water depth of 0 and do not get the water column hsea0 of the
  tide. Run a calculation with a moving coastline from the beginning for
  each sea level ([handoff 00au](../../handoff/00au.md)).

## Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default).

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| f_salt_surf / f_salt_gw | 1 / 1 | enable the surface and subsurface salt layers | **method** both by default; combinations by use are in "Recommended values by pattern" |
| f_salt_exch | 1 if both are enabled | fresh/salt split of the surface–subsurface exchange | **method** in the sharp-interface picture the bottom salt water touches the river bed and the upper aquifer is fresh (own simplification; developer.md sec. 47.5). With both layers enabled the physically consistent side is the default; 2 is the lower-bound sensitivity case (sec. 47.9), 0 is for comparison |
| f_salt_struct | 0 | transfer of the surface salt layer by structures and sinks | **method** not carried by default (pumped water is treated as fresh; how the salt water is carried depends on the height of the intake, so it is carried only when specified). Taking the intake of pumping stations and sluices to be at the bed (1) is consistent with the sharp interface that puts the salt water in the bottom layer (own simplification; developer.md §146, in Japanese). 2 is the sensitivity case for water mixed as it is taken |
| salt_rhof / salt_rhos | 1000 / 1025 kg/m³ | fresh and sea water densities (density difference $`\varepsilon`$ = 2.5 %) | **customary value** standard seawater (salinity 35); Ghyben–Herzberg 1/ε ≈ 40[^bear79] |
| salt_alpha | 1.0 | barotropic advection share of the salt layer | **empirical** 1 = proportional to the layer thickness; calibrate within 0.5–1 for the bottom layer carrying less of the flow |
| salt_ni | 0.025 | interfacial Manning roughness of the gravity current | **empirical** placeholder of the order of a bed roughness; calibrate on observed salt-wedge positions |
| salt_hss0 / salt_hgs0 | 0 / 0 | initial salt-layer thickness and subsurface salt storage | **given** supply the existing salt-water surface (geoelectric surveys, well salinity) when known |
| salt_eps / salt_eps_h | 1e-3 / 1e-2 m | regularisation of the dry test / linearisation width of the square-root law | **numerical** like dd of the shallow water solver and gwc_eps_h of the conduit layer |
| salt_diagratio | 1/3 | diagonal share | **method** the same as the default of `gw_diagratio` (from 2026-11-05; 2/(2+√2) before). It shares the passage widths with the soil lateral flow, so the same value as `gw_diagratio` (a different value stops the run; developer.md §98, in Japanese) |
| salt_nsubmax | 200 | sub-cycle cap of the gravity current | **numerical** |

**Where to look when revising the defaults**

- Salt-water density follows from salinity and temperature through the
  equation of state of seawater (1026 at salinity 35 and 15 °C; 1005–1015
  for brackish water at the head of a bay). The sharp-interface basis and
  the Ghyben–Herzberg relation are in Bear[^bear79]; a practical
  implementation of the same kind is MODFLOW SWI2[^bakker13].
- Initialise the subsurface salt surface from well salinity profiles or
  geoelectric sections interpolated in GIS into fn_salt_hgs0; without
  them, start fresh and let the intrusion reach a quasi-steady state
  (spin-up).

## Tests and examples

- [test/salt](../../../test/salt/en/README.md): the pool-partition experiment (approach to a stable stratification) and seawater intrusion with analytic checks,
  the fresh/salt split of the surface–subsurface exchange (model experiment C1: analytical end state of infiltration; C2, C3: seepage from an entirely salt
  aquifer and synchronisation with dt_gwflow; C4: seepage from a partly salt aquifer with f_salt_exch=1 and 2), and the gravity current and virtual walls
  (D1: levee, D2: seawall).
- [examples/estuary_barrage](../../../examples/estuary_barrage/en/README.md): how the presence of an estuary barrage affects the salt wedge travelling up a river and
  the intrusion of salt water into the surrounding aquifer (eight cases: with/without barrage × no / with / mixing-ratio exchange split / clogged river bed).
- [test/saltledger](../../../test/saltledger/en/README.md): closure of the salt-water ledger `salt.csv` and the value of each path (inflow from and outflow to the sea,
  shrinkage by evaporation, transfer by structures f_salt_struct = 0, 1, 2, the split of infiltration and seepage, the subsurface sea boundary, well pumping).
- [examples/coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md): drainage of the seawater that flooded a lowland in a tsunami or storm surge,
  and what happens afterwards to the salt water that entered the aquifer (comparison of the drainage speed and of how well pumping is continued).
- [test/freshlens](../../../test/freshlens/en/README.md): the steady freshwater lens of circular and elliptical islands compared with the exact
  Dupuit–Ghyben–Herzberg solution (the discharge potential of Strack[^strack76]): the gradient, the position of the coast, the Ghyben–Herzberg relation,
  the area where the fresh water reaches the base, first-order convergence on a coarser grid, and a restart round trip.
- [examples/freshlens_lab](../../../examples/freshlens_lab/en/README.md): comparison with a laboratory experiment on a freshwater lens (Ishida et al. 2016).
  The rate at which the fresh-water zone descends at the centre agrees, but the model reaches the times when fresh water arrives 0.7 to 1.9 hours
  early, so it does not reproduce the experiment (it does not represent the vertical flow in the tank or the capillary fringe above the water table).
- [examples/freshlens_island](../../../examples/freshlens_island/en/README.md): the freshwater lens of an island modelled on Tarama Island compared with
  the observed fresh-salt boundary, and a mock experiment of sea-level rise (+0.5 and +1.0 m) on a cliff-coast island, an island with a shallow aquifer
  base and a low island (where the coastline does not move the lens just rises, and on the low island the fresh water falls more than the area).
- Worked example of the format: [examples/List_samples/en/list_salt.txt](../../../examples/List_samples/en/list_salt.txt).

## References

[^bear79]: Bear, J. (1979): *Hydraulics of Groundwater*. McGraw-Hill, New York. (sharp-interface approximation and the Ghyben–Herzberg relation)
[^bakker13]: Bakker, M., Schaars, F., Hughes, J. D., Langevin, C. D. and Dausman, A. M. (2013): Documentation of the Seawater Intrusion (SWI2) Package for MODFLOW. *U.S. Geological Survey Techniques and Methods*, 6-A46. (a practical implementation of the two-zone sharp-interface method)
[^strack76]: Strack, O. D. L. (1976): A single-potential solution for regional interface problems in coastal aquifers. *Water Resources Research*, 12(6), 1165–1174. (a steady solution that describes the fresh and salt zones with one discharge potential)
