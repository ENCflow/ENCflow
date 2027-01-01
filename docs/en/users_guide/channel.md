# Channels (&list_channel / channel_breach)

> English mirror of docs/users_guide/channel.md. The Japanese file is the master copy.

[Back to the user's guide index](../users_guide.md)

Handles the hydraulic structure of channels that cannot be resolved at
the grid spacing -- levees, subgrid channel width, cross-section shape,
and breach. Enabled via `fn_channel`. These are features of the ENC grid;
on the legacy STG grid, writing `fn_channel` stops the run at start-up
([ENC grid §9](encgrid.md#9-stg-grid-legacy)).

**Contents**

- [Just try it (minimal input)](#just-try-it-minimal-input)
- [Levees (virtual walls)](#levees-virtual-walls)
- [Subgrid channel width](#subgrid-channel-width)
- [Making the channel mask and width (coarse grids)](#making-the-channel-mask-and-width-coarse-grids)
- [Cross-section shape (sigma law)](#cross-section-shape-sigma-law)
- [Breach (&list_channel_breach)](#breach-list_channel_breach)
- [Recommended values by pattern](#recommended-values-by-pattern)
- [Start-up messages and stops](#start-up-messages-and-stops)
- [Output and monitoring](#output-and-monitoring)
- [Tests and examples](#tests-and-examples)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)

**Prerequisites and division of roles**: designating channel cells (the
channel mask `fn_rw`), and the cell topography and properties (bed
incision `depth_rw`, channel roughness `rn0_rw`) are settings of the
[geographic information chapter](geoinfo.md). This chapter covers the
**conveyance structure** between cells (levees = virtual walls, channel
width, hydraulic modes). Specifying levees or a channel width requires fn_rw.

![Subgrid channel width, section shape, levee and breach](../../figs/channel_subgrid_en.svg)

**Figure 1:** Overview of the channel features (schematic). (a) The state of a channel cell represents only the
channel part of width W (fn_width) inside the cell. The levee is a virtual wall on the cell side, and water above the
crest spills to the landside cell as Honma weir overtopping ([hydraulics supplement](hydraulics.md) §1). The section
shape σ(h) is the fraction of the water-surface width at depths below the transition depth D. (b) A breach site is a
pair of an adjacent channel cell (ic, jc) and landside cell (il, jl), and it lowers the crest of the normal edge
between them. By default (f_br_diag = 1) the four diagonal edges touching the site (dotted: two from the site's
channel cell to the neighbours of the landside cell, two from the neighbours of the channel cell to the landside
cell) drop to the same effective crest over the half on the side of the site, so the opened length per site becomes a
full cell width. (c) The
effective crest is lowered by the remaining fraction of br_series. The formulation of each mechanism and the basis of
the defaults are in [Channels explained](channel_models.md).

How to read the results (fields, ledgers, measurement columns, restart) is summarized in
[Output and monitoring](#output-and-monitoring) on this page. Each feature section also ends with a short note on just
the outputs that concern it. Whether a setting took effect is best checked first in the start-up messages
([Start-up messages and stops](#start-up-messages-and-stops)).

## Just try it (minimal input)

A channel runs as a "resolved channel" with only the channel mask fn_rw
and the incision depth_rw of the [geographic information](geoinfo.md)
(fn_channel is not needed). The minimal input that adds levees is one
line with a uniform height:

```
&list_channel
  bank0 = 2.0                   ! levee height above the landside cell elevation (m)
/
```

## Levees (virtual walls)

Erects a virtual wall, without widening cells, on the boundary between
channel cells and landside cells. Whatever exceeds the crest spills to
the landside as weir overtopping by the Honma formula.

```
&list_channel
  bank0 = 1.0                   ! uniform levee height (mutually exclusive with fn_bank)
  f_bank_datum = 1              ! datum of the height (table below)
/
```

| Parameter | Default | Meaning |
|---|---|---|
| fn_bank / bank0 | "" / -- | levee height (distribution / uniform value; one or the other. In the distribution, -900 or below means no levee) |
| f_bank_datum | 1 | datum of the height. 0: bed (after incision), 1: landside cell elevation (recommended), 2: absolute elevation |
| f_bank_aggr | 0 | aggregation of the crest for datum=1. 0: mean of the adjacent landside cells (noise suppression), 1: minimum (faithful to overtopping onset), 2: maximum (conservative) |
| f_bank_mode | 0 | hydraulic mode. 0: overtopping only, 1: sluice gate (a shortcut for a check valve), 2: forced drainage (for compatibility and experiments). [Hydraulic mode](#hydraulic-mode-f_bank_mode) |
| bank_cw | 0.35 (Honma) | free-overflow coefficient C of the levee overflow. The submerged-overflow coefficient becomes C × 0.91/0.35 (continuous at the switch). (0, 1]. When omitted, the Honma formula is used as it is. It applies only to the levees of the channel; coastal seawalls and paddy bunds keep the Honma formula. [Overflow coefficient](#overflow-coefficient-bank_cw) |
| f_bank_opening | 1 | opening correction that reallocates the passage width of openings blocked by levee walls to the open channel-channel edges of the same cross-section (corrects the under-conveyance of one-cell channels regardless of orientation; 0 means no correction; [the explanation](channel_models.md) §1) |

### Giving the crest

- The height is given at **channel-cell** positions. Walls stand on all edges between channel cells and landside cells
  (diagonals included), and the crest uses the value of the channel-side cell. Beware that this is the opposite of the
  coastal seawall `fn_seawall`, which is held by the land-side cells ([geographic information chapter](geoinfo.md)).
- With the default f_bank_datum = 1, the crest is "ground + height" of the landside cells among the 8 neighbours of the
  channel cell, combined into one value by f_bank_aggr. Inner channel cells that touch no landside cell get no crest
  (no wall stands there, so this does not affect the conveyance; it does affect the transition depth of the section
  shape; [Transition depth D](#transition-depth-d)).
- **Also give a height to channel cells that touch landside cells only at a corner (diagonally)**. Edges of a channel
  cell without a value (−900 or below) get no wall, and since the ENC grid exchanges water through diagonal links too,
  water leaks to the landside there. The uniform value `bank0` is assigned to every channel cell, so this is not a
  concern.
- Conversely, **giving extra values is harmless**. Values on channel cells not adjacent to the landside are never used
  (no wall is erected), and values on non-channel cells are ignored. Painting a **generous buffer along the channel**
  is therefore the safe side, and it automatically prevents the corner-contact leaks above.
- The effective crest of each edge never falls below the landside ground or the channel bed. An edge whose crest is at
  or below them is not a wall; the ground itself enters the ordinary computation as a step (the ground difference is
  never added to the overflow head; this matters on natural banks in V-shaped valleys and when the crest is given as an
  absolute elevation). The number of cells whose crest is below the bed is shown at start-up.
- `bank0 = 0` still activates the levee. With the default f_bank_datum = 1 / f_bank_aggr = 0 the crest is the mean of
  the adjacent landside cells, so edges toward landside cells lower than the mean get a wall. Omit bank0 for no levee.
- The crest is converted to an absolute elevation at the start of the run and fixed; it does not follow the bed or the
  landside ground when they move by [geomorphic change](geomorph.md). The test for whether a wall stands and the
  effective crest are evaluated with the current ground, so an edge whose bed has aggraded up to the crest is no longer
  a wall (the ground enters the ordinary computation as a step), while the effective crest stays at its fixed value
  when the landside ground lowers.

### River mouth

**The river mouth opens automatically.** No virtual wall is erected on edges between a channel cell and a cell of the
sea mask (fn_sw) (the seawall does not put a crest on channel cells either;
[geographic information chapter](geoinfo.md)). The flow from the river mouth into the sea is set by the water-surface
slope against the level (tide) of the sea cells, so tidal reaches and backwater are represented by giving the sea level
with the [tide](tide.md) or with [stage cells](boundary.md). The old method f_rivermouth_drop
([shallow water flow](swflow.md)), which always makes the river mouth a supercritical drop, cannot be combined with the
tide. On the river-mouth faces where a subgrid-channel-width cell touches a sea cell, the same width cap as on
channel-channel edges applies (treated as a channel of the same width continuing into the sea;
[the explanation](channel_models.md) §2).

### Hydraulic mode (f_bank_mode)

- 0 (default): overtopping only. Impermeable up to the crest in both directions; the excess overtops as a weir.
- 1: sluice gate (a shortcut for a check valve). While the landside level is at or above the channel level, the edge is
  computed as ordinary flow without a levee, at any level relative to the crest, and passes landside → channel only.
  While the channel level is higher, it is impermeable up to the crest and the excess overtops as a channel → landside
  weir. To treat sluice pipes and gates with a section, an invert and a gate, use the culverts of the
  [structures chapter](structure.md).
- 2: forced drainage (for compatibility and experiments). While both levels are at or below the crest, every wall edge
  of the levee drains the landside water at its full depth into the channel with the critical-depth drop flux
  (velocity $`(2/3)^{3/2}\sqrt{g h}`$, where $`h`$ is the landside depth). This does not depend on the channel level, and
  there is no pump-capacity limit. Once either level is above the crest, the edge switches to the two-way weir of mode 0.
  For real pumping stations use the pumps of the [structures chapter](structure.md).

### Overflow coefficient (bank_cw)

Honma's coefficients 0.35 and 0.91 are values for a broad weir overflowed from the front. Where water overflows
sideways along the river (side overflow), as at an overflow levee, and where the crest has a different shape, the
discharge coefficient changes. `bank_cw` lets you check the sensitivity to the coefficient (the default keeps Honma's
values). With the side-weir formula of Subramanya & Awasthy (1972), the coefficient in the Honma form is 0.33–0.38 for
Froude numbers of the river flow of 0.3–0.5 ([hydraulic laws](hydraulics.md) §1). The example
[retention_basin](../../../examples/retention_basin/en/README.md) compares with a run whose overflow-levee coefficient is
20 % smaller.

### Limits of levees

- The weir formula has no inertia. When a levee is deeply submerged (landside ponding far above the crest, a closed
  depression), the flow direction would reverse every other step, so the discharge is capped at the amount that just
  removes the level difference between the two sides in one step. The cap has no effect on ordinary overtopping, where the
  level difference is large. The discharge over a deeply submerged levee is set by this cap and is smaller than the value
  of the weir formula.
- The discharge of the overflow formula is multiplied by the length of the wall carried by each edge. For levees along a
  grid axis and at 45° the discharge per unit length of the wall is the value of the formula; in between it is up to 8 %
  too large ([the explanation](channel_models.md#length-of-the-wall-and-passage-widths-of-the-edges)).
- A levee that reaches a lateral Neumann edge (`f_bc_* = 3`) is taken to continue straight on outside, normal to the edge.
  Where a levee meets the edge obliquely, the overflow in the row at the edge differs from that further inside
  ([boundary conditions](boundary.md#what-it-cannot-do-and-the-limits-of-accuracy)).
- In the cells next to a levee, the flow along the levee does not depend on the water behind the levee, but it depends a little
  on the height of the ground there (at most 4 % of the discharge in a trial on uneven ground;
  [passage-width adjustment](passage_width.md#7-limits-and-known-biases-of-the-adjustment) §7).
- The advection term does not count the cell behind a virtual wall, even when it is wet. When a levee is deeply
  submerged and both banks form one flow, this is an approximation that does not count the lateral momentum exchange
  across the wall (the shear between the channel flow and the landside flow; [the explanation](channel_models.md) §1).
- On channel-width cells the wall stands on the cell side, not where the real levee is
  ([Channel cells have no landside](#channel-cells-have-no-landside)).

**Outputs for this section**: levee heights are not written. Check overtopping with the landward `H0001...` and the Q of
a transect on the landward side ([Output and monitoring](#output-and-monitoring)).

## Subgrid channel width

Represents the conveyance and storage of rivers narrower than the grid
spacing as a subgrid channel of rectangular cross section. Enabled by
specifying `fn_width`.

```
  fn_width = "channel_width.txt"  ! channel width distribution (m; effective on channel cells only.
                                  !   0 or below means no width information = treated as resolved)
```

| Parameter | Default | Meaning |
|---|---|---|
| fn_width | "" | distribution of the channel width (m). Effective on channel cells only; 0 or below means no width information (treated as a resolved channel). Requires the channel mask fn_rw |
| f_channel_advection | 1 | advection term on edges involving channel cells. 1: normal, 0: dropped (for stabilisation under strong width heterogeneity, and to avoid the [extra resistance of a river a few cells wide](#limits-on-coarse-grids); usable only with a levee, and a run without a levee stops at start-up) |

**Key premise of the model**: once the width is active, the depth, water
level, discharge and storage of that cell represent **only the channel
portion of the cell**. The landside portion of the cell is treated as
nonexistent, and the water exchange between the channel and the landside
(overtopping inundation and return flow) takes place **directly with the
adjacent landside cells**. There is no model switching as the river width
crosses the grid spacing, so a single width dataset connects the thin
upstream streams to the large downstream river (formulation, design
rationale and accuracy limits in [the explanation](channel_models.md) §2).

### Channel cells have no landside

In a cell whose width W is narrower than the grid spacing Δ, the part of the cell area that is not channel (1 − W/Δ)
does not exist in the computation, even where it is really landside, a bank or a high-water bed. This is a drawback not
to forget: the smaller W/Δ, the more it affects the hydraulics of the floodplain, in the following ways.

- **The floodplain along the river becomes narrower**: the landside inside channel cells is never flooded and stores no
  water. Along each river the floodplain is narrower by the width of the channel cells minus the river width, which
  changes the flooded area and the flood depth for the same volume of water.
- **Overflowing water goes straight into the next cell**: water from overtopping, bank overflow and breaches enters the
  neighbouring landside cell directly across the face of the channel cell, skipping the strip from the real bank to
  the cell face. Levees (virtual walls) also stand on the cell faces, not where the real levees are. Water returning
  from the landside to the channel does the same.
- **The ground elevation beside the river cannot be represented**: the ground of a channel cell is the river bed; the
  height of natural levees or low back swamps beside the channel can only be represented by the ground elevation of
  the neighbouring cells.
- **Above the banks, a channel cell still stores and conveys only its width W**: when the water rises above the ground
  beside a channel without levees, nothing flows over the high-water bed or the landside inside the channel cell;
  the neighbouring cells carry the flow along the river.
- **Rain falling on a channel cell goes straight into the channel**: the rain on the whole cell gathers in the channel
  (the volume is kept). There is no travel time over the landside beside the river and no ponding there.

![A channel cell has no landside part](../../figs/channel_nolandside_en.svg)

**Figure 2:** A channel cell has no landside part (schematic). (a) In reality, the landside and the high-water bed
inside the cell lie on both sides of the river of width W, and overflow first reaches them. (b) In the computation, a
channel cell is only the channel of width W, and the landside part inside the cell (Δ − W) does not exist. Overflow
enters the neighbouring landside cell directly, the levee wall stands on the cell side, and rain on the whole cell
goes into the channel.

How much it matters: the area lost inside channel cells is, per length of river, roughly "width of the channel cells −
river width". With Δ = 250 m and a river 8 m wide it is 97 % of the area of a channel cell, and the share of a
catchment taken by channel cells is roughly the density of the rivers drawn on the grid × Δ (6 % of the land in the
example catchment_metal). When the aim is the discharge at the catchment outlet, this mostly acts as a small
difference in the storage and travel time along the rivers; when the aim is the extent or depth of flooding beside the
rivers, it acts strongly. Where flooding beside the rivers is itself what you want to see, refine the cells to about
the river width and use resolved channels. When adding up the flooded area or the water on the landside, count without
the channel cells, and read the result knowing that the strip beside the rivers is not in the computation.

For channel masks made from the covered fraction, the balance between the floodplain area and the conveyance of
the channel is in [the next section](#making-the-channel-mask-and-width-coarse-grids).

### Width values and levees

- If no levee is specified, the channel has **no wall (natural banks)**. For embanked rivers specify bank0 / fn_bank
  explicitly (`bank0 = 0` still activates the levee; [Giving the crest](#giving-the-crest)).
- Cells whose width is at least twice the grid spacing give **the same results whatever the width value**, and are treated
  almost like a resolved channel (incision; walls only where a levee is specified). The upstream and downstream end
  cells of a channel hold half the channel length, so their area fraction reaches 1 only at twice the grid spacing. Paint
  reaches you want treated as resolved with a single large value (e.g. 9999). They still differ from a resolved channel
  without a width in how the outlet at an open edge boundary is set and in that they cannot be part of a dam capture
  zone ([the explanation](channel_models.md) §2).
- **Cells of extremely small width**: giving the width from the covered fraction produces cells that the channel edge
  only grazes at a corner (slivers a few metres wide). A channel cell whose width is below 5 % of the width of the cell
  it is compared with counts as outside the domain in the reassignment of openings and the conveyance ratio
  ([the explanation](channel_models.md) §2). In cells so narrow that the area fraction falls to its floor min_gv
  ([geographic information](geoinfo.md); default 0.001), a change of water volume moves the depth a lot and the time
  step becomes short. Leave cells covered less than 5 % out of the channel in preprocessing
  ([Recommended method](#recommended-method-channel-mask-and-channel-width-together)).

### Water exchange with the subsurface

Infiltration and seepage of [groundwater](gwflow.md), inflow, spouting and outfalls of the conduit layer, and pore
water released when [geomorphic change](geomorph.md) erodes the soil layer are exchanged so that the volumes match,
with the subsurface side on the plane of the whole cell and the surface side on the plane of the channel. For example,
with 250 m cells and an 8 m wide river, water seeping out of the ground raises the channel depth by about 31 times its
thickness (releasing only the channel-width fraction of the water to the surface would lose the rest; developer.md
§26.1; differences from earlier versions in §7 of the [supplement](channel_models.md)).

### Applicability and limits of the channel width

- **Applicability**: use it at resolutions where the real channel runs more smoothly than the raster. Applying it to a
  small river that meanders within one cell underestimates the channel length and makes discharge and velocity too
  large. Where the topology of the river network dominates the result, the connectivity ambiguity of the raster
  representation limits the accuracy (refine the cells at suspect locations).
- **Width cells side by side convey more**: the subgrid channel is a treatment that assumes a channel one cell wide,
  like a line; when a river wider than one cell is represented by width cells side by side, they are also linked to the
  downstream cells by diagonal edges and carry more than the river width ([Limits on coarse grids](#limits-on-coarse-grids)).
- **Friction is the wide-channel approximation**: the hydraulic radius of friction is the depth h, and side-wall friction
  is not counted. In narrow channels whose width is only a few times the depth, the velocity comes out large (compared
  with Manning's formula with the hydraulic radius $`R = Wh/(W + 2h)`$ of a rectangular section, about 1.3 times for a
  width 4 times the depth and about 1.13 times for 10 times). When the roughness is fitted to observed stages, this
  difference goes into the roughness.
- With a channel width without levees, do not set the dynamic reassignment of blocked openings (f_opening_dynamic;
  [passage-width adjustment](passage_width.md)) to 0: the velocity of channels narrower than the cell becomes too small.
- f_channel_advection = 0 can be used only with a levee (it diverges in the wall-less width mode, so the run stops at
  start-up).

**Outputs for this section**: `H0001...` on width cells is the depth within the width. Check how the width acts by
whether the transect column `B` (= Q / Hmax / Vmax) is close to the given width ([Output and monitoring](#output-and-monitoring)).

## Making the channel mask and width (coarse grids)

On a catchment-scale coarse grid (channels at most a few cells wide), the channel mask (fn_rw) and the channel width
(fn_width) of the coarse cells are made in preprocessing from channel polygons or a high-resolution channel mask. Even
for the same river, the way they are made changes how much water the channel can carry (its conveyance), which
affects the stage at narrows and confluences. ENCflow only reads the channel mask and width it is given and contains no
tool to make them. This section sums up the methods checked in the examples and guides to their errors (the systematic
comparison is in [examples/coarse_channel](../../../examples/coarse_channel/en/README.md); a worked case of backwater
flooding at a confluence is supplement 1 of
[examples/confluence_backwater](../../../examples/confluence_backwater/en/README.md)).

### Recommended method (channel mask and channel width together)

1. For each coarse cell, find the fraction of its area covered by the channel (the covered fraction f), from the area
   of the channel polygons clipped by the cell or from the number of cells of a high-resolution channel mask.
2. Make every cell with f of 5 % or more a channel cell, and give it the channel width f·Δx. Cells with f close to 1
   are resolved channel cells (a large value such as 9999 will do). The same holds in bends: no hand correction such
   as adding cells at the steps is needed.
3. For a river narrower than one cell, do not use the covered fraction: make the centreline a line of one cell per
   column ([8-connected](connectivity.md)) and give the river width as it is. Laying the centreline segments on cells
   with Bresenham's line drawing or similar makes this mechanical. At a bend of a steep river the level can stay high
   in a line of single cells after a flood; in a trial it was less likely to stay when the channel was made from the
   covered fraction ([limits of the advection term](advection.md#445-limits-of-the-default-rules)).
4. Where a reach runs along a grid axis with its banks inside cells, add up the covered fraction column (or row) by
   column and pack it, from the cell nearest the centreline, into "resolved cells + one cell of the remaining width".
   For example, a river 120 m wide centred on a cell boundary splits by covered fraction into two cells of 60 m + 60 m;
   make this 100 m + 20 m. Partial cells side by side are also linked by diagonal edges and convey more. Check this
   especially where a reach that controls the stage, such as a narrows, a bridge or a weir, lies there.

![Making the channel mask and channel width on a coarse grid](../../figs/channel_coarse_mask_en.svg)

**Figure 3:** The recommended method (schematic). (a) Steps 1 and 2: cells with a covered fraction f of 5 % or more
become the channel mask with the width f·Δ (cells with f close to 1 are resolved channel). (b) Step 3: for a river
narrower than one cell, put the centreline on one cell per column (8-connected) and give the river width as it is.
(c) Step 4: for a river along the grid, repack the covered fraction of 60 m + 60 m into 100 m + 20 m.

Give the channel levees as virtual walls on the channel cells (fn_bank, [Levees](#levees-virtual-walls)). A channel
bounded by virtual walls carries the same flow whatever water (rain, ponding) lies on the landside beside it. Without
walls, with banks represented by the terrain, a thin water film on the banks can reduce the conveyance by about 5 %
(section 6 of coarse_channel).

### When the floodplain area should be kept

The recommended method favours the conveyance of the channel. Channel cells have no landside
([Subgrid channel width](#subgrid-channel-width)), so making every cell covered 5 % or more a channel cell leaves the
floodplain along a river about 0.9 cell narrower (both banks together). Raising the cutoff of the covered fraction gives
the floodplain back, at the price of a thinner channel (oblique rivers; section 7 of coarse_channel).

| Cutoff of the covered fraction | Error in floodplain width (cells) | Conveyance width ÷ river width (1.2 / 2 / 3 / 6 cells wide) | Backwater upstream of a bend |
|---|---:|---|---:|
| 5 % (recommended) | −0.9 | 0.95 / 0.99 / 0.99 / 0.99 | −1.0 to −0.1 cm |
| 15 % | −0.6 to −0.8 | 0.95 / 1.00 / 1.00 / 1.00 | −1.7 to −0.8 cm |
| 30 % | −0.35 to −0.43 | 0.89 / 0.96 / 0.97 / 0.98 | −1.7 to +0.2 cm |
| 50 % or more resolved (simple method) | about 0 | 0.66 / 0.81 / 0.86 / 0.95 | +1.7 to +7.5 cm |

The conveyance is the median; the bends are the difference from the fine grid.

- **When looking at flooding by water leaving the channel (overtopping, bank overflow, backwater flooding), keep the
  cutoff low**: the overflow is sensitive to the channel level, and a 10 % error in conveyance (about 6.5 % in depth)
  tends to matter more than a few per cent of floodplain area.
- **When looking at the floodplain itself, consider raising the cutoff**: pluvial flooding and ponding of rain, the
  extent of flooding with the river level given at boundaries, storage in wide retention areas and the like. On rivers
  2 cells wide or more, 30 % halves the floodplain error and keeps the conveyance at 0.90–1.01 times (on rivers 1.2–1.6
  cells wide it drops to 0.64–1.03 times). To remove the error, resolve the cells covered 50 % or more, but the channel
  level of oblique rivers comes out high. Keeping the covered width at a 50 % cutoff lowers the conveyance further and is
  not recommended.
- **15 % reduces the floodplain error by about 30 % with hardly any change in conveyance**: the extra conveyance of 45°
  rivers grows a little and the backwater of bends comes out about 1 cm smaller.
- With any cutoff, the position of the floodplain along the river (the position of the banks) shifts by up to half a
  cell, and the ground elevation beside the river cannot be represented. Where flooding beside the river is itself the
  aim, refine the cells to about the river width.

### Simple method (channel mask alone)

Make the cells covered 50 % or more channel cells and give no channel width (no fn_width). It is easy to make, but the
conveyance changes greatly in oblique rivers, bends and widths that are not a multiple of the grid spacing. Since the
direction of the error changes from place to place, errors can cancel and seem to fit. Use it only for first rough
estimates, and remake the reaches whose stage you read with the recommended method.

A one-cell-wide channel mask made from the flow lines of the elevation is also this simple method if no channel width is
given. In reaches diagonal to the grid the passage width is 0.71 of the grid spacing, so for a river about as wide as a cell
the flood level comes out too high in many places. In a trial that ran a constant discharge, equivalent to a basin-mean
rainfall of 72 mm/h, through ten reaches of the 100 m grid of Chichibu, the mean difference of the water level from a
fine-grid solution (a grid that follows the line of the river; river width 100 m) was as follows (developer.md §260.9).

| Reach | One-cell-wide channel mask alone | Recommended method |
|---|---:|---:|
| Tributaries (7 reaches) | +0.2 to +0.6 m | −0.3 to 0.0 m |
| Main river, reach with a series of pools | +2.4 m | +0.8 m |
| Main river, flat reach with both banks widely submerged | −0.1 m (highs and lows cancel) | −1.5 m |
| From a large tributary into the lower main river | +1.8 m | −0.1 m |

In the flat reach with both banks widely submerged the recommended method gave too low a level, probably because a river at
45° to the grid carries too much ([limits on coarse grids](#limits-on-coarse-grids)).

At a bend of a one-cell-wide river the level can also stay high after the discharge has gone down
([limits of the advection term](advection.md#445-limits-of-the-default-rules)).

### Guide to the errors

| Situation | Recommended method | Simple method |
|---|---|---|
| Oblique river (11–34°), 1.2 cells wide | 0.84–1.04 | 0.40–0.96 |
| Oblique river, 1.6–3 cells wide | 0.90–1.03 | 0.56–1.03 |
| Oblique river, 6–10 cells wide | 0.98–1.00 | 0.90–1.01 |
| River along a grid axis, 1.2–3 cells wide | 0.76–1.36 (0.97–1.14 when packed by step 4) | 0.62–1.67 |
| River at 45°, 1.2–3 cells wide | 1.01–1.36 | 0.59–1.39 |
| River narrower than one cell | 0.99–1.00 (up to 0.6 cells), 0.88–0.97 (0.8 cells) | The channel mask often breaks |
| Backwater upstream of a bend (2 cells wide, radius 2.5–7.5 times the width) | −1.0 to −0.1 cm from the fine grid | +1.7 to +7.5 cm |
| Main-river stage at a confluence (bend + narrows, steady) | −0.05 m (−0.53 m without step 4) | −0.26 m |
| Water on the landside in backwater flooding | 0.70–0.78 times (0.11–0.29 times without step 4) | 0.30–0.47 times |
| Floodplain width along a river (both banks together) | about 0.9 cell narrower | about no error |

The first six rows are conveyance width ÷ river width. At 1 the river carries what its width should; below 1 the
channel stage comes out high (by Manning's formula, a conveyance width 10 % short makes the depth about 6.5 % deeper).
The ranges are the minimum to maximum over all cases of direction and offset from the grid (Δx = 100 m, uniform flow
3.5 m deep in a straight channel; coarse_channel). The bend row is the difference from the fine grid (Δx = 20 m); the
two rows after it are the difference from and ratio to the fine grid in supplement 1 of confluence_backwater (Δx = 100
m and 20 m; river 200 m wide with a 120 m narrows). The last row is the error in floodplain width due to the landside
inside channel cells (mean of oblique rivers; section 7 of coarse_channel).

### Limits on coarse grids

- **Channel cells have no landside**: the floodplain along the river becomes narrower, and overtopping water skips the
  strip beside the river and enters the next cell ([Channel cells have no landside](#channel-cells-have-no-landside)).
  Even with a raised cutoff, the position of the floodplain shifts by up to half a cell.
- **Rivers along a grid axis and at 45° convey more**: channel cells side by side are linked to the downstream cells by
  diagonal edges as well as by the orthogonal ones (the subgrid channel is a treatment that assumes a channel one cell
  wide, like a line; cells side by side are outside it; section 5 of coarse_channel). Reaches along an axis can be
  corrected by step 4, but no correction has been found for reaches near 45°.
- **Oblique rivers 1–1.5 cells wide keep an error of about 10 %**: the conveyance depends on the shape of the band of
  cells (its waists). Where the stage must be accurate, refine the grid or check against observed stages.
- **A river whose depth changes across the flow, represented by a few cells, has too high a stage**: the computation of
  the water that moves between the bank and the middle adds resistance
  ([Advection schemes](advection.md#445-limits-of-the-default-rules) §4.4.5). For uniform flow in a straight river 4 to 5
  cells wide, the depth is 5–17 % larger with a trapezoid of 1:2 banks and 8–16 % larger with a V shape
  ([test/rivsect](../../../test/rivsect/en/README.md)), and more in a river with a gentle slope that is deep for its width.
  In a trial with a river 92 m wide and about 9 m deep on a 20 m grid (a constant 200 m³/s and 600 m³/s), the stage was
  0.6–1.3 m higher than a one-dimensional backwater computation (the span includes the way in which that computation obtains
  the conveyance). There are two ways to reduce it, and they can be combined. One is the setting that uses the same edge
  depth in both directions between the bank and the middle (f_hcap_upwind = 3 together with f_dry_head_cap = 5;
  [explanation](dry_head_cap.md#42-5-the-same-edge-depth-in-both-directions-on-a-deeply-submerged-slope) §4.2;
  0–0.7 m in the same trial). The other is f_channel_advection = 0, for runs that give a bank crest (fn_bank) (0.1–0.35 m
  at 200 m³/s in the same trial; [Test 7](../../../examples/ea_2d_benchmark/test7/en/README.md#advection-term-in-the-river)
  of the example ea_2d_benchmark). It also removes the slope of the water surface across a bend and the losses at
  confluences and sudden expansions, and makes the discharge of a breach too large ([explanation](channel_models.md) §4).
- **Averaging the bed of a river over coarse cells raises the stage at low discharges**: the deep part becomes shallower
  and the conveyance falls. For the cross-sections of the same river, averaging the bed over every 20 m raised the stage of
  the one-dimensional backwater computation (conveyance as a sum over the depths) as well, by 0.2 m at 200 m³/s and 0.1 m
  at 600 m³/s. Where low stages matter, refine the grid.
- **The amount of backwater flooding changes greatly with small differences of the stage at the confluence**: when the
  overflow is shallow, a stage difference of only 0.1 m at the confluence changes the overflow by 30–40 %. Even with the
  recommended method, the water on the landside was 0.70–0.78 times that of the fine grid (50–60 % of the gap is excess
  overflow over the one-cell crests of the fine grid; compared with a fine grid that caps it, 0.87–0.89 times;
  [Overflow and free overfall](overflow.md) §3.2). Read coarse-grid results as whether flooding occurs and as a guide to
  its amount.
- **The leading edge of a flood is late where channel cells lie side by side**: in a channel made from the occupied
  fraction, the area of the water surface (the storage) is counted wider than in the real river, because the length of
  the channel inside a cell also includes the distance to the channel cell beside it ([explanation](channel_models.md)
  §2). It is 1.3–1.8 times too wide for a river 1.2 cells wide, 1.0–1.3 times for 3 cells and 1.0–1.2 times for 6 cells
  (range over the direction and the position relative to the grid). A wider surface needs more water to rise, so the
  leading edge becomes slower. In a trial with a step of the discharge in a straight river, its speed was 0.64–0.76 times
  (1.2 cells), 0.83–1.05 times (3 cells) and 0.94–1.03 times (6 cells) the theoretical value for the real width (kinematic
  wave). A river narrower than a cell, represented by one row of cells, gives 0.94–1.05 times. Where the arrival time of
  a flood matters, choose a grid on which the river fits into one row of cells, or one on which it is at least 6 cells
  wide. [examples/teton_dam](../../../examples/teton_dam/en/README.md#effect-of-the-settings) shows a case with a real
  flood.
- **Only steady conveyance, the leading edge of a flood in a straight river and the flood at one confluence have been
  checked**: the attenuation of flood waves, meanders, mid-channel bars, reaches of changing width and the connectivity
  of channel networks have not been checked.
- **After changing the method, compare representative reaches by their steady stage**: comparing the steady stage with
  a fine grid or a 1-D computation is the sure way. coarse_channel and coarse_check of confluence_backwater are examples
  of that procedure.

## Cross-section shape (sigma law)

A generalization of the cross-section shape that improves the
reproduction of water level drawdown and recession in the low-water
channel.

```
  p_sect_m = 0.5                ! shape exponent of the section (default 0 = rectangular)
```

A one-parameter cross-section shape with the fraction of the water-surface width at depth h, sigma(h) = (h/D)^m;
m = 0 is the rectangle, 0.5 roughly parabolic and 1 roughly triangular. Sigma does not narrow the conveyance width; it
acts as a cross-sectional area (width × rectangular-equivalent depth v_h) in the flux and the storage. At h ≥ D it
degenerates to the rectangle (equations in [the explanation](channel_models.md) §3).

### Transition depth D

D is not specified directly. For each channel cell it is set in this order.

1. When a levee is active and the crest of the cell is above the bed: crest − bed. With f_bank_datum = 1 this is
   bank0 + landside elevation − bed (bank0 + depth_rw when channel and landside have the same ground level); with
   f_bank_datum = 0 it is bank0.
2. Otherwise, when the incision depth_rw (fn_depth_rw) is positive: depth_rw.
3. With neither: the cell stays rectangular (sigma has no effect).

- With p_sect_m > 0 and neither a levee nor an incision specified, the run stops at start-up.
- With f_bank_datum = 1, inner channel cells that touch no landside cell have no crest. Inside a channel resolved over
  several cells, depth_rw is D, and without depth_rw those cells stay rectangular. Give the D of the inner cells by
  depth_rw.
- Pond cells (fn_rscap of the [geographic information](geoinfo.md)) and the cells of a dam capture zone never use the
  section shape.
- When the bed moves (bedload of [sediment and landform change](geomorph.md), for example), the crest (the levee crest,
  or the initial bed + depth_rw) is fixed and D follows the difference to the bed ([the explanation](channel_models.md) §3).

### Combination with the channel width

The channel width (fn_width) is not required; on cells without a width, sigma is applied to a section of the full cell
width. Enabling sigma alone, without width data, is the simplest configuration. If the width differs from the real one,
the sigma shape absorbs part of the difference at low water, but at high water (h ≥ D) the channel flows and stores as a
rectangle of the given width ([the explanation](channel_models.md) §3).

### Water exchange with other processes

Combined with infiltration and seepage of [groundwater](gwflow.md), the conduit layer, pore water released or taken up
by landform change, melt water of snow and glaciers, evapotranspiration and the like, cells with a section shape
conserve the volume of the water exchanged (moving the depth as it is would keep seeping water on the surface only in
the proportion of the water-surface width and hand the ground less infiltration than was taken from the surface, so
water would be lost; differences from earlier versions in §7 of the [supplement](channel_models.md)). The amount of
infiltration itself is set by the drop of the water level (infiltration over the wetted width). Only the equalization
limit of the exchange with the conduit layer is an approximation linearized with the water-surface width at the current
depth (water is conserved; [explanation](channel_models.md) §3).

### Limits of the section shape

- The shape exponent m is a single value for the whole domain. Mountain streams upstream and the large river downstream
  cannot have different section shapes.
- The hydraulic radius of friction stays the depth h on section-shape cells too. Below D the hydraulic radius of the
  section is about h/(m+1), so at the same depth the uniform-flow velocity is about $`(m+1)^{2/3}`$ times the value with
  the section's hydraulic radius (1.3 times for m = 0.5 and 1.6 times for m = 1), and the stage for the same discharge
  comes out lower (our own estimate). When m and the roughness are fitted to observed low-water stages, this difference
  goes into m and the roughness.
- The fraction of the water-surface width σ has a floor of 0.01 (so that the depth conversion does not become overly
  sensitive in cells that are drying out).

**Outputs for this section**: the section shape shows in the relation between the channel stage E = Z + H and the
transect Q (rating curve). On section-shape cells H is the depth that gives the water level, and the water volume is
set by the rectangular-equivalent depth v_h ([Output and monitoring](#output-and-monitoring)).

## Breach (&list_channel_breach)

Lowers the effective crest of a levee along a time series to represent
a failure (levees must be enabled). How levees breach, and how the ground
around the opening is scoured and covered with sand, is explained in
section 6 of the primer [Bars, meanders, banks and levees](river_banks.md#breach).

```
&list_channel_breach
  f_br_diag = 1                     ! also lower the diagonal edges at the ends of a site, on its side (default)
  f_br_flow = 1                     ! edges breached to the ground flow as edges without a wall and pass sediment (default)
  br_cell(:,1) = 120, 45, 120, 44   ! site 1: channel cell ic,jc and landside cell il,jl
  br_series(:,1,1) = 0.0,  1.0      ! (time min, remaining crest fraction 0-1)
  br_series(:,2,1) = 60.0, 1.0      !   no breach until 60 min
  br_series(:,3,1) = 70.0, 0.2      !   fails to 20% between 60 and 70 min
  br_series(:,4,1) = 90.0, 0.0      !   full failure down to the landside ground at 90 min
/
```

| Parameter | Default | Meaning |
|---|---|---|
| br_cell(:,n) | (required) | channel cell (ic, jc) and landside cell (il, jl) of site n, adjacent within the 8 neighbours |
| br_series(:,k,n) | (required) | (time min, remaining crest fraction 0–1) of site n; linear interpolation, end values held |
| f_br_diag | 1 | 1 also lowers, to the same effective crest, the diagonal edges that carry the two ends of the side of a normal site, over the half on the side of the site (the opened length then equals the breach width). 0 lowers only the site edges |
| f_br_flow | 1 | flow at edges whose crest has come down to the ground (fully breached edges). 1 solves them by the shallow-water equations and caps the discharge at the value of the free-overflow formula; the floor is the present ground, and sediment passes. 0 uses only the weir formula with the input ground as the crest and passes no sediment (for reproducing results of earlier versions). [Flow through a fully breached levee](#flow-through-a-fully-breached-levee) |

### Specifying sites

- A site is "a pair of adjacent channel and landside cells", and the crest of that single boundary edge varies as
  effective crest = landside ground elevation + fraction × (crest − landside ground elevation). The landside ground
  elevation is that of the input ground (`fn_z`); like the crest, it does not change during the run (also when landform
  change moves the ground, and when the run starts from a saved state). Even on a one-cell-wide channel, the left and
  right banks are distinguished by which landside cell is specified.
- Cell coordinates are **1-based** (beware the 0-based numbering of GIS; [coordinates chapter](coordinates.md)).
- Number the sites from 1 without gaps. Reading stops at the first number whose br_cell has no first value, so the
  sites after it are not used (the run does not stop). Up to 100 sites, and up to 200 points in the time series of a
  site.
- The times of br_series are in minutes and must increase strictly (two points with the same time stop the run at
  start-up). The remaining fraction is 0–1.
- The channel cell of a site needs a crest. When the crest is given with fn_bank, put a value at that cell.
- Two diagonally adjacent cells can also be a site (8 neighbours). The coupled diagonal edges of f_br_diag = 1 are
  derived only from normal sites (4 neighbours); a diagonal site lowers only its own edge.

### Breach width and diagonal edges

A failure spanning several cells is specified as multiple sites (the breach width is per edge). With the default
f_br_diag = 1 the diagonal edges at both ends of a site open as well, on the side of the site, and the opened length
equals the breach width. The discharge is 0.96–0.98 times that of a resolved levee (a levee present as DEM elevation;
[prescribed bed motion](bedmotion.md) §5) for breaches 1–5 cells wide (measured under the conditions of the supplement
of [examples/levee_breach](../../../examples/levee_breach/en/README.md), with 10 m cells and 1.5–1.7 m of head). With
f_br_diag = 0, which lowers only the site edges, the diagonal edges stay walls, so one site opens only about 0.4 dx (the
length carried by a normal edge), 0.4 times the discharge of the resolved levee (for comparing with earlier versions see
[changes that altered results](channel_models.md#7-changes-that-altered-results-for-comparing-with-earlier-versions)).

### Flow through a fully breached levee

An edge whose remaining fraction has become 0, with the crest down to the higher of the present grounds on its two sides,
becomes an edge without a wall (default f_br_flow = 1).

- The flow is solved by the shallow-water equations, and the discharge is kept from exceeding the value of the free-overflow
  formula, which is set by the total head on the river side. The same setting serves both for water that falls to the landside and
  for a breach submerged by ponded water.
- In runs with a moving bed ([landform change](geomorph.md)), scour lowers the floor of the breach, and the sediment of the river
  goes out to the landside through the breach.
- While the fraction is above 0, the flow is that of the weir formula over the lowered crest, and no sediment passes. Use this for a
  levee that has failed only in part.

The formula and the comparison with experiments and resolved levees are in [the explanation](channel_models.md) §4.

### Breach of a resolved levee

**When the levee is present as elevation in the DEM (a resolved levee)** there is no virtual wall and this breach cannot
be used. Use the procedure of [prescribed bed motion](bedmotion.md) §5, which lowers the bed of the breach cells along a
time history (both methods are compared in the supplement of
[examples/levee_breach](../../../examples/levee_breach/en/README.md)).

### Limits of breaches

- How the width and depth of the breach grow is a scenario given by br_series; it is not computed from erosion of the
  levee body. In runs with a moving bed, only the floor of a fully breached opening and its surroundings are scoured. The
  sediment of the collapsed levee body is not counted.
- When a levee is breached completely at once, the discharge just after that is too large. In the example
  [breach_flume](../../../examples/breach_flume/en/README.md), a laboratory experiment with a sand levee, only the widening is
  given and the floor is lowered to the base at once, so the discharge just after the opening (60–100 s) was 1.7–1.9 times
  the measurement. Lower the fraction over time.
- With a fixed bed the discharge is 2–4 % smaller than that of a resolved levee (under the conditions of the supplement above).
  Where the landside is about as low as the river bed and enclosed so that water ponds, the largest discharge was 14 % smaller and
  the highest level of the landside 0.29 m lower (a trial compared with a resolved levee).
- In a river whose bed is lower than the landside, the ground under the levee can be scoured and the discharge can grow greatly.
  Runs with a fixed bed do not include this increase. In the example
  [breach_mississippi](../../../examples/breach_mississippi/en/README.md), a breach on the Mississippi River, they gave 0.48 times the
  measured discharge. Moving the bed by sediment transport gave 0.71 times, because the deep part of the computed scour is narrower and
  shorter than surveyed. Also run the ground with an assumed scour, and present the results as a range
  ([the explanation](channel_models.md) §4).
- For levees that run between a grid axis and 45°, the opened length of a breach is a little longer (1.05 to 1.14 times for 1 to 4
  sites at 26.6°; [the explanation](channel_models.md) §4).

**Outputs for this section**: the breach width and depth are not written. Check with the landward transect Q, the
spread of `H0001...` behind the levee and the drop of transect Q downstream in the channel
([Output and monitoring](#output-and-monitoring)).

## Recommended values by pattern

| Type | Configuration | depth_rw (m) | bank0 (m) | rn0_rw | Width / section | Notes |
|---|---|---|---|---|---|---|
| Mountain stream (width < cell) | fn_rw + fn_width + p_sect_m | 0.5-1 | not needed (no wall = natural banks) | 0.04-0.06 | width 2-10 m, m 0.5 | Not for streams meandering within one cell |
| Small / medium river (width 10-50 m, cell 10-25 m) | fn_rw + depth_rw + bank0 | 1-3 | 1-3 (f_bank_datum=1) | 0.03-0.04 | fn_width not needed when width >= cell | Overtopping by the Honma formula |
| Large river (width > 100 m) | resolved channel + levees | 3-6 | 3-8 | 0.025-0.035 | p_sect_m 0.3-0.5 for low-water recession | Floodplain roughness via fn_rn |
| Urban incised channel, concrete flume | fn_rw + depth_rw | 2-4 | none | 0.015-0.025 | - | Sluice gates and pumping stations are [structures](structure.md) |
| Breach scenario | the above + &list_channel_breach | as above | as above | as above | - | br_series ramps to a remaining ratio of 0 over 10-30 min |

Roughness guides are the customary Manning n values (Chow's tables; sources in
[the explanation](channel_models.md) §5): concrete 0.015-0.02, sand-bed low-water
channel 0.025-0.035, gravel bed 0.035-0.05, vegetated floodplain 0.05-0.1.

**When one run spans several channel types, from mountain streams to the
river mouth**, you do not have to pick a single value from the table.
rn0_rw, depth_rw and bank0 are shortcuts that give every channel cell the
same value, so for large-scale runs with mixed types leave rn0_rw
unspecified (negative) and put the per-cell n of the channel cells into
the roughness distribution fn_rn (f_rntype=1) of the
[geographic information](geoinfo.md) (likewise fn_depth_rw and fn_bank
distributions for the incision and the levee height). Painting the
table values reach by reach in GIS preprocessing is the way the policy
"conversions belong to preprocessing" intends.

**Guide for the cross-section shape sigma (p_sect_m)** - sets the
fraction of the water-surface width sigma = (h/D)^m at depths below the
transition depth D.
The larger m, the higher the low-water level and the slower the
recession. D is not a value you specify directly: on cells with an
active levee it is "crest - bed" (about bank0 + depth_rw), and on cells
without a levee depth_rw is D itself ([Transition depth D](#transition-depth-d)). The column "Settings that set D"
gives the combination of depth_rw ([geographic information](geoinfo.md))
and bank0 (this chapter) that realizes that D.

| Channel type | p_sect_m | Settings that set D | Notes |
|---|---|---|---|
| Concrete flume, rectangular section | 0 (default) | - | The conventional rectangle (D is not used) |
| Large compound-section river (low-water channel + floodplain) | 0.3-0.5 | With levees: bank0 + depth_rw of 3-8 m (e.g. bank0 3 + depth_rw 3) | Larger when the low-water channel is narrow relative to the full width |
| Single-section natural channel (gentle sand/gravel bed) | 0.5 | No levee: depth_rw 1-3 m is D itself | Parabolic. Works in the simplest configuration without width data |
| V-shaped mountain stream, steep gorge | 0.7-1 | No levee: depth_rw 0.5-1 m is D itself | Triangular. Combine with fn_width to narrow the thalweg |
| Calibrating low-water levels to observations | sweep 0.3-1 | unchanged | If the computed base-flow level is below the observations, raise m; if it is too high, lower m (raising m makes sigma smaller and raises the level for the same discharge) |

## Start-up messages and stops

### Messages that confirm the settings

At start-up the result of reading the channel settings is shown one line each (in English; N is a number).

| Message | Meaning |
|---|---|
| `geoinfo: levee crest set at N channel cells` | number of channel cells that got a crest. With f_bank_datum = 1, inner channel cells that touch no landside cell are not counted |
| `geoinfo: levee crest below channel bed at N cells` | number of channel cells whose crest is below the bed (their edges are not walls). Check the datum f_bank_datum and the values |
| `geoinfo: channel width set at N channel cells` | number of channel cells given a width |
| `geoinfo: subgrid channel width without levee (natural banks: channel-hillslope exchange by the shallow water equations)` | the run uses a channel width without levees (natural banks) |
| `swflow_enc: bank_cw = C (levee overflow; submerged C')` | the overflow coefficient of the levee (only when bank_cw is given; C' is the submerged-overflow coefficient) |

### Settings that stop at start-up

The following settings show a one-line English message and stop before the computation starts (N is the value given or
the number of the site).

| Message | Cause |
|---|---|
| `sysdep: cannot open …: no such file` | the file named in fn_channel is not found from the current directory |
| `list_channel: failed to read namelist: …` | an error inside &list_channel (the spelling of a variable, type, separators). If `End of file` follows, &list_channel is not in the file |
| `list_channel_breach: failed to read namelist: …` | an error inside &list_channel_breach (a missing &list_channel_breach is not an error) |
| `list_channel: the channel hydraulics model (fn_channel) is not supported with STG (f_gridsystem=1); remove fn_channel to run STG` | fn_channel was written on the legacy STG grid |
| `list_channel: specify only one of fn_bank and bank0` | both a distribution and a uniform value of the levee were written |
| `list_channel: levee (fn_bank / bank0) requires fn_rw (channel mask) in list_geoinfo` | a levee was written without a channel mask |
| `list_channel: f_bank_datum must be 0(channel bed), 1(landside cell elevation) or 2(absolute elevation): N` | f_bank_datum is outside 0–2 |
| `list_channel: f_bank_aggr must be 0(mean), 1(min) or 2(max): N` | f_bank_aggr is outside 0–2 |
| `geoinfo: no valid levee cell although levee (fn_bank / bank0) is specified` | no channel cell can get a crest (fn_bank has no values on channel cells, only −900 or below, etc.) |
| `list_channel: f_bank_mode must be 0(overtopping only), 1(one-way sluice) or 2(forced drainage)` | f_bank_mode is outside 0–2 |
| `list_channel: bank_cw (free-overflow weir coefficient of the levee) must be in (0, 1]: C` | bank_cw is out of range |
| `list_channel: bank_cw needs the levee of the channel (fn_bank or bank0)` | bank_cw was written without a levee |
| `list_channel: f_bank_opening must be 0(none) or 1(reassign to normal edges)` | f_bank_opening is not 0 or 1 |
| `list_channel: fn_width requires fn_rw (channel mask) in list_geoinfo` | a channel width was written without a channel mask |
| `geoinfo: no channel cell with valid width although fn_width is specified` | no channel cell has a positive width |
| `list_channel: f_channel_advection must be 0(drop) or 1(normal)` | f_channel_advection is not 0 or 1 |
| `list_channel: f_channel_advection=0 requires a levee (fn_bank / bank0); it is not supported in the wall-less width mode (diverges) - remove it or set 1` | f_channel_advection = 0 was written in a run without levees |
| `list_channel: p_sect_m must be >= 0` | p_sect_m is negative |
| `list_channel: p_sect_m > 0 requires a transition depth source (levee crest via fn_bank/bank0, or incision depth via depth_rw/fn_depth_rw)` | neither a levee nor an incision sets the transition depth of the section shape |
| `list_channel_breach: br_cell is not specified` | br_cell(:,1) is missing |
| `list_channel_breach: breach requires a levee (fn_bank / bank0)` | a breach was written without a levee |
| `list_channel_breach: f_br_diag must be 0 or 1: N` | f_br_diag is not 0 or 1 |
| `list_channel_breach: f_br_flow must be 0 (weir formula over the initial ground) or 1 (shallow-water flow capped by the free overflow): N` | f_br_flow is not 0 or 1 |
| `list_channel_breach: cell coordinates of site N are outside the domain` | cell coordinates outside 1–nx, 1–ny |
| `list_channel_breach: cell pair of site N is not adjacent within the 8 neighbors` | the two cells are not adjacent within the 8 neighbours |
| `list_channel_breach: (ic,jc) of site N is not a channel cell` | (ic, jc) is not a channel cell (including outside the domain and the sea mask) |
| `list_channel_breach: (il,jl) of site N is not a landside (non-channel) cell` | (il, jl) is not a landside cell (a channel cell, outside the domain or the sea mask) |
| `list_channel_breach: br_series of site N is missing` | the br_series of the site is missing |
| `list_channel_breach: breach fraction of site N must be in [0, 1]` | a remaining fraction is outside 0–1 |
| `list_channel_breach: br_series times of site N must be strictly increasing` | the times do not increase (including two points with the same time) |
| `list_channel_breach: channel cell of site N has no levee crest (zbank is invalid there)` | the channel cell of the site has no crest (no fn_bank value, or −900 or below) |

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section.

**Fields** (rasters in `result/`)

| File | How | Contents |
|---|---|---|
| H0001... / E0001... | f_out_h / f_out_e | on channel cells H is the depth within the channel width (pore-area basis; on section-shape cells, the depth that gives the water level); inundation of the protected land is the H on the far side of the levee |
| Q0001... / Qd0001... | f_out_qq / f_out_qd | unit-width discharge and direction; on width cells Q (and its components m, n) is the channel discharge spread over the cell width, and only the velocities V, u, v are in-channel values |
| Z0001... / Sd0001... | f_out_z / automatic | on width cells the elevation and soil depth of the channel bed; bed-change volume = ΔZ × f_w × A |
| A0000 | automatic (with a channel width or fn_gv) | effective area factor gv × f_w, the factor that converts H and the like to cell averages, volumes and wet area ([Input and output formats](io.md#how-state-variables-are-written)) |
| X0000 | always | domain mask; the channel mask fn_rw is not written (check the input) |

Levee height, channel width, section shape and breach progress are not
written as fields.

**Ledgers and log**

- No ledger for channels, levees or breaches. Water entering the protected
  land by overtopping or breaching does not change S in Log.txt (a move
  inside the domain).

**Measurements** (probe and transect columns)

- The Q of a [transect](record.md) across the channel is the channel
  discharge. The `B` column (= Q / Hmax / Vmax) is a guide to the flow
  width and approaches the given width on subgrid-width cells. A transect
  on the landward side gives the overtopping or breach discharge.

**Restart**

- Width, section shape and the levee crest are re-read as geographic information. The breach progress is derived again
  from the time series at the restart time.
- The crest, the elevation to which a breach lowers the crest and the datum of the depth of the section shape are set again
  from the input (`fn_z` and the settings of the levee and the incision), not from the ground at the time of the save. The floor
  of a fully breached edge is the saved ground. A run saved and restarted
  after the ground has moved agrees with the uninterrupted run. Also in a run that uses a saved state as its initial
  condition (`f_state_restore = 2`) the datum is the input ground, not the inherited ground
  ([Suspend and restart](restart.md#using-as-an-initial-condition-f_state_restore--2)).

**How to read and check**

- Overtopping / breach check: the difference of transect Q upstream and
  downstream in the channel = discharge into the protected land = the Q
  of the landward transect.
- Read river stages on channel cells as E = Z + H. On width cells H is
  the depth inside the channel; for cell-average depth, volume or wet area
  multiply by A0000 (H × A0000, H × A0000 × A, Σ A0000 × A).
- On section-shape cells H is the depth that gives the water level, and
  the water volume is set by the rectangular-equivalent depth v_h. The cell
  volume is v_h × A0000 × A; H × A0000 × A overstates it by a factor of
  (m+1)(D/H)^m while the depth is below D (derived quantities such as
  concentration are converted to v_h inside the model).
- On width cells Q, m and n are the channel discharge spread over the cell
  width, and V, u and v are the velocities inside the channel. Q ≈ H × V
  does not hold on width or section-shape cells.
- On channel cells narrower than the cell, run statistics such as H9999
  are also in-channel values painted over the whole cell; separate them
  with the channel mask for inundation hazard maps.

## Tests and examples

- [test/bendloss](../../../test/bendloss/en/README.md): in a one-cell-wide channel, compares the depth under lateral inflow with the theory of spatially varied flow (judged) and the artificial loss at 90° bends with a straight channel (displayed). Uniform flow in subgrid-width and diagonal channels and with the opening correction are experiments outside Run.sh, with no judgement.
- [test/chichibu](../../../test/chichibu/en/README.md): real-terrain examples comparing channel masks, roughness, width and levee settings through flood-wave behaviour.
- [test/wallpond](../../../test/wallpond/en/README.md): with a still pond behind the virtual walls of straight and 45° channels, the level in front of the walls agrees with the runs whose landside behind the walls is dry and with a resolved levee (the advection term does not count the cells behind the wall).
- [test/wallflow](../../../test/wallflow/en/README.md): over levees, seawalls and paddy ridges that differ in direction and width of the river, and through breaches (f_br_flow = 0), the overflow equals the value of the overflow formula per unit length of the wall, and so does the velocity in the cells next to the wall. No water leaks over the levees of rivers joined only at corners. Runs with breaches and with a section shape, saved and restarted on the way, agree with the uninterrupted runs.
- [test/breachflow](../../../test/breachflow/en/README.md): through a levee breached to the ground, falling flow agrees with the free-overflow formula and submerged flow with the energy equation of a step, and the bed of a channel crossed by a fully breached levee becomes the same as that of a channel without a levee.
- [test/sliver](../../../test/sliver/en/README.md): adding channel cells 0.01 m wide to a 45° one-cell channel and an axis-aligned two-cell channel leaves the channel level unchanged (cells of extremely small width count as outside the domain in the reassignment of openings and the conveyance ratio).
- [test/bankhalo](../../../test/bankhalo/en/README.md): in a closed box with a levee-lined channel, the levels of both banks become equal over a deeply submerged levee, and the result agrees with one rank even when an MPI band boundary crosses the channel.
- [test/gwwidth](../../../test/gwwidth/en/README.md): on channel-width cells, the volume exchanged between the subsurface and the surface is conserved and matches the rain total and a control without a channel width.
- [test/gwsect](../../../test/gwsect/en/README.md): on section-shape cells, the volume exchanged with groundwater, the conduit layer, snowmelt and evapotranspiration is conserved and matches the rain total.
- [test/crossing](../../../test/crossing/en/README.md): a grade-separated crossing of rivers with levees (bank0) joined by a culvert; checks the depth at the crossing, the discharge law and conservation of water.
- [test/stg](../../../test/stg/en/README.md): on the legacy STG grid, writing ENC settings such as fn_channel stops the run at start-up.
- [examples/coarse_channel](../../../examples/coarse_channel/en/README.md): ways of making the channel mask and channel width that represent a river on a coarse grid, compared over river width, direction to the grid, bends, connectivity of the channel mask and water beside the channel (the basis of [making the channel mask and width](#making-the-channel-mask-and-width-coarse-grids)).
- Supplement 1 of [examples/confluence_backwater](../../../examples/confluence_backwater/en/README.md): backwater flooding at a confluence computed on a coarse grid (Δx = 100 m), with three ways of making the channel mask (simple, covered fraction as is, corrected) compared with the fine grid.
- [examples/ea_2d_benchmark/test7](../../../examples/ea_2d_benchmark/test7/en/README.md): 42 cross-sections of a real river (about 19 km of the River Severn) and the lines of its banks and embankments, turned into the channel mask, the channel width, the bed elevation and the bank crest of a 20 m grid; the levels and speeds in the river and on its floodplains are compared with the range of the results of six models (not with observations).
- The supplement of [examples/benchmark/v-shaped](../../../examples/benchmark/v-shaped/en/README.md): a 20 m wide channel on a 40 m grid, with and without the channel mask and the sub-grid channel width (fn_width), compared with the kinematic-wave theory in the outlet discharge and the channel depth (an example of the rise and the depth approaching the theory on a grid coarser than the channel).
- [examples/retention_basin](../../../examples/retention_basin/en/README.md): river water is let into the same storage area through a natural levee, the gap of a kasumi levee or an overflow levee (three crest heights), given by the distribution of the levee crest, and the downstream peaks of five floods are compared. It also shows the sensitivity to the overflow coefficient `bank_cw` and the difference from a simple storage calculation that uses the water level without the basin.
- [examples/first_flush](../../../examples/first_flush/en/README.md): a town on a 10 m grid, where the ditches of the streets (1.0 m wide) and back streets (0.6 m) and the trunk channel (1.5–3.0 m) are represented by the cut depth and the sub-grid channel width (fn_width) and carry the water of roofs, pavement and roads to the river.
- The supplement of [examples/levee_breach](../../../examples/levee_breach/en/README.md): breaches of virtual walls (&list_channel_breach) and of a levee in the DEM ([prescribed bed motion](bedmotion.md)) compared by the discharge of breaches 1–5 cells wide (the basis of f_br_diag).
- [examples/breach_flume](../../../examples/breach_flume/en/README.md): a laboratory experiment in which a sand levee along a channel fails by overtopping; compares the discharge through the breach, the water level of the channel and the scour of the floor with the measurements, for a virtual wall and a resolved levee.
- [examples/breach_mississippi](../../../examples/breach_mississippi/en/README.md): the breach of a large river whose bed is lower than the land (Mississippi River, 1993); compares the discharge through the breach, for a virtual wall and a resolved levee, and the scour around it with field measurements by the USGS.
- [examples/teton_dam](../../../examples/teton_dam/en/README.md): the rivers and the canyon floor that the flood from a dam failure runs down are represented by channel cells. Compares the arrival of the leading edge on a 200 m grid, where the river fits into one row of cells, and on a 100 m grid, where the cells lie side by side.
- Format samples: [examples/List_samples/list_channel.txt](../../../examples/List_samples/en/list_channel.txt)
- Seawalls (fn_seawall) are the coastal application of the same
  virtual-wall mechanism, configured in the [geographic information
  chapter](geoinfo.md).
- To treat sluice pipes and sluice gates rigorously as conduits
  (section, invert elevation, gate), use the culverts of the
  [structures chapter](structure.md) (the check valve of f_bank_mode=1
  is the shortcut).

## What it cannot do, and the limits of accuracy

The limits of each feature are in the sections' [limits of levees](#limits-of-levees),
[applicability and limits of the channel width](#applicability-and-limits-of-the-channel-width),
[limits on coarse grids](#limits-on-coarse-grids), [limits of the section shape](#limits-of-the-section-shape) and
[limits of breaches](#limits-of-breaches), and in "Accuracy limits" of
[the channel explanation](channel_models.md#2-subgrid-channel-width) §2. Those that concern the whole chapter are the
following.

- **Channel cells have no landside**: a cell given a width represents only the channel part, and the landside, banks
  and floodplain inside the cell are not in the computation. The floodplain along the river becomes narrower, and water
  that spills skips the strip along the river and enters the neighbouring cell (with 250 m cells and an 8 m wide river,
  97 % of the area of the channel cells; [channel cells have no landside](#channel-cells-have-no-landside)).
- **The connections of the channel network are set by adjacency on the raster**: confluences and bifurcations, and the
  separation of channels that run close or in parallel, cannot be specified, and unintended connections or breaks can
  occur. A river that meanders within one cell gets a channel too short, so discharge and velocity come out too large;
  a river wider than one cell represented by width cells side by side carries more than its width (up to 20 %).
- **The cross-section is a sigma law with one exponent**: compound sections that separate the low-water channel and the
  floodplain are not represented, and the shape exponent `p_sect_m` is one value for the domain.
- **Levees are walls on edges, and breaches are given**: the width and slopes of levees and seepage inside the levee
  body are not represented, and failure by seepage (piping, sliding) is not computed ([use cases](usecases.md#uc-piping)).
  A breach gives the remaining fraction of the crest in time; the growth of the breach is not derived from erosion by
  overtopping ([limits of breaches](#limits-of-breaches)). The discharge over levees that run obliquely to the grid is up to 8 %
  too large ([limits of levees](#limits-of-levees)).
- **What has been verified**: the tests check uniform flow in straight, bent and diagonal channels and with subgrid width
  (bendloss), a pond beyond a wall (wallpond), the overflow of levees and restarts with breaches and section shapes
  (wallflow), the flow through a fully breached levee (breachflow), cells of extremely narrow width (sliver) and the exchange
  of water in cells with a cross-section shape (gwsect). The examples coarse_channel and confluence_backwater compare the ways of making channels on coarse grids with
  fine grids, and only steady conveyance and a flood at one confluence have been checked. For breaches, the
  example levee_breach compares with a computation of a resolved levee, and the example breach_flume with the measurements of a
  laboratory experiment with sand levees. The discharge has also been compared with the measurement of a full-scale experiment
  (a trial; [the explanation](channel_models.md) §4). For real rivers, the example
  [breach_mississippi](../../../examples/breach_mississippi/en/README.md) compares the discharge through the breach of a large river with field
  measurements, and the example [teton_dam](../../../examples/teton_dam/en/README.md) compares the high-water marks and the discharge of the flood
  from a dam failure with the field records. No test or example compares with the observed water levels or discharges of ordinary river floods,
  without a breach or a dam failure.

## References

The sources of the models, formulas and default values used in this chapter are collected in the references of [Channels explained](channel_models.md#references) and [Hydraulics of structures and boundaries](hydraulics.md#references).
