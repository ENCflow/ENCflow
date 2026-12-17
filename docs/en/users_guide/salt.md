# Fresh and salt water layers (&list_salt)

> English mirror of docs/users_guide/salt.md. The Japanese file is the master copy.

[Back to the user's guide index](../users_guide.md) | [Fresh and salt water models (explanation)](salt_models.md)

Puts a **salt-water layer** into the surface water and the shallow groundwater (soil layer) to compute, approximately,
seawater intrusion, freshwater lenses, salt wedges in estuaries and where run-up seawater goes. Enable it with
`fn_salt`.

**Contents**

- [What it can and cannot do](#what-it-can-and-cannot-do)
- [Just try it (minimal input)](#just-try-it-minimal-input)
- [Settings by use](#settings-by-use)
- [Overall configuration (&list_salt)](#overall-configuration-list_salt)
- [Connection to the sea](#connection-to-the-sea)
- [Exchange of salt water between the surface and the subsurface (f_salt_exch)](#exchange-of-salt-water-between-the-surface-and-the-subsurface-f_salt_exch)
- [Transfer of salt water by structures (f_salt_struct)](#transfer-of-salt-water-by-structures-f_salt_struct)
- [Cutoff walls and steps in the aquifer base (f_salt_sill)](#cutoff-walls-and-steps-in-the-aquifer-base-f_salt_sill)
- [Output and monitoring](#output-and-monitoring)
- [Notes on use](#notes-on-use)
- [Parameters and the basis of their defaults](#parameters-and-the-basis-of-their-defaults)
- [Tests and examples](#tests-and-examples)

The water depth and the subsurface storage (H, Hg) stay as the totals of fresh and salt water, and the thickness of
the salt water at their bottom (Hss, Hgs) is tracked. Fresh water and salt water are taken not to mix but to meet at a
sharp interface (the sharp-interface approximation; the same idea as the SWI2 package of MODFLOW[^bakker13]). The
basic equations, the devices for representing them in plane 2D, and their limits are in the
[explanation](salt_models.md).

![Section of the fresh and salt water layers and the connection to the sea](../../figs/salt_layers_en.svg)

A coastal section. The salt layer hss sits at the bottom of the surface water h, and the salt zone hgs at the bottom of
the subsurface storage hg of the soil layer. Sea cells are a boundary that is entirely salt with water level = tide
level: underground, salt water moves both ways and fresh water only flows out to the sea; at the surface, seawater
that runs up onto land is tracked as salt water.

## What it can and cannot do

**What it can do**

- **Seawater intrusion and freshwater lenses**: intrusion of salt water into coastal aquifers and its retreat, and the
  freshwater lens of an island formed by recharge. The equilibrium interface follows the Ghyben–Herzberg
  relation[^bear79] (the depth of the interface below sea level is about 40 times the fresh-water head above sea
  level).
- **Salt wedges in estuaries**: salt water at the bottom travelling up a tidal river, and its blocking by a barrage.
- **Where run-up and flooding seawater goes**: seawater that a storm surge or tsunami brings onto land is tracked as
  salt water, and the paths by which pumping stations drain it and it soaks into the ground are counted.
- **Salinization of the ground from river beds and the land surface**: salt water entering the aquifer from a river
  bed carrying a salt wedge or from flooded farmland, and its seepage back out.
- **Salt water drawn in by pumping**: wells (f_gwpump of [Groundwater](gwflow.md)) pump fresh water first and take
  what is lacking from the salt water.

**What it cannot do** (reasons and effects in [Accuracy and limits of the explanation](salt_models.md#10-accuracy-and-limits))

- Mixing of the layers (generation of brackish water), transition zones and fingering. The interface always stays
  sharp.
- Vertical flow (Dupuit approximation). The rise of the salt-water surface under a well appears only as a change of
  thickness.
- Salinity concentrations and their increase by evaporation. Concentrations are followed in the
  [water quality](wq.md) chapter.

## Just try it (minimal input)

Every parameter has a default, so **an empty &list_salt in fn_salt** is enough to run (seawater 1025 and fresh water
1000 kg/m³ = a density difference of 2.5 %). What it needs alongside: the sea mask fn_sw and the tide fn_tide that make
the sea a salt-water boundary ([the tide chapter](tide.md)), and, when the subsurface salt zone (f_salt_gw=1) is used,
the lateral flow of the soil layer f_gwlateral=1 ([the groundwater chapter](gwflow.md); the lateral hydraulic
conductivity and the specific yield are shared).

```
&list_salt
/
```

## Settings by use

![Uses and combinations of settings](../../figs/salt_uses_en.svg)

The defaults are a middle ground that lets the two layers of seawater and fresh water move. When the target is known,
start from the following (these quantities change with calibration).

| Type | f_salt_surf / f_salt_gw | salt_rhos (kg/m³) | Initial salt water | Used together with | Notes |
|---|---|---|---|---|---|
| Salt wedge in a coastal aquifer (Ghyben–Herzberg) | 0 / 1 | 1025 | fn_salt_hgs0 with the existing salt-water surface along the coast, or start without salt and wait for the intrusion | f_gwlateral=1, K_sh 3600–36000 mm/h (sandy aquifer 1e-3 to 1e-2 m/s), sy0 0.2–0.3, sd0 = aquifer thickness 5–20 m | With recharge (rainfall + Green-Ampt) a freshwater lens appears |
| Freshwater lens of an island (effect of sea-level rise) | 0 / 1 | 1025 | Start from an aquifer that is salt over its full depth up to sea level (fn_salt_hgs0 = effective porosity × (sea level − base)) and run to the steady state | Rainfall + Green-Ampt (to give the recharge directly), f_gwlateral=1, the sea mask around the island + fn_tide | Reaching the steady state takes about ten times the volume of fresh water in the lens divided by the annual recharge (run until vol_gw_m3 of the ledger `salt.csv` settles). For a sea-level rise, restart from the saved state with a higher tide level (if the coastline moves, start again from the beginning for each sea level; see "Notes on use" below). Example [examples/freshlens_island](../../../examples/freshlens_island/en/README.md) |
| Salt wedge in an estuary or tidal river | 1 / 0 | 1025 (brackish water at the head of a bay 1005–1015) | 0 | fn_tide + segment inflow (river discharge) | Calibrate the position of the wedge with salt_ni 0.02–0.03 and salt_alpha 0.5–1 |
| Estuary barrage and salinization of the surrounding ground | 1 / 1 (f_salt_exch at its default 1) | 1025 | fn_salt_hgs0 for the aquifer under the sea | fn_tide + segment inflow + Green-Ampt + f_gwlateral=1. The barrage is a step in the terrain (crest above high water) | Example [examples/estuary_barrage](../../../examples/estuary_barrage/en/README.md). The land aquifer starts empty, so put a preliminary stage that fills it with fresh water from a flood and rainfall |
| Where storm-surge or tsunami seawater goes | 1 / 0 | 1025 | 0 | Tide (storm surge) or boundary incidence (tsunami) + seawalls | Mixing is not solved = the extent of the salt-water run-up and where it drains. The amounts that entered and left are in the ledger `salt.csv` |
| Salt damage in reclaimed land and lowlands (intrusion and drainage) | 1 / 1 | 1025 | fn_salt_hgs0 with the existing salt-water surface | Drainage pumps ([structures](structure.md)) + f_salt_struct = 1 | Run-up or ponded seawater enters the aquifer by infiltration, and groundwater containing salt water returns to the surface by seepage (f_salt_exch; section below). For runs in which a pumping station drains seawater, specify f_salt_struct = 1. Concentration by evaporation is not represented (follow the salinity with [Water quality](wq.md)). Example [examples/coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md) |
| Stratification of a brackish lake or reservoir (position of the halocline) | 1 / 0 | 1010–1020 | salt_hss0 = thickness of the lower layer | — | With a sharp interface there is no mixed layer or entrainment |
| Cutoff wall of a subsurface dam (saltwater-intrusion prevention or storage type) | 0 / 1 (f_salt_sill = 1) | 1025 | The saltwater wedge of a run without the wall, or a salinized aquifer (fn_salt_hgs0) | f_gwlateral=1, the soil depth fn_sd of the wall column set to ground − crest, tide fn_tide | Section "Cutoff walls and steps in the aquifer base" below. Example [examples/tidal_aquifer](../../../examples/tidal_aquifer/en/README.md) |

## Overall configuration (&list_salt)

| Parameter | Default | Meaning |
|---|---|---|
| f_salt_surf | 1 | 1: surface salt layer (advection + bottom gravity current) |
| f_salt_gw | 1 | 1: subsurface (soil layer) salt zone. **Requires f_gwlateral=1** |
| f_salt_exch | 1 if both are enabled | How the surface–subsurface exchange (infiltration, seepage) is split into fresh and salt water. 1: infiltration takes the bottom salt water first, seepage the upper fresh water first. 2: seepage is mixed in the salt fraction before seepage (lower-bound sensitivity case). 0: counted as fresh water (for comparison with the salinization via the river switched off). 1 and 2 require f_salt_surf=1 and f_salt_gw=1 (section below) |
| f_salt_struct | 0 | Surface salt water carried by structures (pumps, culverts, diversions) and the sinks of internal sources. 0: not carried. 1: the bottom salt water first. 2: by the mixing ratio (sensitivity case). 1 and 2 require f_salt_surf=1 (section below) |
| f_salt_sill | 0 | 1: at an edge with a step in the aquifer base, salt water below the higher base does not pass (when the cutoff wall of a subsurface dam is represented by cells whose aquifer base is raised to the crest). Requires f_salt_gw=1 (section below) |
| salt_rhof / salt_rhos | 1000 / 1025 | Densities of fresh and salt water (kg/m3); they set the density difference ε |
| salt_alpha | 1.0 | Share α of the surface salt layer carried by the flow (1 = proportional to the concentration; 0.5–1 for the bottom layer being carried less by the flow) |
| salt_ni | 0.025 | Interfacial Manning roughness of the bottom gravity current |
| salt_hss0 / fn_salt_hss0 | 0 / — | Initial thickness of the surface salt layer (specified as part of the existing depth; a uniform value or a map). Not used when starting from a saved state ([restart](restart.md)) |
| salt_hgs0 / fn_salt_hgs0 | 0 / — | Initial subsurface salt storage (**salt water added** = also added to Hg; a uniform value or a map). Not used when starting from a saved state |
| salt_eps | 1e-3 | Regularization amount for the dry test (m) |
| salt_eps_h | 1e-2 | Width of the head difference over which the square-root law of the gravity current is linearized (m) |
| salt_diagratio | 1/3 | Diagonal partitioning (normally no need to change). It shares the passage widths with the lateral flow of the soil layer (`f_gwlateral = 1`), so give the same value as `gw_diagratio` (a different value stops the run) |
| salt_nsubmax | 200 | Upper bound of the adaptive subcycling of the surface gravity current |

## Connection to the sea

Sea cells (the sea mask of [Tide and sea surface](tide.md)) automatically become an "entirely salt, water level = tide
level" boundary.

- **Subsurface**: between the aquifer and the sea, salt water is exchanged in both directions according to the head
  difference, and fresh water only flows out to the sea. Tidal variations enter the boundary head directly. In ponded
  coastal cells (a coast with seepage, the computed sea at an estuary), the level of the ponded water and the weight of
  its salt layer are also counted in the head (the mechanism is in
  [the subsurface sea boundary of the explanation](salt_models.md#5-subsurface-sea-boundary)).
- **How the tide propagates**: tidal variations travel inland through the aquifer, with the amplitude decreasing and the
  phase lagging. In an aquifer saline throughout, the amplitude decay and phase lag agree within 1 % with the solution of
  Jacob and Ferris (diffusivity K(1+ε)b/Sy). The effective coast is the centre of the sea cell, half a cell offshore of
  the outer edge of the land ([test/gwtide](../../../test/gwtide/en/README.md)). When the top of a coastal cell holds fresh
  water, only salt water enters the land from the sea, so the amplitude near the coast is about 3 % smaller than the
  solution (the diffusivity obtained from the decay and the lag agrees to about 1 %; example
  [tidal_aquifer](../../../examples/tidal_aquifer/en/README.md)). Groundwater and the sea are connected only through the
  sea boundary, so computing the tide passed into groundwater requires f_salt_gw = 1.
- **Surface**: seawater that runs up onto land at high tide or in a storm surge is tracked as salt water, and salt
  water that returns to the sea is no longer counted. The salt layer of the sea cells is aligned from the start with
  the tidal water column hsea0 and is always entirely salt.

## Exchange of salt water between the surface and the subsurface (f_salt_exch)

The amounts of water infiltrating from river beds and ponded water into the soil layer and seeping out of the soil
layer when it overflows are set by the groundwater computation, and this setting splits them into fresh and salt
water. When both the surface and the subsurface salt layers are used, the default is 1 (figure and reasons in
[the explanation](salt_models.md#6-exchange-between-the-surface-and-the-subsurface-f_salt_exch)).

| f_salt_exch | Infiltration | Seepage | When to use |
|---|---|---|---|
| 1 (default) | the bottom salt water first | the upper fresh water first | salinization right below the river bed comes out on the high side |
| 2 | the bottom salt water first | mixed in the salt fraction before seepage | lower-bound sensitivity case. Computing both 1 and 2 shows the size of the salinization via the river as a range ([examples/estuary_barrage](../../../examples/estuary_barrage/en/README.md)) |
| 0 | counted as fresh water | counted as fresh water | for comparison with the salinization via the river switched off (salt water in excess of the total disappears) |

Evapotranspiration, percolation into layer 2 (f_gwlayer2) and exchange with the conduit layer are outside its scope
and are treated as fresh water.

## Transfer of salt water by structures (f_salt_struct)

The pumps, culverts and diversions of [structures](structure.md) and the sinks of internal sources in
[boundary conditions](boundary.md) do not carry the surface salt layer by default (0). For runs that drain seawater
through pumping stations or sluices, specify **1 (bottom first)**: the intake is taken to be at the bed of the
channel, and of the depth taken, the part up to the thickness of the salt layer is carried as salt water.
**2 (mixing ratio)** is a sensitivity case that carries only the salt fraction Hss/H of the water taken. The salt water
carried is added to the outlet cells, and the part of structures without an outlet and of sinks leaves the system
(figure in [the explanation](salt_models.md#8-transfer-by-structures-f_salt_struct)).

**Outputs for this section**: `out_struct_m3` and `lost_surf_m3` of the ledger `salt.csv`
([Output and monitoring](#output-and-monitoring)). The verification is
[test/saltledger](../../../test/saltledger/en/README.md).

## Cutoff walls and steps in the aquifer base (f_salt_sill)

The cutoff wall of a subsurface dam (an impermeable wall built in the ground) is represented by raising the aquifer
base of the wall column to the crest. With the soil-depth distribution fn_sd ([geographic information](geoinfo.md)),
set the wall cells to "ground − crest". Below the crest no water passes; water above the crest crosses the wall.

| Type | Crest | What it represents |
|---|---|---|
| Saltwater-intrusion prevention | above the saltwater wedge (near sea level) | stops the salt water in the lower part of the aquifer and lets the fresh water above overflow |
| Storage | near the ground | raises and stores the water table on the inland side up to the crest |

`f_salt_sill = 1` is the rule that, at an edge with a step in the aquifer base, salt water below the higher base does
not pass. By default (0), water entering the wall cell is carried with the composition (the proportions of fresh and
salt water) of the inland cell, so even after the salt surface next to the wall has fallen below the crest, salt water
below the crest keeps crossing the wall. The total groundwater flow (fresh plus salt water) uses the same formula in
both cases (the design is in [the explanation §4](salt_models.md#4-subsurface-salt-zone-the-total-flow-and-the-buoyancy-term)).

**Salt water remaining on the inland side of the wall**: salt water that was below the crest when the wall was built
remains, because it is not diluted by mixing (sharp interface). When fresh water flows over the crest, the surface of
the remaining salt water tilts upward toward the wall (by 1/ε = 40 times the difference of freshwater head), and only
the part that rises above the crest crosses the wall.

**Outputs for this section**: the salt surface next to the wall is read from `Hgs0001…` (interface = base + Hgs /
effective porosity), and the volume of the remaining salt water from `vol_gw_m3` of the ledger `salt.csv`. The check
is [test/gwsill](../../../test/gwsill/en/README.md), and the example that looks at cutoff walls through the tidal
response is [examples/tidal_aquifer](../../../examples/tidal_aquifer/en/README.md).

**What cannot be done**

- The permeability of the wall (leakage through the wall) cannot be given; below the crest no water passes at all. The
  permeability itself in the method that estimates the hydraulic conductivity of a cutoff wall from the tidal response
  (the function-monitoring method of NARO) cannot be reproduced.
- The thickness of the wall becomes the cell width. The resistance to flow over the crest is set by the cell width and
  depends on the grid size.
- The vertical convergence of flow near the crest (vertical flow) and the dilution of the remaining salt water by
  dispersion are not represented.
- A wall cannot be built in the middle of a run (the soil depth is restored from the saved state, so a restart cannot
  add a wall). Runs with and without the wall are compared side by side from the beginning.

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section.

**Fields** (rasters in `result/`, every `dt_file`)

| File | How | Contents |
|---|---|---|
| Hss0001... | rides on f_out_h (f_salt_surf=1) | thickness of the surface salt layer (m); part of the depth H (the bottom layer) |
| Hgs0001... | rides on f_out_hg (f_salt_gw=1) | subsurface salt storage (m, column equivalent); part of Hg |

**Ledger salt.csv** (balance of the salt-water volume)

![The salt-water ledger salt.csv](../../figs/salt_ledger_en.svg)

Salt water is water, so the S columns of Log.txt (S_surf / S_grnd / S_total) are the fresh + salt totals. The volume
of salt water is written to `result/salt.csv` every recording interval `dt_recrd` (in m³; sea cells excluded): 2
columns of current amounts and 14 columns of cumulative inflows and outflows.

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
| lost_gw_m3 | amount removed by the subsurface consistency clamp (the part by which the subsurface storage fell below the salt water through evapotranspiration, percolation into layer 2, exchange with the conduit layer, or seepage with f_salt_exch = 0) |
| gvadj_m3 | the difference in volume on the ground side arising from the conversion of the surface–ground transfer (0 within round-off, because the transfer is converted so that the volumes match) |

- The balance closes as: surface volume = initial + in_sea − out_sea + in_edge − out_edge − out_stage − infil + seep
  − out_struct − lost_surf, and subsurface volume = initial + infil − seep + gvadj + in_sea_gw − out_sea_gw − out_pump
  − lost_gw (within the precision of the CSV; [test/saltledger](../../../test/saltledger/en/README.md)). The cumulative
  columns start from 0 on a restart. The replacement in the bands of [nesting](nest.md) is not counted.
- `lost_surf_m3` and `lost_gw_m3` are amounts that a model holding only the volume of salt water could not represent.
  Evaporation removes water only, so in reality the salt stays and concentrates, but here it appears as the volume by
  which the salt layer shrank ([explanation](salt_models.md#9-keeping-the-salt-water-volume-and-the-part-that-disappears)).

**Measurements** (probe and transect columns)

- No salt-specific column. For a point time series, pick the same cell of `Hss0001...` at each output time.

**Restart**

- Handled automatically through the private file `saltwater.dat` (fn_salt must have been enabled at save time).

**How to read and check**

- Fresh-layer thickness = H − Hss; subsurface fresh water = Hg − Hgs. The elevation of the subsurface interface is
  ground elevation − soil thickness + Hgs / sy0.
- The quasi-steady state of seawater intrusion can be checked by whether the depth of the interface against the
  distance from the coast follows the Ghyben–Herzberg relation (about 40 times the fresh-water head)
  ([test/freshlens](../../../test/freshlens/en/README.md) compares a freshwater lens on an island with the exact
  solution).
- Where run-up seawater went is checked with the last frame of `Hss0001...` (salt water left after drainage) and with
  the columns of `salt.csv` (the amounts that returned to the sea, that infiltrated into the ground, and that structures
  carried out).

## Notes on use

- **Prerequisite**: f_salt_gw=1 requires the lateral flow of the soil layer (f_gwlateral=1 in
  [Groundwater](gwflow.md)).
- **Quantities that need calibration**: the tip of a salt wedge in an estuary moves with `salt_ni` and `salt_alpha`.
  To apply the model to a real river, calibrate them against observations
  ([explanation §3](salt_models.md#3-surface-salt-layer-carried-by-the-flow-and-creeping-along-the-bottom)).
- **Salinization right below the river bed is on the high side**: the default f_salt_exch = 1 takes infiltrated salt
  water to sink at once to the bottom of the aquifer, so it comes out large. To show a range, also compute
  f_salt_exch = 2.
- **The salt-water volume is not a conserved quantity**: when only fresh water is removed, by evapotranspiration and
  the like, salt water in excess of the total disappears. Check the amounts with `lost_surf_m3` and `lost_gw_m3` of
  the ledger.
- **Structures do not carry salt water by default**: for runs in which a pumping station drains seawater, set
  f_salt_struct = 1.
- **Levees and barrages**: of the surface salt water creeping along the bottom, only the part above the crest of the
  ground, a levee or a seawall crosses. The lowering of a crest by a breach does not act on the salt water creeping
  along the bottom (the salt water carried by the water flowing through the breach does pass). Give the crest of an estuary
  barrage or sluice across the river as terrain (a step in the ground elevation), not as a virtual wall
  ([examples/estuary_barrage](../../../examples/estuary_barrage/en/README.md)).
- **Grid dependence of freshwater lenses**: the thickness of a lens has an error roughly proportional to the cell
  size; on a circular island with a radius of 11 cells it comes out a few percent too thin. The coastline becomes a
  staircase ([explanation §10](salt_models.md#10-accuracy-and-limits)).
- **The exchange at the sea boundary grows even in the steady state**: in the land cells next to the sea, salt water
  comes in and goes out again within the same step (net 0). `in_sea_gw_m3` and `out_sea_gw_m3` of the ledger keep
  growing even in the steady state. A freshwater lens also takes longer to settle
  ([explanation §5](salt_models.md#5-subsurface-sea-boundary)).
- **Offshore end of an estuary**: sea cells are always entirely salt, so at the edge of a computed sea that carries
  river water on top, salt water keeps entering under the boundary little by little
  ([explanation §5](salt_models.md#5-subsurface-sea-boundary)).
- **Corners of the domain**: in land cells at corners where the edge of the computational domain meets the sea, the
  conductance of the exchange with the sea is 5/6 (this does not happen on an island surrounded by sea on all sides).
- **Runs with a moving coastline**: if the sea mask is changed when restarting from a saved state, the newly created
  sea cells do not get the tidal water column. Run a calculation in which a sea-level rise moves the coastline from
  the beginning for each sea level ([handoff 00au](../../handoff/00au.md)).
- **Cells with a cross-section shape σ** ([channel models](channel_models.md) §3): the exchange and the gravity
  current count the salt layer differently (the size of the difference has not been checked;
  [handoff 00aq](../../handoff/00aq.md)).
- **When comparing with earlier versions**: the list of changes that altered results is in
  [explanation §11](salt_models.md#11-changes-that-altered-results-for-comparing-with-earlier-versions).

## Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default).

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| f_salt_surf / f_salt_gw | 1 / 1 | enable the surface and subsurface salt layers | **method** both by default; the combinations by use are in "Settings by use" |
| f_salt_exch | 1 if both are enabled | fresh/salt split of the surface–subsurface exchange | **method** with a sharp interface, the bottom salt water touches the river bed and the upper part of the aquifer is fresh (own simplification; developer.md §47.5). With both layers enabled, the physically consistent side is the default; 2 is the lower-bound sensitivity case (§47.9), 0 is for comparison |
| f_salt_struct | 0 | transfer of the surface salt layer by structures and sinks | **method** not carried by default (how salt water is carried depends on the height of the intake, so it is carried only when specified). Taking the intake of pumping stations and sluices to be at the bed (1) is consistent with the sharp interface that puts the salt water at the bottom (own simplification; developer.md §146, in Japanese). 2 is the sensitivity case for water mixed as it is taken |
| salt_rhof / salt_rhos | 1000 / 1025 kg/m³ | densities of fresh water and seawater (density difference $`\varepsilon`$ = 2.5 %) | **customary value** the density of standard seawater (salinity 35); Ghyben–Herzberg 1/ε ≈ 40[^bear79] |
| salt_alpha | 1.0 | share of the surface salt layer carried by the flow | **empirical** 1 = proportional to the concentration (layer thickness); calibrate within 0.5–1 for the bottom layer being carried less by the flow |
| salt_ni | 0.025 | interfacial Manning roughness of the bottom gravity current | **empirical** a placeholder of the order of a bed roughness; calibrate on observed positions of the salt wedge |
| salt_hss0 / salt_hgs0 | 0 / 0 | initial thickness of the salt layer and subsurface salt storage | **given** supply the existing salt-water surface (geoelectric surveys, salinity in observation wells) when known |
| salt_eps / salt_eps_h | 1e-3 / 1e-2 m | regularization amount of the dry test / linearization width of the square-root law | **numerical** of the same kind as dd of the shallow-water side and gwc_eps_h of the conduit layer |
| salt_diagratio | 1/3 | diagonal partitioning | **method** the same as the default of `gw_diagratio`. It shares the passage widths with the lateral flow of the soil layer, so the same value as `gw_diagratio` (a different value stops the run; developer.md §98, in Japanese) |
| salt_nsubmax | 200 | upper bound of the subcycling of the gravity current | **numerical** |
| f_salt_sill | 0 | sill at a step in the aquifer base | **method** the default is the conventional formula (the step is not seen). 1 is consistent with the geometry in which the face of the step is impermeable (own simplification; developer.md §154, in Japanese). The total flow is not changed |

**Where to look when revising the defaults**

- The density of salt water follows from the salinity and the temperature through the equation of state of seawater
  (1026 at salinity 35 and 15 °C; 1005–1015 for brackish water at the head of a bay). The basis of the
  sharp-interface approximation and of the Ghyben–Herzberg relation is in Bear[^bear79]; a practical implementation of
  the same kind is MODFLOW SWI2[^bakker13].
- Give the initial subsurface salt-water surface in fn_salt_hgs0, interpolating salinity profiles of observation wells
  or geoelectric sections in GIS. Without them, start without salt and wait for the intrusion to reach a quasi-steady
  state (spin-up).

## Tests and examples

- [test/salt](../../../test/salt/en/README.md): judges the fresh/salt split of the surface–subsurface exchange
  (schematic experiment C1: the analytic end state of infiltration; C2, C3: seepage from an entirely salt aquifer and
  synchronization with dt_gwflow; C4: seepage from a partly salt aquifer with f_salt_exch=1 and 2) and the gravity
  current and virtual walls (D1: levee, D2: seawall) against analytic end states. The pool-partition experiment
  (approach to a stable stratification) is a regression only and does not judge the salt layer; the seawater-intrusion
  equilibrium is run by hand with `Run_sea.sh` (it only checks that a mismatching `salt_diagratio` stops the run).
- [examples/estuary_barrage](../../../examples/estuary_barrage/en/README.md): how the presence of an estuary barrage
  affects the salt wedge travelling up a river and the intrusion of salt water into the surrounding aquifer (eight
  cases: with/without the barrage × no exchange split / split / mixing ratio / clogged river bed).
- [test/saltledger](../../../test/saltledger/en/README.md): closure of the salt-water ledger `salt.csv` and the value of
  each path (inflow from and outflow to the sea, shrinkage by evaporation, transfer by structures f_salt_struct = 0, 1,
  2, the split of infiltration and seepage, the subsurface sea boundary, well pumping).
- [examples/coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md): drainage of the
  seawater that flooded a lowland in a tsunami or storm surge, and what happens afterwards to the salt water that
  entered the aquifer (comparison of the drainage speed and of how well pumping is continued).
- [test/freshlens](../../../test/freshlens/en/README.md): the steady freshwater lens of circular and elliptical islands
  compared with the exact Dupuit–Ghyben–Herzberg solution (the discharge potential of Strack[^strack76]), checking the
  gradient, the position of the coast, the Ghyben–Herzberg relation, the area where the fresh water reaches the base,
  first-order convergence on coarser grids, and a restart round trip.
- [examples/freshlens_lab](../../../examples/freshlens_lab/en/README.md): comparison with a laboratory experiment on a
  freshwater lens (Ishida et al. 2016). The rate at which the fresh-water zone at the centre descends agrees, but the
  model reaches the times when fresh water arrives 0.7 to 1.9 hours early, so it does not reproduce the experiment (it
  does not represent the vertical flow in the tank or the capillary fringe above the water table).
- [test/gwtide](../../../test/gwtide/en/README.md): the tidal response of a coastal aquifer (amplitude decay and phase lag)
  compared with the solution of Jacob and Ferris and with the solutions including the reflection at an inland end and at
  a cutoff wall, and the rise of the mean water table under a large tide compared with the solution of Philip.
- [test/gwsill](../../../test/gwsill/en/README.md): salt water below the crest of a cutoff wall does not cross the wall
  (f_salt_sill = 1), and the difference from the default 0.
- [examples/tidal_aquifer](../../../examples/tidal_aquifer/en/README.md): the tidal response and the tidal method in a
  coastal aquifer modelled on Ryukyu limestone, the tidal response across the cutoff wall of a subsurface dam (periods
  with and without overflow, partial damage of the wall), and the salt water left when a wall is built in a salinized
  aquifer.
- [examples/freshlens_island](../../../examples/freshlens_island/en/README.md): the freshwater lens of an island
  modelled on Tarama Island compared with the observed fresh-salt boundary, and a mock experiment of sea-level rise
  (+0.5 and +1.0 m) on a cliff-coast island, an island with a shallow aquifer base and a low island (where the
  coastline does not move the lens just rises, and on the low island the fresh water falls by more than the area).
- Worked example of the format: [examples/List_samples/en/list_salt.txt](../../../examples/List_samples/en/list_salt.txt).

## References

[^bear79]: Bear, J. (1979): *Hydraulics of Groundwater*. McGraw-Hill, New York. (sharp-interface approximation and the Ghyben–Herzberg relation)
[^bakker13]: Bakker, M., Schaars, F., Hughes, J. D., Langevin, C. D. and Dausman, A. M. (2013): Documentation of the Seawater Intrusion (SWI2) Package for MODFLOW. *U.S. Geological Survey Techniques and Methods*, 6-A46. (a practical implementation of the two-zone sharp-interface method)
[^strack76]: Strack, O. D. L. (1976): A single-potential solution for regional interface problems in coastal aquifers. *Water Resources Research*, 12(6), 1165–1174. (a steady solution that describes the fresh and salt zones with one discharge potential)
