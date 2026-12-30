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
- [Verification cases](#verification-cases)
- [Examples](#examples)

The water depth and the subsurface storage (H, Hg) stay as the totals of fresh and salt water, and the salt water at
their bottom is tracked (at the surface, the thickness of the salt layer Hss; underground, the salt-water storage Hgs as
an equivalent column). Fresh water and salt water are taken not to mix but to meet at a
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
- **Salt wedges in river mouths**: salt water that travels up a river from the sea along the bed. The river discharge
  sets the thickness of the fresh water left at the mouth and where the wedge stops, and a strong flow pushes the salt
  water out of the river. Blocking by a barrage can also be computed.
- **Where run-up and flooding seawater goes**: seawater that a storm surge or tsunami brings onto land is tracked as
  salt water, and the paths by which pumping stations drain it and it soaks into the ground are counted.
- **Salinization of the ground from river beds and the land surface**: salt water entering the aquifer from a river
  bed carrying a salt wedge or from flooded farmland, and its seepage back out.
- **Salt water drawn in by pumping**: wells (f_gwpump of [Groundwater](gwflow.md)) pump fresh water first and take
  what is lacking from the salt water.
- **Tidal propagation and subsurface dams**: the tide travelling inland through the aquifer (amplitude decay and phase
  lag), and salt water held back by a cutoff wall (for a leaking wall, the
  [thin cutoff wall](gwflow.md#thin-cutoff-wall-f_gwwall1-list_gwflow_wall)).

**What it cannot do** (reasons and effects in [Accuracy and limits of the explanation](salt_models.md#12-accuracy-and-limits))

- Mixing of the layers (generation of brackish water), transition zones and fingering. The interface always stays
  sharp. Bores and breaking on the interface between fresh and salt water are not solved either.
- Vertical flow (Dupuit approximation). The rise of the salt-water surface under a well appears only as a change of
  thickness.
- Salinity concentrations and their increase by evaporation. Concentrations are followed in the
  [water quality](wq.md) chapter (the salt layers of this model and the salinity of water quality are not coupled).

## Just try it (minimal input)

Every parameter has a default (seawater 1025 and fresh water 1000 kg/m³ = a density difference of 2.5 %). The
subsurface salt zone, which is on by default (f_salt_gw = 1), presupposes the lateral flow of the soil layer
(f_gwlateral = 1 of [the groundwater chapter](gwflow.md); the lateral hydraulic conductivity and the specific yield are
shared), so an empty &list_salt runs only when fn_gwflow gives f_gwlateral = 1 (without it the run stops at start-up).
To try the surface salt layer alone, turn the subsurface salt zone off.

```
&list_salt
  f_salt_gw = 0
/
```

To use both the surface and the subsurface, combine an empty &list_salt with f_gwlateral = 1 in fn_gwflow. To make the
sea a salt-water boundary, give the sea mask fn_sw and the tide fn_tide ([the tide chapter](tide.md)); the model also
runs in a closed domain without a sea.

## Settings by use

![Uses and combinations of settings](../../figs/salt_uses_en.svg)

The defaults are a middle ground that lets the two layers of seawater and fresh water move. When the target is known,
start from the following (these quantities change with calibration). Notes for each type follow the table.

| Type | f_salt_surf / f_salt_gw | salt_rhos (kg/m³) | Initial salt water | Used together with | Example |
|---|---|---|---|---|---|
| Salt wedge in a coastal aquifer | 0 / 1 | 1025 | the existing salt-water surface (fn_salt_hgs0) or none | f_gwlateral = 1, recharge (rainfall + Green-Ampt) | — |
| Freshwater lens of an island (effect of sea-level rise) | 0 / 1 | 1025 | salt over the full depth up to sea level | rainfall + Green-Ampt, f_gwlateral = 1, the sea mask around the island + fn_tide | [freshlens_island](../../../examples/freshlens_island/en/README.md) |
| Salt wedge in an estuary or tidal river | 1 / 0 | 1025 (brackish water at the head of a bay 1005–1015) | 0 | fn_tide + segment inflow (river discharge) | [estuary_barrage](../../../examples/estuary_barrage/en/README.md), [test/saltwedge](../../../test/saltwedge/en/README.md) |
| Estuary barrage and salinization of the surrounding ground | 1 / 1 | 1025 | fn_salt_hgs0 for the aquifer under the sea | fn_tide + segment inflow + Green-Ampt + f_gwlateral = 1 | [estuary_barrage](../../../examples/estuary_barrage/en/README.md) |
| Where storm-surge or tsunami seawater goes | 1 / 0 | 1025 | 0 (in a computed sea, fn_salt_hss0 = water depth) | tide (storm surge) or boundary incidence (tsunami) + seawalls | [coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md) |
| Salt damage in reclaimed land and lowlands (intrusion and drainage) | 1 / 1 | 1025 | the existing salt-water surface (fn_salt_hgs0) | drainage pumps ([structures](structure.md)) + f_salt_struct = 1 | [coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md) |
| Stratification of a brackish lake or reservoir (position of the halocline) | 1 / 0 | 1010–1020 | salt_hss0 = thickness of the lower layer | — | — |
| Cutoff wall of a subsurface dam (saltwater-intrusion prevention or storage type) | 0 / 1 (f_salt_sill = 1) | 1025 | the salt wedge of a run without the wall, or a salinized aquifer | f_gwlateral = 1, the soil depth fn_sd of the wall column, fn_tide | [tidal_aquifer](../../../examples/tidal_aquifer/en/README.md) |
| Cutoff wall that leaks, or that is much thinner than a cell | 0 / 1 | 1025 | as above | f_gwlateral = 1 + the [thin cutoff wall](gwflow.md#thin-cutoff-wall-f_gwwall1-list_gwflow_wall) (f_gwwall = 1), fn_tide | [test/gwwall](../../../test/gwwall/en/README.md) |

- **Salt wedge in a coastal aquifer**: for a sandy aquifer, start from K_sh 3600–36000 mm/h (1e-3 to 1e-2 m/s), sy0
  0.2–0.3 and sd0 = aquifer thickness 5–20 m. Without an existing salt-water surface, start without salt and wait for
  the intrusion to reach a quasi-steady state. With recharge a freshwater lens appears.
- **Freshwater lens of an island**: the initial salt water is fn_salt_hgs0 = specific yield sy0 × (sea level − base).
  Reaching the steady state takes about ten times the volume of fresh water in the lens divided by the annual recharge
  (run until vol_gw_m3 of the ledger `salt.csv` settles). For a sea-level rise, restart from the saved state with a
  higher tide level (if the coastline moves, start again from the beginning for each sea level;
  [Restarts and comparisons](#restarts-and-comparisons)).
- **Salt wedge in an estuary**: start from the defaults (f_salt_current = 1, salt_ni 0.01). The length of the wedge
  varies strongly with the discharge (formula for an estimate in
  [§4 of the explanation](salt_models.md#a-salt-wedge-in-balance-with-the-river-flow)), and a smaller salt_ni makes it longer. When the
  position of the tip has been observed, calibrate salt_ni within 0.005–0.015. The sea mask may be placed at the mouth
  or offshore, and the apparent depth of the tide, hsea0, is made at least the depth of the mouth
  ([connection to the sea](#surface)).
- **Estuary barrage**: f_salt_exch stays at its default 1. Give the barrage as a step in the terrain (crest above high
  water). By default the land aquifer starts empty, so fill it with the initial saturation gw_sat0
  ([groundwater](gwflow.md)) or put a preliminary stage that fills it with fresh water from a flood and rainfall (the
  example uses the preliminary stage).
- **Where run-up seawater goes**: mixing is not solved, so this is for the extent of the salt-water run-up and where
  it drains. Water entering from the sea of the sea mask is salt, while water entering through open edges (except
  lateral Neumann edges) and water-level-specified cells is fresh, so for a tsunami by boundary incidence give the salt
  water of the computed sea as an initial value. Check the amounts that entered and left with the ledger `salt.csv`.
- **Salt damage in reclaimed land and lowlands**: run-up or ponded seawater enters the aquifer by infiltration, and
  groundwater containing salt water returns to the surface by seepage
  ([f_salt_exch](#exchange-of-salt-water-between-the-surface-and-the-subsurface-f_salt_exch)). For runs in which a
  pumping station drains seawater, specify f_salt_struct = 1. Concentration by evaporation is not represented (follow
  the salinity with [water quality](wq.md)).
- **Stratification of a brackish lake or reservoir**: with a sharp interface there is no mixed layer or entrainment.
- **Cutoff wall of a subsurface dam**: for a wall that lets no water through, set the soil depth of the wall column to
  "ground − crest" ([Cutoff walls and steps in the aquifer base](#cutoff-walls-and-steps-in-the-aquifer-base-f_salt_sill)).
  To look at the leakage of the wall, and when the cells are much wider than the wall is thick, use the
  [thin cutoff wall](gwflow.md#thin-cutoff-wall-f_gwwall1-list_gwflow_wall).

## Overall configuration (&list_salt)

| Parameter | Default | Meaning |
|---|---|---|
| f_salt_surf | 1 | 1: surface salt layer (the part carried by the flow + the part creeping along the bottom) |
| f_salt_current | 1 | Form of the flow of the surface salt layer along the bottom. 1: has inertia and is capped at the limit of a two-layer flow (composite Froude number 1); it also acts toward sea cells. 0: diffusive type without inertia; it does not act toward sea cells ([explanation](salt_models.md#4-surface-salt-layer-carried-by-the-flow-and-creeping-along-the-bottom)) |
| f_salt_gw | 1 | 1: subsurface (soil layer) salt zone. **Requires f_gwlateral=1** |
| f_salt_exch | 1 if both are enabled | How the surface–subsurface exchange (infiltration, seepage) is split into fresh and salt water. 1: infiltration takes the bottom salt water first, seepage the upper fresh water first. 2: seepage is mixed in the salt fraction before seepage (lower-bound sensitivity case). 0: counted as fresh water (for comparison with the salinization via the river switched off). 1 and 2 require f_salt_surf=1 and f_salt_gw=1 (section below) |
| f_salt_struct | 0 | Surface salt water carried by structures (pumps, culverts, diversions) and the sinks of internal sources. 0: not carried. 1: the bottom salt water first. 2: by the mixing ratio (sensitivity case). 1 and 2 require f_salt_surf=1 (section below) |
| f_salt_sill | 0 | 1: at an edge with a step in the aquifer base, salt water below the higher base does not pass (when the cutoff wall of a subsurface dam is represented by cells whose aquifer base is raised to the crest). Requires f_salt_gw=1 (section below) |
| salt_rhof / salt_rhos | 1000 / 1025 | Densities of fresh and salt water (kg/m3); they set the density difference ε |
| salt_alpha | 1.0 | Share α of the surface salt layer carried by the flow (1 = proportional to the concentration; 0.5–1 for the bottom layer being carried less by the flow) |
| salt_ni | 0.01 | Manning roughness of the interface for the salt water creeping along the bottom. It sets the length of a salt wedge in a river mouth |
| salt_hss0 / fn_salt_hss0 | 0 / — | Initial thickness of the surface salt layer (specified as part of the existing depth; a uniform value or a map). Not used when starting from a saved state ([restart](restart.md)) |
| salt_hgs0 / fn_salt_hgs0 | 0 / — | Initial subsurface salt storage (**salt water added** = also added to Hg; a uniform value or a map). Not used when starting from a saved state |
| salt_eps | 1e-3 | Regularization amount for the dry test (m) |
| salt_eps_h | 1e-2 | For f_salt_current = 0, the width of the head difference over which the square-root law is linearized (m) |
| salt_diagratio | 1/3 | Diagonal partitioning (normally no need to change). It shares the passage widths with the lateral flow of the soil layer (`f_gwlateral = 1`), so give the same value as `gw_diagratio` (a different value stops the run) |
| salt_nsubmax | 200 | Upper bound of the number of parts into which the time step is split for the surface flow along the bottom |

## Connection to the sea

Sea cells (the sea mask of [Tide and sea surface](tide.md)) automatically become an "entirely salt, water level = tide
level" boundary.

### Subsurface

Between the aquifer and the sea, salt water is exchanged in both directions according to the head difference, and
fresh water only flows out to the sea. Tidal variations enter the boundary head directly. In ponded coastal cells (a
coast with seepage, the computed sea at an estuary), the level of the ponded water and the weight of its salt layer
are also counted in the head (the mechanism is in
[the subsurface sea boundary of the explanation](salt_models.md#6-subsurface-sea-boundary)).

### How the tide propagates

Tidal variations travel inland through the aquifer, with the amplitude decreasing and the phase lagging (the general
theory is in [the tidal response of coastal aquifers in the explanation](salt_models.md#2-tidal-response-of-coastal-aquifers)).
In an aquifer saline throughout, the amplitude decay and phase lag agree within 1 % with the solution of Jacob and
Ferris (diffusivity K(1+ε)b/Sy). The effective coast is the centre of the sea cell, half a cell offshore of the outer
edge of the land ([test/gwtide](../../../test/gwtide/en/README.md)). When the top of a coastal cell holds fresh water,
the amplitude near the coast is about 3 % smaller than the solution (the diffusivity obtained from the decay and the
lag agrees to about 1 %; example [tidal_aquifer](../../../examples/tidal_aquifer/en/README.md)). This is taken to be
because only salt water enters the land from the sea, but the cause has not been isolated
([handoff 00ay](../../handoff/00ay.md)).

Groundwater and the sea are connected only through the sea boundary, so computing the tide passed into groundwater
requires f_salt_gw = 1.

### Surface

Seawater that runs up onto land from the sea of the sea mask at high tide or in a storm surge is tracked as salt water
(with `salt_alpha` < 1, only the fraction α of the entering water becomes salt water), and salt water that returns to
the sea is no longer counted. Water entering through open edges and water-level-specified cells is fresh (only lateral
Neumann edges let it in with the composition of the mirror cell; [boundary conditions](boundary.md)).

The salt layer of the sea cells is aligned from the start with the tidal water column hsea0 and is always entirely
salt. Salt water also creeps along the bottom between land and sea cells (a sea cell is taken as water that is entirely
salt down to the ground of the neighbouring land cell). So even where the river water flows out to the sea, salt water
travels up the river beneath it. The thickness of the fresh water left at the mouth follows from the river discharge and
does not have to be given ([explanation](salt_models.md#4-surface-salt-layer-carried-by-the-flow-and-creeping-along-the-bottom)).

- **Position of the sea mask**: whether the mask starts at the mouth or the sea outside the mouth is computed and the mask
  lies beyond it, the length of the salt wedge hardly changes (2.5 % with the mask 480 m offshore in
  [test/saltwedge](../../../test/saltwedge/en/README.md)). When the sea outside the mouth is computed, giving its salt
  water at the start with fn_salt_hss0 makes the run settle sooner.
- **hsea0 at least the depth of the mouth**: when hsea0 ([the tide chapter](tide.md); 1 m by default) is shallower than
  the mouth, the depth-averaged flow can leave to the sea only through that depth.

## Exchange of salt water between the surface and the subsurface (f_salt_exch)

The amounts of water infiltrating from river beds and ponded water into the soil layer and seeping out of the soil
layer when it overflows are set by the groundwater computation, and this setting splits them into fresh and salt
water. When both the surface and the subsurface salt layers are used, the default is 1 (figure and reasons in
[the explanation](salt_models.md#7-exchange-between-the-surface-and-the-subsurface-f_salt_exch)).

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
(figure in [the explanation](salt_models.md#9-transfer-by-structures-f_salt_struct)). The rule is common to all
structures and cannot be chosen per structure. Ponds (rscap) and pumps that draw from the conduit continuum layer carry
no salt water with any value, and salt water entering the capture zone of a dam or lake disappears (`lost_surf_m3` of
the ledger).

**Outputs for this section**: `out_struct_m3` and `lost_surf_m3` of the ledger `salt.csv`
([Ledger](#ledger-saltcsv)). The verification is [test/saltledger](../../../test/saltledger/en/README.md).

## Cutoff walls and steps in the aquifer base (f_salt_sill)

A cutoff wall that lets no water through (the wall built in the ground for a subsurface dam) can be represented by raising
the aquifer base of the wall column to the crest. With the soil-depth distribution fn_sd ([geographic information](geoinfo.md)),
set the wall cells to "ground − crest". Below the crest no water passes; water above the crest crosses the wall.
A wall that leaks is represented with the [thin cutoff wall](gwflow.md#thin-cutoff-wall-f_gwwall1-list_gwflow_wall)
(f_gwwall = 1) placed on the faces between cells. It throttles the flow of the salt water with the leakance of the wall too,
so f_salt_sill is not needed.

| Type | Crest | What it represents |
|---|---|---|
| Saltwater-intrusion prevention | above the saltwater wedge (near sea level) | stops the salt water in the lower part of the aquifer and lets the fresh water above overflow |
| Storage | near the ground | raises and stores the water table on the inland side up to the crest |

![The two types of cutoff wall, and the final states with f_salt_sill = 1 and 0](../../figs/salt_sill_en.svg)

`f_salt_sill = 1` is the rule that, at an edge with a step in the aquifer base, salt water below the higher base does
not pass. By default (0), water entering the wall cell is carried with the composition (the proportions of fresh and
salt water) of the inland cell, so even after the salt surface next to the wall has fallen below the crest, salt water
below the crest also crosses the wall until the salt-water heads Φs on both sides become equal (panel (d) of the
figure; in [test/gwsill](../../../test/gwsill/en/README.md) it falls to 0.93 m below the crest and stops, while with 1
it stops at the crest). The formula of the total groundwater flow (fresh plus salt water) is the same in both cases,
and the difference shows through the buoyancy term via the distribution of salt water (the water table next to the
wall in gwsill is +0.119 m with 1 and +0.140 m with 0; the design is in
[the subsurface salt zone of the explanation](salt_models.md#5-subsurface-salt-zone-the-total-flow-and-the-buoyancy-term)).

**Salt water remaining on the inland side of the wall**: salt water that was below the crest when the wall was built
remains, because it is not diluted by mixing (sharp interface). When fresh water flows over the crest, the surface of
the remaining salt water tilts upward toward the wall (by 1/ε = 40 times the difference of freshwater head), and only
the part that rises above the crest crosses the wall (panel (c) of the figure).

**Outputs for this section**: the salt surface next to the wall is read from `Hgs0001…` (interface = base + Hgs /
sy0), and the volume of the remaining salt water from `vol_gw_m3` of the ledger `salt.csv`. The check
is [test/gwsill](../../../test/gwsill/en/README.md), and the example that looks at cutoff walls through the tidal
response is [examples/tidal_aquifer](../../../examples/tidal_aquifer/en/README.md).

**What this representation cannot do**

- Leakage through the wall cannot be represented (below the crest no water passes at all). Runs that look at the relation
  between the hydraulic conductivity of a wall and the tidal response use the
  [thin cutoff wall](gwflow.md#thin-cutoff-wall-f_gwwall1-list_gwflow_wall) (example
  [examples/subsurface_dam](../../../examples/subsurface_dam/en/README.md)).
- The thickness of the wall becomes the cell width. The resistance to flow over the crest is set by the cell width and
  depends on the grid size.
- A wall cannot be built in the middle of a run (the soil depth is restored from the saved state, so a restart cannot
  add a wall). Runs with and without the wall are compared side by side from the beginning. With the thin cutoff wall, a
  run can be restarted with a wall from the saved state of a run without one.

Neither representation shows the vertical convergence of flow near the crest (vertical flow) or the dilution of the
remaining salt water by dispersion.

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section.

### Fields

Rasters in `result/`, written every `dt_file`.

| File | How | Contents |
|---|---|---|
| Hss0001... | rides on f_out_h | thickness of the surface salt layer (m); part of the depth H (the bottom layer) |
| Hgs0001... | rides on f_out_hg | subsurface salt storage (m, column equivalent); part of Hg |

When fn_salt is given, the files of a layer that is not computed (Hss with f_salt_surf = 0, Hgs with f_salt_gw = 0)
are also written (0 in land cells).

### Ledger salt.csv

![The salt-water ledger salt.csv](../../figs/salt_ledger_en.svg)

Salt water is water, so the S columns of Log.txt (S_surf / S_grnd / S_total) are the fresh + salt totals. The volume
of salt water is written to `result/salt.csv` every recording interval `dt_recrd` (in m³; sea cells excluded): 1
column of the time `time_s` (seconds), 2 columns of current amounts and 14 columns of cumulative inflows and outflows.

| Columns | Meaning |
|---|---|
| vol_surf_m3 / vol_gw_m3 | volume of the surface salt layer / of the subsurface salt water (current amounts) |
| in_sea_m3 / out_sea_m3 | amount that entered the surface from the sea / left the surface to the sea (sums over the edges, of the part carried by the flow and the part that creeps in along the bottom). With an arrested wedge both keep growing while they balance |
| in_edge_m3 / out_edge_m3 | amount that entered / left through open edges |
| out_stage_m3 | amount that left to water-level cells |
| infil_m3 / seep_m3 | amount moved from the surface to the ground by the split of infiltration / from the ground to the surface by the split of seepage (f_salt_exch) |
| in_sea_gw_m3 / out_sea_gw_m3 | at the subsurface sea boundary, amount that entered from the sea / left to the sea |
| out_pump_m3 | salt water pumped by wells (the part mixed in when fresh water was insufficient, including the part filled by inflowing salt water after the pumping) |
| out_struct_m3 | amount carried out of the system by structures and sinks (f_salt_struct = 1, 2) |
| lost_surf_m3 | amount removed by the surface consistency clamp: the part by which the depth fell below the salt layer, which arises from evapotranspiration, withdrawals, absorption by ponds and dams, infiltration counted as fresh water (f_salt_exch = 0, or a run with only one of the layers), outflow from cells entirely of salt water with `salt_alpha` < 1, and advection of thin water (the face concentration of MUSCL) |
| lost_gw_m3 | amount removed by the subsurface consistency clamp: the part by which the subsurface storage fell below the salt water through evapotranspiration, percolation into layer 2, exchange with the conduit layer or seepage with f_salt_exch = 0, plus salt water that the lateral flow of the salt zone delivered beyond the subsurface storage of the receiving cell (the flux is capped on the sending side only) |
| gvadj_m3 | the difference in volume on the ground side arising from the conversion of the surface–ground transfer (0 within round-off, because the transfer is converted so that the volumes match) |

- The balance closes as: surface volume = initial + in_sea − out_sea + in_edge − out_edge − out_stage − infil + seep
  − out_struct − lost_surf, and subsurface volume = initial + infil − seep + gvadj + in_sea_gw − out_sea_gw − out_pump
  − lost_gw (within the precision of the CSV; [test/saltledger](../../../test/saltledger/en/README.md)). The cumulative
  columns start from 0 on a restart. The replacement in the bands of [nesting](nest.md) is not counted.
- `lost_surf_m3` and `lost_gw_m3` are amounts that a model holding only the volume of salt water could not represent.
  Evaporation removes water only, so in reality the salt stays and concentrates, but here it appears as the volume by
  which the salt layer shrank ([explanation](salt_models.md#10-keeping-the-salt-water-volume-and-the-part-that-disappears)).

### Probes and transects

There is no salt-specific column. For the salt-layer thickness at a point, pick the same cell of `Hss0001...` at each
output time.

### Restart

Handled automatically through the private file `saltwater.dat` (fn_salt must have been enabled at save time). With
f_salt_current = 1 the discharge of the flow along the bottom is saved too, and the restarted run gives the same result as
an uninterrupted one. From a saved state without that discharge (saved with f_salt_current = 0 or by an earlier version),
the flow along the bottom starts from 0 (a message on the screen says so).

### How to read and check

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

### Prerequisites and stops

- **Prerequisite**: f_salt_gw=1 requires the lateral flow of the soil layer (f_gwlateral=1 in
  [Groundwater](gwflow.md)).
- **Settings that stop at start-up**: the STG grid (f_gridsystem = 1). Initial values for a layer that is not computed
  (salt_hss0 and fn_salt_hss0 with f_salt_surf = 0, salt_hgs0 and fn_salt_hgs0 with f_salt_gw = 0). A `salt_diagratio`
  that differs from `gw_diagratio`. Combination with [vertical unsaturated infiltration and runoff](vz.md) (fn_vz),
  [storage-function runoff of sub-basins](sfm.md) (fn_sfm), [paddy storage](paddy.md) (fn_paddy) or the
  [soil water index](swi.md) (fn_swi). An update interval of groundwater (dt_gwflow if given) that exceeds the explicit
  stability limit of the subsurface salt zone (counted with K_sh(1+ε), including buoyancy).
- **When a run stops partway**: it stops when the number of parts into which the flow of the salt water along the bottom has
  to split the time step exceeds `salt_nsubmax`. With the default f_salt_current = 1 a time step fit for the shallow-water
  flow normally needs no splitting. With f_salt_current = 0, make dt smaller, make `salt_ni` or `salt_eps_h` larger, or
  raise `salt_nsubmax`.

### Biases in the results and calibration

- **Quantities that need calibration**: the length of a salt wedge in a river mouth depends on `salt_ni` (and
  `salt_alpha`). The default 0.01 broadly fits observations at five river mouths, but single rivers deviate by a factor
  of about 1.5. To apply the model to a real river, calibrate against observations
  ([using ENCflow, in the explanation](salt_models.md#11-using-encflow)).
- **Salinization right below the river bed is on the high side**: the default f_salt_exch = 1 takes infiltrated salt
  water to sink at once to the bottom of the aquifer, so it comes out large. To show a range, also compute
  f_salt_exch = 2.
- **The salt-water volume is not a conserved quantity**: when only fresh water is removed, by evapotranspiration and
  the like, salt water in excess of the total disappears. Check the amounts with `lost_surf_m3` and `lost_gw_m3` of
  the ledger (the list of causes is in the table of the [ledger](#ledger-saltcsv) above).
- **Structures do not carry salt water by default**: for runs in which a pumping station drains seawater, set
  f_salt_struct = 1.
- **Wells pump fresh water first**: while a cell holds fresh water, no salt water is pumped (the screen depth cannot be
  given), and salt water is pumped only for what the fresh water cannot supply. The time at which salt water starts to
  enter the well water (upconing) is not represented ([handoff 00aq](../../handoff/00aq.md)).

### Quirks of boundaries and the grid

- **Levees and barrages**: of the surface salt water creeping along the bottom, only the part above the crest of the
  ground, a levee or a seawall crosses. The lowering of a crest by a breach does not act on the salt water creeping
  along the bottom (the salt water carried by the water flowing through the breach does pass). Give the crest of an
  estuary barrage or sluice across the river as terrain (a step in the ground elevation), not as a virtual wall
  ([examples/estuary_barrage](../../../examples/estuary_barrage/en/README.md)).
- **Grid dependence of freshwater lenses**: the gradient of the discharge potential of a lens has an error roughly
  proportional to the cell size; on a circular island with a radius of 11 cells it is 2.75 % gentler than the exact
  solution. The water level at the centre comes out 1.1 % higher instead (because the effective position of the
  staircase coastline lies outside the outer edge of the land). Allow for errors of a few percent in either direction
  ([accuracy and limits of the explanation](salt_models.md#12-accuracy-and-limits)).
- **The exchange at the sea boundary grows even in the steady state**: in the land cells next to the sea, salt water
  comes in and goes out again within the same step (net 0). `in_sea_gw_m3` and `out_sea_gw_m3` of the ledger keep
  growing even in the steady state. A freshwater lens also takes longer to settle
  ([the subsurface sea boundary of the explanation](salt_models.md#6-subsurface-sea-boundary)).
- **The tip of a salt wedge comes out about 1.5 cells too far upstream**: the thin tip of the wedge spreads over the width
  of the cells, so in a river with a flat bed the tip lies about 1.5 cells upstream of the theory
  ([test/saltwedge](../../../test/saltwedge/en/README.md)). The relative error is large for a wedge only a few cells long.
- **A wedge that reaches the upstream end of the river**: when the wedge has reached the cells at the upstream end where the
  discharge is given, its length is set by the extent of the computation. Extend the river upstream, or include it up to
  where the bed rises above the sea level.
- **Corners of the domain**: in land cells at corners where the edge of the computational domain meets the sea, the
  conductance of the exchange with the sea is 5/6 (this does not happen on an island surrounded by sea on all sides).
- **Cells with a cross-section shape σ** ([channel models](channel_models.md) §3): the output `Hss` and the initial value
  `salt_hss0` are the volume of the salt water divided by the plan area of the channel, not the height of the interface,
  which lies higher ([explanation §4](salt_models.md#the-surface-salt-layer-in-encflow)).

### Restarts and comparisons

- **Runs with a moving coastline**: if the sea mask is changed when restarting from a saved state, the newly created
  sea cells do not get the tidal water column. Run a calculation in which a sea-level rise moves the coastline from
  the beginning for each sea level ([handoff 00au](../../handoff/00au.md)).
- **A cutoff wall made by raising the base cannot be added partway**: runs with and without the wall are compared side by
  side from the beginning ([the section on cutoff walls](#cutoff-walls-and-steps-in-the-aquifer-base-f_salt_sill)). The
  [thin cutoff wall](gwflow.md#thin-cutoff-wall-f_gwwall1-list_gwflow_wall) can be added at a restart.
- **When comparing with earlier versions**: the list of changes that altered results is in
  [the changes that altered results in the explanation](salt_models.md#13-changes-that-altered-results-for-comparing-with-earlier-versions).

## Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default).

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| f_salt_surf / f_salt_gw | 1 / 1 | enable the surface and subsurface salt layers | **method** both by default; the combinations by use are in "Settings by use" |
| f_salt_exch | 1 if both are enabled | fresh/salt split of the surface–subsurface exchange | **method** with a sharp interface, the bottom salt water touches the river bed and the upper part of the aquifer is fresh (own simplification; developer.md §47.5). With both layers enabled, the physically consistent side is the default; 2 is the lower-bound sensitivity case (§47.9), 0 is for comparison |
| f_salt_struct | 0 | transfer of the surface salt layer by structures and sinks | **method** not carried by default (how salt water is carried depends on the height of the intake, so it is carried only when specified). Taking the intake of pumping stations and sluices to be at the bed (1) is consistent with the sharp interface that puts the salt water at the bottom (own simplification; developer.md §146, in Japanese). 2 is the sensitivity case for water mixed as it is taken |
| salt_rhof / salt_rhos | 1000 / 1025 kg/m³ | densities of fresh water and seawater (density difference $`\varepsilon`$ = 2.5 %) | **customary value** the density of standard seawater (salinity 35); Ghyben–Herzberg 1/ε ≈ 40[^bear79] |
| salt_alpha | 1.0 | share of the surface salt layer carried by the flow | **empirical** 1 = proportional to the concentration (layer thickness); calibrate within 0.5–1 for the bottom layer being carried less by the flow |
| f_salt_current | 1 | form of the flow of the surface salt water along the bottom | **method** the form that agrees with the theory of two-layer flow (fresh-water thickness at the mouth, length of an arrested wedge, speed of advance in still water) is the default (the combination of formulas is our own; [explanation](salt_models.md#4-surface-salt-layer-carried-by-the-flow-and-creeping-along-the-bottom), developer.md §266, in Japanese). 0 reproduces earlier results |
| salt_ni | 0.01 | Manning roughness of the interface for the salt water creeping along the bottom | **empirical** fitted to 14 observed lengths of arrested salt wedges at five river mouths and channels (deviation by a factor of 1.6 with 0.009; developer.md §266.8, in Japanese). The value that fits single rivers is 0.005–0.015 |
| salt_hss0 / salt_hgs0 | 0 / 0 | initial thickness of the salt layer and subsurface salt storage | **given** supply the existing salt-water surface (geoelectric surveys, salinity in observation wells) when known |
| salt_eps / salt_eps_h | 1e-3 / 1e-2 m | regularization amount of the dry test / linearization width of the square-root law (f_salt_current = 0 only) | **numerical** of the same kind as dd of the shallow-water side and gwc_eps_h of the conduit layer |
| salt_diagratio | 1/3 | diagonal partitioning | **method** the same as the default of `gw_diagratio`. It shares the passage widths with the lateral flow of the soil layer, so the same value as `gw_diagratio` (a different value stops the run; developer.md §98, in Japanese) |
| salt_nsubmax | 200 | upper bound of the number of parts of the time step for the flow along the bottom | **numerical** |
| f_salt_sill | 0 | sill at a step in the aquifer base | **method** the default is the conventional formula (the step is not seen). 1 is consistent with the geometry in which the face of the step is impermeable (own simplification; developer.md §154, in Japanese). The formula of the total flow is not changed (the difference in the distribution of salt water acts on the total through the buoyancy term) |

**Where to look when revising the defaults**

- The density of salt water follows from the salinity and the temperature through the equation of state of seawater
  (1026 at salinity 35 and 15 °C; 1005–1015 for brackish water at the head of a bay). The basis of the
  sharp-interface approximation and of the Ghyben–Herzberg relation is in Bear[^bear79]; a practical implementation of
  the same kind is MODFLOW SWI2[^bakker13].
- Give the initial subsurface salt-water surface in fn_salt_hgs0, interpolating salinity profiles of observation wells
  or geoelectric sections in GIS. Without them, start without salt and wait for the intrusion to reach a quasi-steady
  state (spin-up).

## Verification cases

- [test/saltwedge](../../../test/saltwedge/en/README.md): the thickness of the fresh water at the mouth and the length and
  shape of a salt wedge arrested by the river flow, compared with the theory of two-layer flow (three discharges, two cell
  sizes, a river at 45 degrees). It also checks the expulsion by a strong flow, the position of the sea mask, the speed of
  salt water advancing in still water, and a restart round trip.
- [test/salt](../../../test/salt/en/README.md): judges the fresh/salt split of the surface–subsurface exchange and the
  flow along the bottom and virtual walls. C1 (infiltration) and D1, D2 (the flow along the bottom across a levee and a
  seawall) are compared with analytic end states; C2 and C3 (seepage from an entirely salt aquifer; C3 with a longer dt_gwflow for
  the synchronization) with the salt fraction of the water in the hollow and the salt-water volume; and C4 (seepage from
  a partly salt aquifer) checks that the salt fraction with f_salt_exch = 2 is larger than with 1. The pool-partition
  experiment (approach to a stable stratification) is a regression only and does not judge the salt layer; the
  seawater-intrusion equilibrium is run by hand with `Run_sea.sh` (it only checks that a mismatching `salt_diagratio`
  stops the run).
- [test/saltledger](../../../test/saltledger/en/README.md): closure of the salt-water ledger `salt.csv` and the column
  values of 13 configurations, each narrowed to one or two paths. Shrinkage by evaporation, transfer by structures
  f_salt_struct = 0, 1, 2 and the split of infiltration are judged against analytic values, the spread of the flow
  along the bottom and well pumping within ranges, and seepage and the subsurface sea boundary only by acting (a positive
  amount).
- [test/freshlens](../../../test/freshlens/en/README.md): the steady freshwater lens of circular and elliptical islands
  compared with the exact Dupuit–Ghyben–Herzberg solution (the discharge potential of Strack[^strack76]), checking the
  gradient, the position of the coast, the Ghyben–Herzberg relation, the area where the fresh water reaches the base,
  first-order convergence on coarser grids, and a restart round trip.
- [test/gwtide](../../../test/gwtide/en/README.md): the tidal response of a coastal aquifer (amplitude decay and phase lag)
  compared with the solution of Jacob and Ferris and with the solutions including the reflection at an inland end and at
  a cutoff wall, and the rise of the mean water table under a large tide compared with the solution of Philip.
- [test/gwsill](../../../test/gwsill/en/README.md): salt water below the crest of a cutoff wall does not cross the wall
  (f_salt_sill = 1), and the difference from the default 0.
- [test/gwwall](../../../test/gwwall/en/README.md): for the thin cutoff wall (f_gwwall = 1), the tidal response of a
  salt-water aquifer across walls at the coastline and inland compared with the periodic solution, and a check that a wall
  in the lower half of the aquifer stops a salt wedge.
- [test/stg](../../../test/stg/en/README.md): giving fn_salt on the legacy STG grid (f_gridsystem = 1) stops the run at
  start-up.

## Examples

- [examples/freshlens_island](../../../examples/freshlens_island/en/README.md): the freshwater lens of an island
  modelled on Tarama Island compared with the observed fresh-salt boundary, and a mock experiment of sea-level rise
  (+0.5 and +1.0 m). On a cliff-coast island the lens just rises with the sea and the fresh-water volume hardly changes,
  on an island with a shallow impermeable base it increases slightly (+2.3 % and +3.5 %), and on a low island where land
  below the new sea level becomes sea the fresh water falls by more than the area (67 % and 26 % against areas of 80 %
  and 43 %).
- [examples/freshlens_lab](../../../examples/freshlens_lab/en/README.md): comparison with a laboratory experiment on a
  freshwater lens (Ishida et al. 2016). The rate at which the fresh-water zone at the centre descends agrees, but the
  model reaches the times when fresh water arrives 0.7 to 1.9 hours early, so it does not reproduce the experiment (it
  does not represent the vertical flow in the tank or the capillary fringe above the water table).
- [examples/tidal_aquifer](../../../examples/tidal_aquifer/en/README.md): the tidal response and the tidal method in a
  coastal aquifer modelled on Ryukyu limestone, the tidal response across the cutoff wall of a subsurface dam (periods
  with and without overflow, partial damage of the wall), and the salt water left when a wall is built in a salinized
  aquifer.
- [examples/estuary_barrage](../../../examples/estuary_barrage/en/README.md): how the presence of an estuary barrage
  affects the salt wedge travelling up a river and the intrusion of salt water into the surrounding aquifer (eight
  cases: with/without the barrage × no exchange split / split / mixing ratio / clogged river bed).
- [examples/coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md): drainage of the
  seawater that flooded a lowland in a tsunami or storm surge, and what happens afterwards to the salt water that
  entered the aquifer (comparison of the drainage speed and of how well pumping is continued).
- Worked example of the format: [examples/List_samples/en/list_salt.txt](../../../examples/List_samples/en/list_salt.txt).

## References

[^bear79]: Bear, J. (1979): *Hydraulics of Groundwater*. McGraw-Hill, New York. (sharp-interface approximation and the Ghyben–Herzberg relation)
[^bakker13]: Bakker, M., Schaars, F., Hughes, J. D., Langevin, C. D. and Dausman, A. M. (2013): Documentation of the Seawater Intrusion (SWI2) Package for MODFLOW. *U.S. Geological Survey Techniques and Methods*, 6-A46. (a practical implementation of the two-zone sharp-interface method)
[^strack76]: Strack, O. D. L. (1976): A single-potential solution for regional interface problems in coastal aquifers. *Water Resources Research*, 12(6), 1165–1174. (a steady solution that describes the fresh and salt zones with one discharge potential)
