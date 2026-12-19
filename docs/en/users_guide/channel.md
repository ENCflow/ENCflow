# Channels (&list_channel / channel_breach)

> English mirror of docs/users_guide/channel.md. The Japanese file is the master copy.

[Back to the user's guide index](../users_guide.md)

Handles the hydraulic structure of channels that cannot be resolved at
the cell size -- levees, subgrid channel width, cross-section shape,
and breach. Enabled via `fn_channel`.

**Contents**

- [Just try it (minimal input)](#just-try-it-minimal-input)
- [Levees (virtual walls)](#levees-virtual-walls)
- [Subgrid channel width](#subgrid-channel-width)
- [Making the channel mask and width (coarse grids)](#making-the-channel-mask-and-width-coarse-grids)
- [Cross-section shape (sigma law)](#cross-section-shape-sigma-law)
- [Breach (&list_channel_breach)](#breach-list_channel_breach)
- [Recommended values by pattern](#recommended-values-by-pattern)
- [Output and monitoring](#output-and-monitoring)
- [Tests and examples](#tests-and-examples)

**Prerequisites and division of roles**: designating channel cells (the
channel mask `fn_rw`), and the cell topography and properties (bed
incision `depth_rw`, channel roughness `rn0_rw`) are settings of the
[geographic information chapter](geoinfo.md). This chapter covers the
**conveyance structure** between cells (levees = virtual walls, channel
width, hydraulic modes). Specifying levees requires fn_rw.

![Subgrid channel width, section shape, levee and breach](../../figs/channel_subgrid_en.svg)

**Figure 1:** Overview of the channel features (schematic). (a) The state of a channel cell represents only the
channel part of width W (fn_width) inside the cell. The levee is a virtual wall on the cell side, and water above the
crest spills to the landside cell as Honma weir overtopping ([hydraulics supplement](hydraulics.md) §1). The section
shape σ(h) is the fraction of the water-surface width at depths below the transition depth D. (b) A breach site is a
pair of an adjacent channel cell (ic, jc) and landside cell (il, jl), and it lowers the crest of the normal edge
between them. By default (f_br_diag = 1) the four diagonal edges touching the site (dotted: two from the site's
channel cell to the neighbours of the landside cell, two from the neighbours of the channel cell to the landside
cell) drop to the same effective crest, so the passage width per breached cell becomes a full cell width. (c) The
effective crest is lowered by the remaining fraction of br_series. The formulation of each mechanism and the basis of
the defaults are in [Channels explained](channel_models.md).

How to read the results (fields, ledgers, measurement columns, restart) is summarized in [Output and monitoring](#output-and-monitoring) on this page. Each feature section also ends with a short note on just the outputs that concern it.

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

Notes when giving the height with a distribution file `fn_bank`:

- The height is given at **channel-cell** positions (wall edges are
  erected on all edges — **including diagonals** — between channel
  cells and landside cells, and the crest uses the channel-side cell's
  value). Beware that this is the opposite of the coastal seawall
  `fn_seawall`, which is held by the land-side cells
  ([geographic information chapter](geoinfo.md)).
  The effective crest of each edge never falls below the landside
  ground or the channel bed (where the crest is at or below them, the ground itself
  is the wall, so the ground difference is never added to the overflow
  head; this matters on natural banks in V-shaped valleys and when the
  crest is given as an absolute elevation).
- **Also give a height to channel cells that touch landside cells only
  at a corner (diagonally)**. Edges of a channel cell without a value
  (−900 or below) get no wall, and since the ENC grid exchanges water
  through diagonal links too, water leaks to the landside there. The
  uniform value `bank0` is assigned to every channel cell, so this is
  not a concern.
- Conversely, **giving extra values is harmless**. Values on channel
  cells not adjacent to the landside are never used (no wall is
  erected), and values on non-channel cells are ignored. Painting a
  **generous buffer along the channel** is therefore the safe side,
  and it automatically prevents the corner-contact leaks above.
- **The river mouth opens automatically.** No virtual wall is erected on
  edges between a channel cell and a cell of the sea mask (fn_sw) (the
  seawall does not put a crest on channel cells either;
  [geographic information chapter](geoinfo.md)). The flow from the river
  mouth into the sea is set by the water-surface slope against the level
  (tide) of the sea cells, so tidal reaches and backwater are represented
  by giving the sea level with the [tide](tide.md) or with
  [stage cells](boundary.md). The old method f_rivermouth_drop
  ([shallow water flow](swflow.md)), which always makes the river mouth a
  supercritical drop, cannot be combined with the tide. On the river-mouth
  faces where a subgrid-channel-width cell touches a sea cell, the same
  width cap as on channel-channel edges applies (treated as a channel of
  the same width continuing into the sea; [the explanation](channel_models.md) §2).
- The crest is converted to an absolute elevation at the start of the run
  and fixed; it does not follow the bed or the landside ground when they
  move by [geomorphic change](geomorph.md). The test for whether a wall
  stands and the effective crest are evaluated with the current ground,
  so an edge whose bed has aggraded up to the crest is no longer a wall
  (the ground enters the ordinary computation as a step), while the
  effective crest stays at its fixed value when the landside ground
  lowers.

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
| f_bank_mode | 0 | hydraulic mode. 0: overtopping only (impermeable up to the crest in both directions), 1: sluice gate (check valve; while the landside level is at or above the channel level, the edge is computed as ordinary flow without a levee, at any level relative to the crest, and passes landside -> channel only; while the channel level is higher, the edge is impermeable up to the crest and the excess overtops as a channel -> landside weir), 2: forced drainage (for compatibility and experiments; for real-world pumping stations use the pumps of the [structures chapter](structure.md)) |
| bank_cw | 0.35 (Honma) | free-overflow coefficient C of the levee overflow. The submerged-overflow coefficient becomes C × 0.91/0.35 (continuous at the switch). (0, 1]. When omitted, the Honma formula stays and the discharge is bit-identical to before. It applies only to the levees of the channel; coastal seawalls and paddy bunds keep the Honma formula |
| f_bank_opening | 1 | opening correction that reallocates the passage width of openings blocked by levee walls to the open channel-channel edges of the same cross-section (corrects the under-conveyance of one-cell channels regardless of orientation; 0 is for comparison with the old behavior; [the explanation](channel_models.md) §1) |

**Overflow coefficient (bank_cw)**: Honma's coefficients 0.35 and 0.91 are values for a broad weir overflowed from
the front. Where water overflows sideways along the river (side overflow), as at an overflow levee, and where the crest
has a different shape, the discharge coefficient changes. `bank_cw` lets you check the sensitivity to the coefficient
(the default keeps Honma's values). With the side-weir formula of Subramanya & Awasthy (1972), the coefficient in the
Honma form is 0.33–0.38 for Froude numbers of the river flow of 0.3–0.5 ([hydraulic laws](hydraulics.md) §1). The
example [retention_basin](../../../examples/retention_basin/en/README.md) compares with a run whose overflow-levee
coefficient is 20 % smaller.

**Outputs for this section**: levee heights are not written. Check overtopping with the landward `H0001...` and the Q of a transect on the landward side ([Output and monitoring](#output-and-monitoring)).

## Subgrid channel width

Represents the conveyance and storage of rivers narrower than the cell
size as a subgrid channel of rectangular cross section. Enabled by
specifying `fn_width`.

**Key premise of the model**: once the width is active, the depth, water
level, discharge and storage of that cell represent **only the channel
portion of the cell**. The landside portion of the cell is treated as
nonexistent, and the water exchange between the channel and the landside
(overtopping inundation and return flow) takes place **directly with the
adjacent landside cells**. There is no model switching as the river width
crosses the cell size, so a single width dataset connects the thin
upstream streams to the large downstream river (formulation, design
rationale and accuracy limits in [the explanation](channel_models.md) §2).

**A drawback not to forget: channel cells have no landside.** In a cell whose width W is narrower than the cell size
Δ, the part of the cell area that is not channel (1 − W/Δ) does not exist in the computation, even where it is
really landside, a bank or a high-water bed. The smaller W/Δ, the more this affects the hydraulics of the floodplain,
in the following ways.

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

```
  fn_width = "channel_width.txt"  ! channel width distribution (m; effective on channel cells only.
                                  !   0 or below means no width information = treated as resolved)
```

- If no levee is specified, the channel has **no wall (natural banks)**.
  For embanked rivers specify bank0 / fn_bank explicitly. `bank0 = 0`
  still activates the levee (with the default f_bank_datum = 1 /
  f_bank_aggr = 0 the crest is the mean of the adjacent landside cells, so
  edges toward lower landside cells get a wall). Omit bank0 for no levee.
- Cells whose width is at least twice the cell size give **the same
  results whatever the width value**, and are treated almost like a
  resolved channel (incision; walls only where a levee is specified). The
  upstream and downstream end cells of a channel hold half the channel
  length, so their area fraction reaches 1 only at twice the cell size.
  Paint reaches you want treated as resolved with a single large value
  (e.g. 9999). They still differ from a resolved channel without a width
  in how the outlet at an open edge boundary is set and in that they
  cannot be part of a dam capture zone ([the explanation](channel_models.md) §2).
- **Applicability**: use it at resolutions where the real channel runs
  more smoothly than the raster. Applying it to a small river that
  meanders within one cell underestimates the channel length and makes
  discharge and velocity too large. Where the topology of the river
  network dominates the result, the connectivity ambiguity of the raster
  representation limits the accuracy (refine the cells at suspect
  locations).
- **Water exchange with the subsurface**: infiltration and seepage of
  [groundwater](gwflow.md), inflow, spouting and outfalls of the conduit
  layer, and pore water released when [geomorphic change](geomorph.md)
  erodes the soil layer are exchanged so that the volumes match, with the
  subsurface side on the plane of the whole cell and the surface side on
  the plane of the channel. For example, with 250 m cells and an 8 m wide
  river, water seeping out of the ground raises the channel depth by about
  31 times its thickness (releasing only the channel-width fraction of the
  water to the surface would lose the rest; developer.md §26.1; differences
  from earlier versions in §7 of the [supplement](channel_models.md)).

**Outputs for this section**: `H0001...` on width cells is the depth within the width. Check how the width acts by whether the transect column `B` (= Q / Hmax / Vmax) is close to the given width ([Output and monitoring](#output-and-monitoring)).

## Making the channel mask and width (coarse grids)

On a catchment-scale coarse grid (channels at most a few cells wide), the channel mask (fn_rw) and the channel width
(fn_width) of the coarse cells are made in preprocessing from channel polygons or a high-resolution channel mask. Even
for the same river, the way they are made changes how much water the channel can carry (its conveyance), which
affects the stage at narrows and confluences. ENCflow only reads the channel mask and width it is given and contains no
tool to make them. This section sums up the methods checked in the examples and guides to their errors (the systematic
comparison is in [examples/coarse_channel](../../../examples/coarse_channel/en/README.md); a worked case of backwater
flooding at a confluence is supplement 1 of
[examples/confluence_backwater](../../../examples/confluence_backwater/en/README.md)).

**Recommended method** (channel mask and subgrid channel width together)

1. For each coarse cell, find the fraction of its area covered by the channel (the covered fraction f), from the area
   of the channel polygons clipped by the cell or from the number of cells of a high-resolution channel mask.
2. Make every cell with f of 5 % or more a channel cell, and give it the channel width f·Δx. Cells with f close to 1
   are resolved channel cells (a large value such as 9999 will do). The same holds in bends: no hand correction such
   as adding cells at the steps is needed.
3. For a river narrower than one cell, do not use the covered fraction: make the centreline a line of one cell per
   column ([8-connected](connectivity.md)) and give the river width as it is. Laying the centreline segments on cells with Bresenham's
   line drawing or similar makes this mechanical.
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

**When the floodplain area should be kept**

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

**Simple method** (channel mask alone)

Make the cells covered 50 % or more channel cells and give no channel width (no fn_width). It is easy to make, but the
conveyance changes greatly in oblique rivers, bends and widths that are not a multiple of the cell size. Since the
direction of the error changes from place to place, errors can cancel and seem to fit. Use it only for first rough
estimates, and remake the reaches whose stage you read with the recommended method.

**Guide to the errors**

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
| Water on the landside in backwater flooding | 0.76–0.84 times (0.12–0.31 times without step 4) | 0.33–0.51 times |
| Floodplain width along a river (both banks together) | about 0.9 cell narrower | about no error |

The first six rows are conveyance width ÷ river width. At 1 the river carries what its width should; below 1 the
channel stage comes out high (by Manning's formula, a conveyance width 10 % short makes the depth about 6.5 % deeper).
The ranges are the minimum to maximum over all cases of direction and offset from the grid (Δx = 100 m, uniform flow
3.5 m deep in a straight channel; coarse_channel). The bend row is the difference from the fine grid (Δx = 20 m); the
two rows after it are the difference from and ratio to the fine grid in supplement 1 of confluence_backwater (Δx = 100
m and 20 m; river 200 m wide with a 120 m narrows). The last row is the error in floodplain width due to the landside
inside channel cells (mean of oblique rivers; section 7 of coarse_channel).

**What cannot be done, and accuracy limits**

- **Channel cells have no landside**: the floodplain along the river becomes narrower, and overtopping water skips the
  strip beside the river and enters the next cell ([Subgrid channel width](#subgrid-channel-width)). Even with a raised
  cutoff, the position of the floodplain shifts by up to half a cell.
- **Rivers along a grid axis and at 45° convey more**: channel cells side by side are linked to the downstream cells by
  diagonal edges as well as by the orthogonal ones (the subgrid channel is a treatment that assumes a channel one cell
  wide, like a line; cells side by side are outside it; section 5 of coarse_channel). Reaches along an axis can be
  corrected by step 4, but no correction has been found for reaches near 45°.
- **Oblique rivers 1–1.5 cells wide keep an error of about 10 %**: the conveyance depends on the shape of the band of
  cells (its waists). Where the stage must be accurate, refine the grid or check against observed stages.
- **The amount of backwater flooding changes greatly with small differences of the stage at the confluence**: when the
  overflow is shallow, a stage difference of only 0.1 m at the confluence changes the overflow by 30–40 %. Even with the
  recommended method, the water on the landside was 0.76–0.84 times that of the fine grid. Read coarse-grid results as
  whether flooding occurs and as a guide to its amount.
- **Only steady conveyance and the flood at one confluence have been checked**: the delay and attenuation of flood
  waves (channel storage), meanders, mid-channel bars, reaches of changing width and the connectivity of channel
  networks have not been checked.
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

A one-parameter cross-section shape with the fraction of the
water-surface width at depth h, sigma(h) = (h/D)^m; m = 0 is the
rectangle, 0.5 roughly parabolic and 1 roughly triangular. Sigma does not
narrow the conveyance width; it acts as a cross-sectional area (width ×
rectangle-equivalent depth v_h) in the flux and the storage. The transition depth D is not specified directly: on
cells with an active levee it is "crest − bed" (about bank0 + depth_rw),
and on cells without a levee the incision depth depth_rw is D itself (with
neither, p_sect_m > 0 is an error). At h ≥ D it degenerates to the
rectangle. The channel width (fn_width) is not required; on cells without
a width, sigma is applied to a section of the full cell width. Enabling
sigma alone, without width data, is the simplest configuration. If the
width differs from the real one, the sigma shape absorbs part of the
difference at low water, but at high water (h ≥ D) the channel flows and
stores as a rectangle of the given width (equations, the tracking of D on
a moving bed and how inaccurate widths act are in
[the explanation](channel_models.md) §3).

Combined with infiltration and seepage of [groundwater](gwflow.md), the
conduit layer, pore water released or taken up by landform change, and melt
water of snow and glaciers, cells with a section shape conserve the volume of
the water exchanged (moving the depth as it is would keep seeping water on the
surface only in the proportion of the water-surface width and hand the ground
less infiltration than was taken from the surface, so water would be lost;
differences from earlier versions in §7 of the [supplement](channel_models.md)).
The amount of infiltration itself is set by the drop of the water level
(infiltration over the wetted width). Only the equalization limit of the
exchange with the conduit layer is an approximation linearized with the
water-surface width at the current depth (water is conserved;
[explanation](channel_models.md) §3).

**Outputs for this section**: the section shape shows in the relation between the channel stage E = Z + H and the transect Q (rating curve). On section-shape cells H is the depth that gives the water level, and the water volume is set by the rectangle-equivalent depth v_h ([Output and monitoring](#output-and-monitoring)).

## Breach (&list_channel_breach)

Lowers the effective crest of a levee along a time series to represent
a failure (levees must be enabled).

```
&list_channel_breach
  f_br_diag = 1                     ! also lower the diagonal edges touching the sites (default)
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
| f_br_diag | 1 | 1 also lowers, to the same effective crest, the diagonal edges touching the channel cell or landside cell of a normal site (including the diagonals leading outward at both ends of the opening). 0 lowers only the site edges |

- A site is "a pair of adjacent channel and landside cells", and the
  crest of that single boundary edge varies as effective crest =
  landside ground elevation + fraction x (crest - landside ground
  elevation). Even on a one-cell-wide channel, the left and right banks
  are distinguished by which landside cell is specified. Cell
  coordinates are **1-based** (beware the 0-based numbering of GIS;
  [coordinates chapter](coordinates.md)).
- A failure spanning several cells is specified as multiple sites (the
  breach width is per edge). With the default f_br_diag = 1 the diagonal
  edges touching the sites open as well, and a breach 3–5 cells wide gives
  nearly the same discharge as a resolved levee (a levee present as DEM
  elevation; [prescribed bed motion](bedmotion.md) §5): 1.6 times for one
  cell, 1.2 for two (measured with 10 m cells and 1.5–1.7 m of head in the
  supplement of [examples/levee_breach](../../../examples/levee_breach/en/README.md)).
  With f_br_diag = 0, which lowers only the site edges, the diagonal links
  between neighbouring sites stay walls, so one site passes only about
  0.4 dx of effective passage width (the passage-width share of a normal
  edge), 0.4 times the discharge of the resolved levee (the default of
  earlier versions; [changes that altered results](channel_models.md#7-changes-that-altered-results-for-comparing-with-earlier-versions)).
- **When the levee is present as elevation in the DEM (a resolved levee)**
  there is no virtual wall and this breach cannot be used. Use the
  procedure of [prescribed bed motion](bedmotion.md) §5, which lowers the
  bed of the breach cells along a time history (both methods are compared
  in the supplement of [examples/levee_breach](../../../examples/levee_breach/en/README.md)).

**Outputs for this section**: the breach width and depth are not written. Check with the landward transect Q, the spread of `H0001...` behind the levee and the drop of transect Q downstream in the channel ([Output and monitoring](#output-and-monitoring)).

## Recommended values by pattern

| Type | Configuration | depth_rw (m) | bank0 (m) | rn0_rw | Width / section | Notes |
|---|---|---|---|---|---|---|
| Mountain stream (width < cell) | fn_rw + fn_width + p_sect_m | 0.5-1 | not needed (no wall = natural banks) | 0.04-0.06 | width 2-10 m, m 0.5 | Not for streams meandering within one cell |
| Small / medium river (width 10-50 m, cell 10-25 m) | fn_rw + depth_rw + bank0 | 1-3 | 1-3 (f_bank_datum=1) | 0.03-0.04 | fn_width not needed when width >= cell | Overtopping by the Honma formula |
| Large river (width > 100 m) | resolved channel + levees | 3-6 | 3-8 | 0.025-0.035 | p_sect_m 0.3-0.5 for low-water recession | Floodplain roughness via fn_rn |
| Urban incised channel, concrete flume | fn_rw + depth_rw | 2-4 | none | 0.015-0.025 | - | Sluice gates and pumping stations are [structures](structure.md) |
| Breach scenario | the above + &list_channel_breach | as above | as above | as above | - | br_series ramps to a remaining ratio of 0 over 10-30 min |

Roughness guides are the customary Manning n values (Japanese river
technical standards and Chow's tables; sources in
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
without a levee depth_rw is D itself. The column "Settings that set D"
gives the combination of depth_rw ([geographic information](geoinfo.md))
and bank0 (this chapter) that realizes that D.

| Channel type | p_sect_m | Settings that set D | Notes |
|---|---|---|---|
| Concrete flume, rectangular section | 0 (default) | - | The conventional rectangle (D is not used) |
| Large compound-section river (low-water channel + floodplain) | 0.3-0.5 | With levees: bank0 + depth_rw of 3-8 m (e.g. bank0 3 + depth_rw 3) | Larger when the low-water channel is narrow relative to the full width |
| Single-section natural channel (gentle sand/gravel bed) | 0.5 | No levee: depth_rw 1-3 m is D itself | Parabolic. Works in the simplest configuration without width data |
| V-shaped mountain stream, steep gorge | 0.7-1 | No levee: depth_rw 0.5-1 m is D itself | Triangular. Combine with fn_width to narrow the thalweg |
| Calibrating low-water levels to observations | sweep 0.3-1 | unchanged | If the computed base-flow level is below the observations, raise m; if it is too high, lower m (raising m makes sigma smaller and raises the level for the same discharge) |

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section.

**Fields** (rasters in `result/`)

| File | How | Contents |
|---|---|---|
| H0001... / E0001... | f_out_h / f_out_e | on channel cells H is the depth within the channel width (pore-area basis; on section-shape cells, the depth that gives the water level); inundation of the protected land is the H on the far side of the levee |
| Q0001... / Qd0001... | f_out_qq / f_out_qd | unit-width discharge and direction; on width cells Q (and its components m, n) is the channel discharge spread over the cell width, and only the velocities V, u, v are in-channel values |
| Z0001... / Sd0001... | f_out_z / automatic | on width cells the elevation and soil thickness of the channel bed; bed-change volume = ΔZ × f_w × A |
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

- Width and section shape are re-read as geographic information. The
  breach progress is derived again from the time series at the restart
  time.

**How to read and check**

- Overtopping / breach check: the difference of transect Q upstream and
  downstream in the channel = discharge into the protected land = the Q
  of the landward transect.
- Read river stages on channel cells as E = Z + H. On width cells H is
  the depth inside the channel; for cell-average depth, volume or wet area
  multiply by A0000 (H × A0000, H × A0000 × A, Σ A0000 × A).
- On section-shape cells H is the depth that gives the water level, and
  the water volume is set by the rectangle-equivalent depth v_h. The cell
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
- [examples/coarse_channel](../../../examples/coarse_channel/en/README.md): ways of making the channel mask and channel width that represent a river on a coarse grid, compared over river width, direction to the grid, bends, connectivity of the channel mask and water beside the channel (the basis of [making the channel mask and width](#making-the-channel-mask-and-width-coarse-grids)).
- Supplement 1 of [examples/confluence_backwater](../../../examples/confluence_backwater/en/README.md): backwater flooding at a confluence computed on a coarse grid (Δx = 100 m), with three ways of making the channel mask (simple, covered fraction as is, corrected) compared with the fine grid.
- The supplement of [examples/benchmark/v-shaped](../../../examples/benchmark/v-shaped/en/README.md): a 20 m wide channel on a 40 m grid, with and without the channel mask and the sub-grid channel width (fn_width), compared with the kinematic-wave theory in the outlet discharge and the channel depth (an example of the rise and the depth approaching the theory on a grid coarser than the channel).
- [examples/retention_basin](../../../examples/retention_basin/en/README.md): river water is let into the same storage area through a natural levee, the gap of a kasumi levee or an overflow levee (three crest heights), given by the distribution of the levee crest, and the downstream peaks of five floods are compared. It also shows the sensitivity to the overflow coefficient `bank_cw` and the difference from a simple storage calculation that uses the water level without the basin.
- Format samples: [examples/List_samples/list_channel.txt](../../../examples/List_samples/en/list_channel.txt)
- Seawalls (fn_seawall) are the coastal application of the same
  virtual-wall mechanism, configured in the [geographic information
  chapter](geoinfo.md).
- To treat sluice pipes and sluice gates rigorously as conduits
  (section, invert elevation, gate), use the culverts of the
  [structures chapter](structure.md) (the check valve of f_bank_mode=1
  is the shortcut).

## References

The sources of the models, formulas and default values used in this chapter are collected in the references of [Channels explained](channel_models.md#references) and [Hydraulics of structures and boundaries](hydraulics.md#references).
