# Geographic information (&list_geoinfo)

> English mirror of docs/users_guide/geoinfo.md. The Japanese file is the master copy.

[Back to the user's guide index](../users_guide.md)

Settings for the grid, topography, roughness, and the various masks that
form the foundation of a computation. This is the only **mandatory
feature**; it is read via `fn_geoinfo` (default `"-"` = inside the
parameter file).

**Contents**

- [Grid definition](#grid-definition)
- [Topography (ground elevation)](#topography-ground-elevation)
- [Roughness (Manning coefficient)](#roughness-manning-coefficient)
- [Domain mask (restricting the computed area)](#domain-mask-restricting-the-computed-area)
- [Sea mask and channel mask](#sea-mask-and-channel-mask)
- [Drag of building clusters (urban inundation)](#drag-of-building-clusters-urban-inundation)
- [Drag of trees and forests](#drag-of-trees-and-forests)
- [Ponds](#ponds)
- [Soil layer](#soil-layer)
- [Seawall](#seawall)
- [Output and monitoring](#output-and-monitoring)
- [Parameters and the basis of their defaults](#parameters-and-the-basis-of-their-defaults)
- [Tests and examples](#tests-and-examples)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)

The minimal configuration is just the grid definition (tutorial wave
takes this form).

```
&list_geoinfo
  lx = 100.0, ly = 100.0    ! size of the computational domain (m)
  nx = 300, ny = 300        ! number of grid cells
/
```

For real-terrain computations, topography files, roughness, and masks
are added on top of this.

![Geographic input layers compared at matching grid positions](../../figs/geoinfo_layers_en.svg)

**Figure 1:** A schematic of the attributes given to the same 10 × 8 cells. Box P marks the same cell, column 7, row 5
from the top left, in every panel. (a)(b) are ground elevation and roughness; (c) is the domain mask that selects the
cells to compute; (d)(e) are the masks that assign the sea and channel roles; (f)–(h) are buildings, ponds and soil;
and (i) is the sea side of the seawall and the cells that hold its crest. Colours refer to each panel's legend and do
not share a numerical scale. The figure shows where the inputs are, not vertical strata or simulation results.

Fields without a distribution file are initialized uniformly with their defaults: ground elevation `z0 = 0 m`,
roughness `rn0 = 0.015`, building porosity 1 (no buildings), pond capacity 0, the domain mask the whole grid, and the
sea and channel masks 0. Soil depth is handled only when a process that uses it is enabled
([soil section](#soil-layer)).

Align spatial files to the same cell counts, extent, location, resolution
and CRS in preprocessing. Equal matrix dimensions alone do not ensure
matching cells when origins or cell sizes differ. Rows run north to south,
columns west to east ([input/output](io.md), [coordinates](coordinates.md)).

## Grid definition

| Parameter | Default | Meaning |
|---|---|---|
| nx, ny | -- | number of grid cells (mandatory): the columns and rows of a text table ([rules](io.md#rules-for-text-tables)) |
| dx, dy | -- | grid spacing (m) |
| lx, ly | -- | domain size (m) |
| epsg | 0 | EPSG code of the grid's coordinate system ([coordinates chapter](coordinates.md)) |

Without metadata-based completion, specify **nx and either dx or lx** for
x, and **ny and either dy or ly** for y. If both spacing and extent are
given, the code checks `lx = nx × dx` and `ly = ny × dy` and stops on a conflict.
`dx` and `dy` may differ. When you use long cells along a river, lay the long side along the river and keep
the aspect ratio within 4. Use square cells when the river runs obliquely to the grid, or when the domain
includes urban areas, confluences or sharp bends. Give the width (`fn_width`)
of channels one cell wide (for the reasons, see [Advection schemes §4.4.5](advection.md#445-limits-of-the-default-rules)).
With `f_ztype = 1`, a ground-elevation file's bil `.hdr` or GeoTIFF metadata
can fill missing cell counts. Metre-based georeferencing can also fill
`dx, dy`; for a geographic raster, supply the computational `dx, dy` in
metres separately. `epsg` is optional, defaulting to 0 (unknown). A CRS
stored in GeoTIFF is adopted or checked against an explicitly supplied `epsg`.

## Topography (ground elevation)

| Parameter | Default | Meaning |
|---|---|---|
| f_ztype | 0 | 0: fixed value z0, 1: file fn_z |
| z0 | 0 | fixed ground elevation (m) |
| fn_z | "" | ground elevation distribution file |
| mag_z | 1 | multiplier applied to the ground elevation (for sensitivity experiments and unit conversion) |
| f_user_routine | "" | identifier of a user routine that modifies the topography (for idealized experiments; see [Writing user routines](user_routines.md)) |

The elevation of sea-mask cells (fn_sw) is forced to 0 regardless of the
value in the topography file (sea cells are boundary cells whose water
level is expressed through z; the sea-bed bathymetry is not used;
[tide chapter](tide.md)).

## Roughness (Manning coefficient)

| Parameter | Default | Meaning |
|---|---|---|
| f_rntype | 0 | 0: fixed value rn0, 1: file fn_rn |
| rn0 | 0.015 | fixed roughness value |
| fn_rn | "" | roughness distribution file |

Roughness is given directly (a fixed value or a distribution file). To
change the roughness on channel cells only, you do not need to build an
fn_rn distribution -- `rn0_rw` (below) can override it. The model has no
function that converts land-use codes into roughness. To derive a roughness
distribution from land use, map the values in preprocessing (GIS etc.) to
create the file and supply it with `f_rntype = 1`. When ENCflow is driven
through BMI, the roughness field can be overridden during the run (parameter
searches, updates from cumulative discharge or terrain change;
[bmi/README.en.md "Overriding roughness"](../../../bmi/README.en.md#overriding-roughness-calibration-time-varying-roughness)).

**Roughness guides** (Manning n by land use; customary values of the
Japanese inundation-mapping manuals and Chow's tables[^chow59]; calibration
quantities)

| Land use | rn0 | Notes |
|---|---|---|
| Roads, pavement, concrete | 0.015-0.02 | The default 0.015 is a paved surface |
| Channel (sand bed / gravel bed) | 0.025-0.035 / 0.035-0.05 | Via rn0_rw or fn_rn |
| Residential (buildings handled by fn_gv/fn_bb) | 0.02-0.03 | Building drag is expressed through the void ratio |
| Residential (equivalent roughness including buildings) | 0.04-0.07 | Larger for a larger building occupancy |
| Paddy fields | 0.06 | Including the effect of levees between fields |
| Upland fields | 0.05 | |
| Grassland, parks | 0.03-0.05 | |
| Forest | 0.1-0.15 | Includes the trees, the understory and fallen trees. With the [drag of trees and forests](#drag-of-trees-and-forests), use the forest floor value 0.03-0.04 |

**Roughness of cells with a bank slope**: when a river or canal is several cells wide, the velocity in the cells of a
steep bank comes out too high. The friction uses the depth as the hydraulic radius, so the friction of the bank slope is
missing. To look at the velocity near the bank, or at how fast a substance spreads along the flow, multiply the
roughness of the bank cells by $`(P/b)^{2/3}`$ in `fn_rn`. $`P`$ is the length of the bed and the slope within the cell
(the wetted perimeter in the cross-section) and $`b`$ the width of the cell across the flow. The velocity then equals that
of the Manning formula with the hydraulic radius area / $`P`$ (example:
[examples/canal_tracer](../../../examples/canal_tracer/en/README.md)). In a channel with sloping banks, the extra resistance
of the advection term changes with the cell size, so fit the roughness to the discharge again when you change the grid
([advection term](advection.md#445-limits-of-the-default-rules) §4.4.5).

## Domain mask (restricting the computed area)

| Parameter | Default | Meaning |
|---|---|---|
| f_masktype | 0 | 0: compute the whole domain, 1: file fn_mask, 2: auto-generate from the sea mask |
| fn_mask | "" | domain mask file (1: computed, 0: excluded) |

Cells with a domain-mask value of 0 are left out of the computation (outside the domain). Cells in the domain whose
sea mask is 1 become a sea that gives the water level without the flow being solved there
([next section](#sea-mask-and-channel-mask)). The domain mask selects the area to compute; it does not assign the
role of a water-level boundary.

![How the domain mask is formed: the effective masks of f_masktype 0, 1 and 2, and the window and the allocated range](../../figs/geoinfo_mask_en.svg)

**Figure 2:** How the domain mask is formed (schematic). (a)–(c) are the effective masks of the same coast with
different `f_masktype`, coloured by the values of the output X0000 (0: outside the domain, 1: land, 2: sea). (d) shows
the window and the range in which arrays are allocated when a small mask is placed on a large grid.

- `f_masktype = 2` requires `fn_sw`. It takes all land cells and the sea cells that touch land among their eight
  neighbours (diagonals included) into the domain and leaves out the open sea (Figure 2 (c)).
- With `f_masktype = 1` and `fn_sw` together, the sea cells that touch the input mask among their eight neighbours are
  added to the domain (+ in Figure 2 (b)). They serve as an outlet for water leaving the mask; only one cell's width
  is added.
- The values of `fn_mask` are 0 or 1 (other values stop the run at start-up).
- Where the rim of the mask reaches a lateral Neumann edge (`f_bc_* = 3`), the rim is taken to continue straight on outside,
  normal to the edge ([hydraulic laws of structures and boundaries](hydraulics.md#5-edge-boundaries) §5).
- Check the effective mask used in the computation with the output X0000. Its values are those after the
  auto-generation and the added sea cells, so in general they do not coincide with the input `fn_mask`. The
  `number of valid cells` shown on screen counts the land cells in the domain (X0000 = 1).

ENCflow takes the range of rows and columns around the cells in the domain (sea cells included) and their neighbours
(the window), and allocates the arrays of elevation, roughness and so on, and the state variables, only up to two
cells around the window (Figure 2 (d)). Nothing outside the window is stored or computed, so even with a small
catchment on a large grid, the memory and the work of the time loop are set by the size of the window (the mask
arrays cover the whole grid only during start-up). Distribution files are written in the same whole-grid shape as the
input, and outside the window they are filled with the value of `out_fill` (default 0). Cells outside the domain
inside the window keep their internal values (depth 0, elevation as read), and only X0000 always carries the values of
the whole grid ([input/output](io.md#adjusting-directories-and-file-names)).

The legacy STG grid (`f_gridsystem = 1`) cannot use a mask with cells outside the domain (the run stops at start-up;
[ENC grid §9](encgrid.md#9-stg-grid-legacy)).

## Sea mask and channel mask

| Parameter | Default | Meaning |
|---|---|---|
| fn_sw | "" | sea mask (1: sea). Identifies the sea treated as a water-level boundary (see below) |
| fn_rw | "" | channel mask (1: channel cell) |
| depth_rw / fn_depth_rw | 0 / "" | incision depth of channel cells (m) (uniform value / distribution; dug down from the topography) |
| rn0_rw | -1 | fixed roughness of channel cells. A positive value overrides the roughness of channel cells regardless of how roughness is given |

**Flow is not solved in sea-mask cells.** This mask assigns a hydraulic
role, rather than merely identifying the geographical sea. The water level (tide) is given with `fn_tide`; without
`fn_tide` the sea cells have z = 0 and the depth from the [initial conditions](initial.md) becomes the fixed sea
surface as it is ([tide chapter](tide.md)). To propagate waves such as tsunamis inside the domain, represent that sea
with ordinary `sw = 0` cells and set initial water levels and [boundary conditions](boundary.md). Use `fn_seaside` to
identify the sea side of seawalls there ([Seawall](#seawall)). `fn_seaside` does not itself convert flow-solving cells
into sea-mask cells.

The channel mask is a shortcut for representing channels that are not
resolved at the resolution of the topography data, by incising the
terrain and replacing the roughness. The incision (`depth_rw`, `fn_depth_rw`) and the roughness override (`rn0_rw`)
are independent of each other, and both act only on channel cells in the domain. A negative incision depth is treated
as 0. More refined subgrid channels (cross-section shape, channel width, levees) can be introduced step by step via
fn_channel ([channel chapter](channel.md)).

Masks are created in preprocessing. If land-use data is available, the
bundled `utils/lu2mask` can generate a 0/1 raster in which "cells of the
specified land-use codes are 1" (intended for the sea mask and the
seaside mask; see the source header for usage). After generation,
inspect the result visually in GIS etc. and edit it where needed (e.g.
treat a lake without an outflowing river as sea so that it acts as a
drainage target). For the channel mask, generation from land-use codes
that include lakes and floodplains does not give sufficient quality, so
rasterizing river centerlines in GIS is recommended (the reason is in
developer.md Sec. 40).

A rasterized channel line is in places one cell off the valley line of the
elevation data (on the 50–500 m grids of the Chichibu catchment, four tenths of
the channel-mask cells are valley-wall cells off the valley line). In such
cells the channel roughness (`rn0_rw`) and the carving (`depth_rw`) are applied
to the valley wall and not to the valley-line cells where the water actually
flows. The bundled [utils/river_flowline](../../../utils/river_flowline/en/README.md)
moves a channel mask onto the flow lines of the elevation data (the drainage
paths given by the steepest descent among the 8 neighbours). In a computation
that gives the channel a smaller roughness than the slopes, the peak discharge
and its arrival time change with the move (in the 100 m regression case of the
Chichibu catchment the peaks become 2–9 % smaller and 2–22 min later;
[test/chichibu](../../../test/chichibu/en/README.md)).

## Drag of building clusters (urban inundation)

| Parameter | Default | Meaning |
|---|---|---|
| fn_gv | "" | distribution of the building void fraction (fraction not covered by buildings) |
| fn_bb | "" | distribution of the mean building size (m) |
| min_gv / min_bb | 0.001 | lower limit of each (to avoid division by zero) |

Represents the storage reduction and the drag caused by building
clusters in urban areas (numerical constants such as the drag
coefficient are on the &list_sysparam side -- [shallow water flow
chapter](swflow.md)).

The porosity multiplies the storage of the cell, the coefficients of the
pressure and friction terms, and the edge flux (the passage ratio of an edge
is the harmonic mean of the porosities of the two cells; a single porosity
without direction; [ENC grid](encgrid.md) §3 and §5). In uniform flow with a
uniform porosity, a porous cell passes gv times the water of ground without
buildings at the same velocity. It is a representation for coarse grids in
which each building lies inside a cell. When a building is about the size of
a cell, excluding the building cells from the domain mask (making them holes)
can match better. The building drag acts through the product of the drag coefficient
of a single building cd and the correction of the drag coefficient of the
group kk (below 1 for sheltering, above 1 for blockage). They are
calibration quantities that depend on the density and layout of the
buildings, and the defaults can be too small for a dense group of
buildings. Fill fn_bb, the mean building size, with the same representative
size in cells without buildings too. The drag of an edge uses the averages of the
porosity and of the size over the two cells of the edge, so with the representative
size everywhere the drag on an edge at the margin of a building group is the average
of the drags of the two cells (half that of an inner edge). With 0 or missing values
in cells without buildings (they become min_bb), an edge at the margin gets the same
drag as an inner edge; with a large value, almost none. Comparisons with flume
experiments are in "Coarse grids with the buildings as porosity" of
[examples/toce_urban](../../../examples/toce_urban/en/README.md) and in "Coarse grids
that do not resolve the houses" of
[examples/breach_forest](../../../examples/breach_forest/en/README.md) (a group of
houses together with the drag of a forest).
Combined with the landform model (fn_geomorph), the edge discharge of bed load is
multiplied by the same passage ratio as the water, and an exchange of sediment between
the flow and the bed moves the ground of the whole cell, including under the buildings
([sediment](sediment.md) §1).

## Drag of trees and forests

| Parameter | Default | Meaning |
|---|---|---|
| fn_vegdrag1 | "" | distribution of the drag density $`C_D a`$ of layer 1 (1/m; drag coefficient × frontal area per unit volume); giving it enables the feature |
| fn_vegdrag2 / fn_vegdrag3 | "" | $`C_D a`$ of layers 2 and 3 (optional; given in order from the lowest layer) |
| fn_vegtop1 / fn_vegtop2 / fn_vegtop3 | "" | distribution of the height of the top of each layer above the ground (m); the top of the highest layer can be omitted (that layer is then infinitely tall) |
| f_vegsub | 1 | formula when all layers are submerged (1: Baptist et al. 2007, 0: drag up to the vegetation top) |

Represents the drag of groups of trees, such as flood-defence forests, riparian forests in channels and
coastal forests, by the drag density $`C_D a`$ of up to three layers divided by the height above the
ground. A term $`-R(h)\,\lvert V\rvert\,V`$ is added to the velocity equation, and while the water surface is
below the top of the highest layer with drag, $`R = D(h)/(2h)`$, where $`D(h)`$ is the sum over the layers of
$`C_D a`$ times the submerged thickness of the layer. The minimal form is a single trunk layer with its top
omitted.

```
&list_geoinfo
  ...
  fn_vegdrag1 = "vd_trunk.txt"   ! C_D·a of the trunk layer (1/m)
  fn_vegtop1  = "vt_trunk.txt"   ! top of the trunk layer = crown base height (m)
  fn_vegdrag2 = "vd_crown.txt"   ! C_D·a of the crown layer (1/m)
  fn_vegtop2  = "vt_crown.txt"   ! top of the crown layer = tree height (m)
/
```

- How to set the values from the stand data of the trees (stem density, diameter at breast height, crown base
  height, tree height), the conversion from the tree-group permeability coefficient $`K`$
  ($`C_D a = 2g/K^2`$), the difference between the two formulas for submerged vegetation, and typical values are
  in [Choosing the drag of trees and forests](vegetation.md).
- Layer $`k`$ occupies the range from the top of layer $`k-1`$ to the top of layer $`k`$ (the bottom of layer 1 is
  the ground). Layer 2 needs layer 1, and layer 3 needs layer 2. The top of a layer with a layer above it
  (`fn_vegtop<k>`) cannot be omitted.
- When all layers are submerged, the default (`f_vegsub = 1`) uses the formula of Baptist et al. (2007), which
  includes the logarithmic flow above the canopy. `f_vegsub = 0` applies the drag up to the vegetation top over
  the whole depth, the same treatment as Japanese practice in two-dimensional computation (it overestimates the
  resistance more, the deeper the submergence).
- The drag is computed per edge as the average of the resistances of the two cells of the edge at the edge
  depth. An edge at the margin of a forest gets half the resistance of an inner edge.
- It is added independently of the drag of building clusters, and the porosity does not multiply it. The volume
  fraction of the trunks of a forest is 0.001–0.01 and negligible. For dense arrays such as laboratory cylinder
  arrays, give $`1-\phi`$ in `fn_gv` and do not give `fn_bb` (so that no building drag is added;
  [explanation](vegetation.md#7-porosity) §7).
- Set the roughness of cells with the drag of trees and forests to the value of the forest floor (0.03–0.04).
  The "forest" value of the [roughness guide](#roughness-manning-coefficient) includes the resistance of the
  trees in n, and using it together counts the trees twice.
- Values in cells outside the domain are not used. A negative $`C_D a`$ and a wrong order of the layer tops (the
  top of a layer with drag at or below the top of the layer below) stop the computation at its start, with the
  position and the value.
- Trees do not fall, and the resistance does not change during the computation. The loss of trees by scour of the forest
  floor or by the force of the flow is computed when [Trees washed out and overturned](vegloss.md) is enabled. Mixing in the
  shear layer at the forest margin, the reconfiguration of flexible branches and the bed shear inside submerged
  vegetation are not represented (limitations in the [explanation](vegetation.md#11-limitations-and-accuracy)
  §11).
- Not available with the legacy STG grid (`f_gridsystem = 1`); the computation stops at startup.

## Ponds

| Parameter | Default | Meaning |
|---|---|---|
| fn_rscap | "" | distribution of the pond capacity (m) (cells with positive values are ponds; without it the capacity is 0) |

A pond cell holds a storage hrs, up to the capacity rscap, separate from the surface water (Figure 3). It moves surface
water into the storage and keeps it there, and serves e.g. as an intake source for the pumps of
[structures](structure.md).

![Inflow to and outflow from the storage hrs of a pond cell: with spare capacity, when full, and the ways the storage decreases](../../figs/geoinfo_pond_en.svg)

**Figure 3:** Inflow to and outflow from the storage of a pond cell (schematic). (a) With spare capacity the cell takes
in the surface water; (b) once it is full, the surface water flows on as surface water. (c) Only pump intake and
evaporation reduce the storage; it does not return to the surface. The storage is a quantity held apart from the
cell's surface and does not depict the shape below the ground.

- At each step, the cell takes in surface water up to the spare capacity rscap − hrs. If the spare capacity
  suffices, the surface depth of the cell becomes 0; otherwise the cell takes in its spare capacity, becomes full, and
  the rest flows on as surface water. Rain is added to the surface after the intake of the step, so it is taken in at
  the next step.
- The capacity is given as a depth over the area of the cell. In a cell with a [channel width](channel.md)
  (`fn_width`), the pond holds less water, in proportion to the share of the cell that the channel takes up. With a
  10 m grid, rscap = 1 m in a channel cell 2 m wide holds 20 m³, not 100 m³. To place a storage tank in the middle of
  a channel, set the width of that cell to 0 (the whole cell is channel); the capacity is then used as given (example
  [first_flush](../../../examples/first_flush/en/README.md)). In a cell with building porosity (`fn_gv`), the pond
  also holds less water, in proportion to the porosity.
- Only pump intake and evaporation reduce the storage. A pump whose intake cell is a pond draws from hrs. A pump whose
  representative cell is a pond reads hrs with the depth reference (`f_pump_ref = 1`); the water-level reference
  `f_pump_ref = 0` stops the run at start-up. Evaporation draws from hrs what the surface water could not supply; in a
  cell with a channel width, part of the demand of the land outside the channel is also drawn from the pond
  ([evapotranspiration](forcing.md#evapotranspiration-list_evap); [explanation](forcing_models.md#3-potential-evapotranspiration-hamon-and-thornthwaite) §3;
  for differences from earlier versions see [the table](forcing_models.md#8-changes-that-altered-results-for-comparing-with-earlier-versions)).
- When [water quality](wq.md) is computed, the matter of the water taken in goes to a per-cell pond pool and is
  carried with the pump intake (the overflow after the pond is full is not taken in).
- The storage depth is written to `Hrs0001...` with `f_out_hrs = 1`.

What cannot be done:

- The pond's water level, water surface and outlet are not solved. hrs is a bucket up to the capacity and does not
  return to the surface. Without pumps or evaporation, once the pond has taken in its capacity at the start, the flow
  is the same as without the pond (it works as an initial loss).
- A pond does not exchange water with groundwater (no seepage through the pond bottom).
- Culverts, diversions, dams and lakes cannot be placed on pond cells. A paddy cell of the two-way exchange
  (`f_pd_exchange = 1`) or a plot cell of the resolved plots (B) of [paddy-field storage](paddy.md) cannot be a pond
  cell either (each of these stops the run at start-up).
- Ponds are a feature of the ENC grid and cannot be used on the legacy STG grid (the run stops at start-up).

## Soil layer

| Parameter | Default | Meaning |
|---|---|---|
| f_sdtype | 0 | 0: fixed value sd0, 1: file fn_sd |
| sd0 / fn_sd | 0 / "" | soil depth (m) (uniform value / distribution); what happens without it is in the table below |
| sy0 | 0.2 | specific yield (effective porosity) |

The following processes use the soil depth. A distribution with `f_sdtype = 1` is read only when one of `fn_gwflow`,
`fn_geomorph` and `fn_vz` is specified (with none of them, reading is skipped and a message is printed).

| Process that uses it | Without a soil depth |
|---|---|
| Green-Ampt infiltration, lateral flow and the second aquifer of [groundwater](gwflow.md) | 1 m is used as the default and printed |
| The sediment processes and weathering of [landform change](geomorph.md) (not used when linear hillslope creep is the only process) | the run stops at start-up |
| [Vertical unsaturated flow (VZ) runoff](vz.md) | the run stops at start-up; if groundwater has used the 1 m default, VZ uses it |

Landform change is initialized before groundwater, so when you use both, do not rely on the groundwater default; give
a positive `sd0` or `fn_sd`. The soil depth cannot be negative (a negative `sd0` or `fn_sd` value stops the run at
start-up). `sy0` is the specific yield of groundwater, a parameter separate from the sediment porosity
`fluv_porosity`.

## Seawall

| Parameter | Default | Meaning |
|---|---|---|
| fn_seaside | "" | seaside mask (1: sea side; the sea of fn_sw is always the sea side) |
| fn_seawall / seawall0 | "" / -9999 | crest height distribution (given on the land-side cells) / uniform value; only one of the two |
| f_seawall_datum | 2 | crest height datum (1: height above the cell's own ground, 2: absolute elevation) |
| f_seawall_mode | 0 | hydraulic mode (0: overtopping only, 1: flap, 2: forced drainage; see below) |

Seawalls are represented as virtual walls on edges, without widening cells (the coastal application of the
river-levee mechanism, fn_bank). The crest is held by the land-side (protected-side) cell, and a wall stands on the
edges (diagonals included) between that cell and the seaside cells (Figure 4). The sea side is the union of
`fn_seaside` and the sea mask (`sw > 0`), limited to cells in the domain. When `fn_sw` alone fixes the sea side, as in
tide computations, `fn_seaside` can be omitted. When the sea is solved as ordinary cells (`sw = 0`), as for tsunamis,
give the sea side with `fn_seaside`. In Figure 1 (i), orange cells are the land-side cells that hold a crest and blue
cells the river-mouth openings; they do not depict the width of the wall.

![Placing seawalls (uniform value and distribution) and the flow through the wall in each hydraulic mode](../../figs/geoinfo_seawall_en.svg)

**Figure 4:** Placing seawalls and their hydraulic modes (schematic). (a) The uniform value `seawall0` is assigned
automatically to the land cells that touch the sea side among their eight neighbours, and not to channel cells (the
river mouth stays open). (b) If a cell that touches the sea side only at a corner is left out of the distribution
`fn_seawall`, no wall stands on that diagonal edge and sea water enters. (c) Water levels on both sides of the wall
and the direction of flow for each `f_seawall_mode`. Arrows show directions only, not discharges.

How the crest is set:

- The crest is the cell's own ground elevation plus the value with `f_seawall_datum = 1`, and the value itself
  (absolute elevation) with 2. Cells with a value of −900 or less have no crest.
- Channel cells (`rw > 0`) get no wall even when a crest value is given; they are river-mouth openings (the same with
  `seawall0`; the number of opening cells is printed at start-up). Crests on the seaside cells themselves are not used
  either.
- With the distribution `fn_seawall`, also give a crest to land cells that touch seaside cells only at a corner
  (diagonally). The edges of cells without a value get no wall, and water enters inland through the diagonal edges
  (Figure 4 (b)). The uniform value `seawall0` is assigned automatically to the land cells that touch the sea side
  among their eight neighbours, so this is not a concern.
- Giving extra values is harmless. Crests on land cells that do not touch the sea side become no wall, and their
  number is merely printed at start-up. Painting a generous band along the coast also prevents the corner leaks.
- When the domain has no seaside cell at all, or when none of the crests touches the sea side, the run stops at
  start-up (typical of a tsunami run in which `fn_seaside` was forgotten).

Holding the crest on the land-side cell is the opposite of river levees (whose crest is held by the channel cell). In
computations that solve the sea as ordinary cells, as for tsunamis, a static mask cannot tell which side is the water
side (developer.md §17.1).

The hydraulic mode `f_seawall_mode` (Figure 4 (c)) sets the flow on an edge from the water levels on the sea side and
the land side of the wall.

- 0 (overtopping only): while both levels are below the crest, the flow is stopped; when either exceeds the crest,
  water flows in either direction by Homma's overflow formula.
- 1 (flap; land locks and sluice gates): while the land-side level is at or above the sea-side level, the flow is
  computed as without a wall, with only the sea-to-land direction set to 0. When the sea side is higher, the wall is
  closed up to the crest, and once the sea exceeds the crest, water overflows from the sea to the land.
- 2 (forced drainage; an idealization): while both sides are below the crest, water is discharged from the land to
  the sea regardless of the sea level, with the unit-width discharge $`q = (2/3)^{3/2}\sqrt{g}\,h^{3/2}`$ from the
  land-side depth $`h`$ (the form of critical flow falling over a drop). When either side exceeds the crest, it
  overflows as in 0. It is for compatibility and experiments; real pumping stations are represented by the pumps of
  the [structures chapter](structure.md).

Flows along the wall are treated the same as when there is no wall (the land
is not computed). The advection term does not count the cells behind the wall
as momentum donors even when they are wet ([advection schemes](advection.md)
§4.4), and the diagonal openings blocked by the wall are handed back to the
axis directions by the dynamic reassignment (`f_opening_dynamic`; default 3;
[passage-width adjustment](passage_width.md) §4.3). With
`f_opening_dynamic = 0` they are not handed back, and the conveyance of a
narrow flow along the wall drops by nearly 10 % (developer.md §134.9;
[test/wallpond](../../../test/wallpond/en/README.md)).

What cannot be done:

- The crest is fixed at the start of the computation and does not change when the ground moves with landform change.
  Breaching is not handled (for breaching of river levees, see the
  [channel chapter](channel.md#breach-list_channel_breach)).
- The width and slopes of the seawall are not represented. The wall stands on edges and does not reduce the cell
  area.
- Sediment that moves along the bed (bed load, bank erosion, and the longshore and swash-zone transport by waves) does not
  pass the wall even where water flows over the crest, as with the levees of channels
  ([test/wallsed](../../../test/wallsed/en/README.md)). The water that flows over the wall carries only suspended sediment.
  Sand that piles up in front of the wall into a ramp to the crest and passes over it is not represented. The collapse to
  the angle of repose (`f_repose`) and hillslope creep (`f_creep`) look neither at the levees of channels nor at seawalls:
  they move sediment through the wall according to the step of the ground between its two sides.
- The discharge over the seawall is the value of the overflow formula, set only by the water levels on the two sides. Wave
  run-up on the wall, spray and wave overtopping are not represented ([use cases](usecases.md#uc-overtopping)). On coasts
  oblique to the grid axes the length of the wall is counted up to 8 % too long
  ([Channels explained](channel_models.md#length-of-the-wall-and-passage-widths-of-the-edges) §1).
- Even where the water surface stands several metres above the crest, as over a seawall drowned by a tsunami, the flow is
  set by the overflow formula (submerged overflow) and its inertia is not counted. The discharge has a limit so that the
  level difference between the two sides does not reverse in one step.
- A seawall that reaches a lateral Neumann edge (`f_bc_* = 3`) is taken to continue straight on outside, normal to the edge.
  Where a seawall meets the edge obliquely, the overflow in the row at the edge differs from that further inside
  ([boundary conditions](boundary.md#what-it-cannot-do-and-the-limits-of-accuracy)).
- The waves of the [nearshore wave field](wavefield.md#cells-waves-pass-through-and-cells-they-do-not) pass through this wall.
  The wall stops only the flow.
- Seawalls are a feature of the ENC grid and cannot be used on the legacy STG grid (the run stops at start-up).

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section. Geographic information is input, but the result of reading it
can be checked in the following outputs.

**Fields** (rasters in `result/`)

| File | How | Contents |
|---|---|---|
| Z0000 | always | the ground elevation as read (after mag_z, the channel excavation depth_rw and user routines) |
| X0000 | always | effective domain mask (0: outside, 1: land, 2: sea); in general it does not coincide with the input fn_mask ([domain mask](#domain-mask-restricting-the-computed-area)) |
| Sd0001... | automatic (when a model uses the soil thickness) | soil thickness (m) |
| Hrs0001... | f_out_hrs = 1 | storage depth of ponds and of the capture zones of dams and lakes (m) |
| Z0001... | f_out_z = 1 | ground elevation moved by landform change, solidification or bed motion |
| A0000 | automatic (when fn_gv or a channel width is active) | effective area factor gv × f_w (0–1), the factor that converts column quantities to cell averages, volumes and wet area ([Input and output formats](io.md#how-state-variables-are-written)) |

Roughness, building size, the drag of trees and forests, channel mask and seawalls are not written;
check the input files directly in GIS. The void ratio appears in A0000 (as
its product with the channel area fraction).

**Ledgers and log**

- At initialization the "number of valid cells" and every quantity filled
  with a default (marked "(default)") are printed. Check first here that
  the masks do not cut more or less than intended.

**Measurements** (probe and transect columns)

- The header of a probe CSV carries the ground elevation `z` of the
  point, a quick check of the terrain reading.

**Restart**

- Geographic information is re-read at restart (z and sd moved by
  landform change are restored from the state save).

**How to read and check**

- Rows run from north to south, columns from west to east. A wrong
  orientation is obvious when Z0000 is overlaid on the source DEM.
- Check the sea and domain mask boundaries with the value 2 of X0000, and
  the channel excavation as Z0000 − source DEM (the sea is forced to
  elevation 0, so a difference from the source DEM always appears over
  the sea).

## Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default). Most of the geographic information is given data
(topography, masks, distribution files); only the quantities below have
defaults. The basis of soil thickness and specific yield is also in
[Groundwater models](gwflow_models.md) §11.

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| rn0 | 0.015 | fixed roughness | **customary value** Manning n of pavement and concrete[^chow59]; guides by land use in the table above |
| rn0_rw | −1 (no override) | fixed roughness of channel cells | **given** a positive value overrides channel cells only; guides in [Channel models](channel_models.md) §5 |
| mag_z | 1 | multiplier of the ground elevation | **given** for sensitivity runs and unit conversion; normally 1 |
| min_gv / min_bb | 0.001 | floors of the void ratio and building size | **numerical** avoids division by zero |
| sd0 | 0 (1 m when groundwater needs it) | soil thickness | **literature value** thin soil of forested slopes 0.5–1.5 m[^tani97] |
| sy0 | 0.2 | specific yield (effective porosity) | **literature value** effective porosity − initial water content of sandy loam to loam[^rawls83] |
| f_vegsub | 1 | formula when all layers are submerged | **method** the formula of Baptist et al. (2007)[^baptist07] including the flow above the canopy (one of the vegetation formulas of Delft3D). The drag up to the vegetation top (0) overestimates the resistance under deep submergence ([explanation](vegetation.md#6-submerged-vegetation) §6) |
| f_seawall_datum / f_seawall_mode | 2 / 0 | crest datum and hydraulic mode of seawalls | **method** absolute elevation and overtopping only by default (crest heights of the seawall register can be used as they are) |

**Where to look when revising the defaults**

- The standard procedure for roughness is to map the values of the guide
  table onto a land-use map and write a distribution file; calibrate on
  the arrival times and depths of observed inundation.
- Read soil thickness and specific yield from texture and terrain (hints
  in [Groundwater models](gwflow_models.md) §11).

## Tests and examples

- [test/chichibu](../../../test/chichibu/en/README.md): a real-terrain regression case combining elevation, catchment/channel masks and roughness.
- [test/chichibu_icmap](../../../test/chichibu_icmap/en/README.md): a test that, with a catchment mask whose window does not start at the grid origin, the values of a distribution file are read without a shift by the window origin.
- [test/river_flowline](../../../test/river_flowline/en/README.md): a test of the preprocessing (utils/river_flowline) that moves a channel mask onto the flow lines.
- [test/gtif](../../../test/gtif/en/README.md): unit test of reading GeoTIFFs that differ in data type, compression, layout and coordinate system (33 files written by GDAL, QGIS and ArcGIS Pro) and of the write round trip.
- [test/bldgdrag](../../../test/bldgdrag/en/README.md): a test comparing the uniform flow in a channel with building porosity and size (fn_gv, fn_bb) with the balance solution of the momentum equation.
- [test/vegdrag](../../../test/vegdrag/en/README.md): a test comparing the uniform flow in a channel with the drag of trees and forests (fn_vegdrag1–3) with the balance solution of the momentum equation, and the backwater of a forest belt of finite length with the solution of the one-dimensional gradually varied flow equation.
- [test/damwq](../../../test/damwq/en/README.md): a test of the water a pond takes in up to its capacity and of the ledger of its water-quality matter.
- [test/wallpond](../../../test/wallpond/en/README.md): a test that a pond behind a seawall (seawall0) does not change the water level in front of the wall.
- [test/salt](../../../test/salt/en/README.md): in one of the two-layer fresh/salt water tests (D2), a seaside mask (fn_seaside) and a seawall (seawall0) stop a gravity current of salt water.
- [test/stg](../../../test/stg/en/README.md): checks that the legacy STG grid stops at start-up with a mask that has cells outside the domain, with ponds and with seawalls.
- [examples/toce_urban](../../../examples/toce_urban/en/README.md): an example comparing, against a flume experiment of an idealised city, grids with the buildings as holes in the domain mask and coarse grids with the buildings as building porosity and size (fn_gv, fn_bb).
- [examples/breach_forest](../../../examples/breach_forest/en/README.md): an example comparing, against a flume experiment of a levee-breach flood flow and a flood-defence forest, with the forest given as C_D·a (fn_vegdrag1), a grid with the houses as holes in the domain mask and coarse grids with the houses as building porosity and size.
- [examples/coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md): an example in which rain and a storm surge together flood a town behind a sea mask and a uniform seawall (seawall0).
- [examples/tsunami_town](../../../examples/tsunami_town/en/README.md): a tsunami example that auto-generates the domain mask from the sea mask (f_masktype = 2) and represents the buildings by porosity (fn_gv).
- [examples/canal_tracer](../../../examples/canal_tracer/en/README.md): an example that builds the bed from six surveyed sections of a canal and raises the roughness of the bank cells by the length of the slope (fn_rn). The velocity distribution is compared with measurements.
- [examples/missouri_dye](../../../examples/missouri_dye/en/README.md): an example that straightens a gently curving river into coordinates along the river and represents it with cells that are longer along the flow. It is also compared with a grid of square cells that keeps the shape on the map.
- [examples/first_flush](../../../examples/first_flush/en/README.md): an example that uses ponds (fn_rscap) in the channel cells as storage tanks for the first flush of a town, and compares how much less load reaches the river for different volumes and places.
- [examples/teton_dam](../../../examples/teton_dam/en/README.md): an example that makes a ground elevation (fn_z) from 10 m data in which the crests of roads, railways and levees, lost in the cell average, are kept as high ground one cell wide, and compares the flooded area with that on an elevation without the crests.
- Annotated list of all parameters: [examples/List_samples/list_geoinfo.txt](../../../examples/List_samples/en/list_geoinfo.txt)
- Minimal configuration: [tutorials/wave](../../../tutorials/wave/en/README.md) (grid only + a user routine)
- Real terrain: [tutorials/chichibu](../../../tutorials/chichibu/en/README.md)
- For the format and coordinate system of distribution files, see the [input/output](io.md) and [coordinates](coordinates.md) chapters.
- Subgrid channel elements such as channel width and levees are configured on the fn_channel side ([channel chapter](channel.md)).

## What it cannot do, and the limits of accuracy

Details for ponds and seawalls are in "What cannot be done" of their sections. Those that concern the whole chapter are
the following.

- **The grid is one grid of uniform spacing**: the cell size cannot vary from place to place (to solve part of the
  domain more finely, use [nesting](nest.md)). The terrain is one ground elevation per cell; streets, channels and walls
  narrower than a cell are represented by the channel mask, the [sub-grid channel](channel.md), levees and seawalls
  (`fn_bank`, `fn_seawall`) or the porosity of buildings.
- **Roughness is the value given for each cell**: Manning's n does not change with depth, season or the state of the
  vegetation (except when it is overwritten during the run through BMI). Mapping land use to roughness is preprocessing
  outside the model, and the values are quantities calibrated against recorded inundation.
- **Sea-mask cells do not use bathymetry**: their elevation is forced to 0, and they are cells where the water level is
  given without solving the flow. To solve waves travelling through the sea and the effect of the sea bed, treat the sea
  as ordinary cells (`sw = 0`).
- **The channel mask is a simple method**: it only deepens the cells and overrides the roughness, with no cross-section,
  channel width or levees (those are `fn_channel` in [the channel chapter](channel.md)). Where the rasterized channel line
  is offset by one cell from the valley line, the channel roughness and deepening go to the valley side (40 % of the
  channel cells in the Chichibu catchment; moving the mask onto the flow line changes the discharge peak by 2 to 9 % and
  the arrival time by 2 to 22 minutes; [the section above](#sea-mask-and-channel-mask)).
- **Buildings are one porosity without direction**: the difference in how easily water flows along and across the rows of
  buildings is not represented, and the drag coefficients `cd` and `kk` are calibration quantities that depend on the
  density and layout of the buildings. For dense groups of buildings the default drag can be too small, and when the
  buildings are about the size of a cell, making the building cells holes in the domain mask can match better
  ([the section above](#drag-of-building-clusters-urban-inundation)).
- **What has been verified**: the tests check the reading of masks and distribution files (chichibu_icmap, gtif), the stop
  on the legacy STG grid (stg), moving the channel mask onto the flow line (river_flowline), uniform flow in a channel with buildings (bldgdrag), the
  uptake of ponds and the ledger of substances (damwq) and seawalls (wallpond, D2 of salt). The real-terrain
  [test/chichibu](../../../test/chichibu/en/README.md) is a case for regression and grid convergence and is not compared
  with observations. A comparison with a laboratory experiment is in
  [examples/toce_urban](../../../examples/toce_urban/en/README.md) (a grid with buildings as holes, and a coarse grid with
  buildings as porosity); no test or example compares with recorded inundation of a real urban area.

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (tables of Manning's n by land cover)
[^tani97]: Tani, M. (1997): Runoff generation processes estimated from hydrological observations on a steep forested hillslope with a thin soil layer. *J. Hydrol.*, 200, 84–109.
[^rawls83]: Rawls, W. J., Brakensiek, D. L. and Miller, N. (1983): Green-Ampt infiltration parameters from soils data. *J. Hydraul. Eng. ASCE*, 109, 62–70.
[^baptist07]: Baptist, M. J., Babovic, V., Rodríguez Uthurburu, J., Keijzer, M., Uittenbogaard, R. E., Mynett, A. and Verwey, A. (2007): On inducing equations for vegetation resistance. *Journal of Hydraulic Research*, 45(4), 435–450. (Not read in full; the formula was checked against the Delft3D-FLOW manual and Vargas-Luna 2016.)
