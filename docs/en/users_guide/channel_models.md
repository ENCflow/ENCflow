# Channels explained (supplement to the channel chapter)

> English mirror of docs/users_guide/channel_models.md. The Japanese file is the master copy.

[Back to the channel chapter](channel.md) | [Back to the user's guide index](../users_guide.md)

This page gives the formulation, the design rationale and the basis of the
defaults for the mechanisms of the [channel chapter](channel.md): levees
(virtual walls), the subgrid channel width, the cross-section shape σ and
breaches. The weir formula is in
[Hydraulic laws of structures and boundaries](hydraulics.md) §1. The design
history is in developer.md §17, §18 and §26 (in Japanese), and the
implementation is in the following files.

- `src/list_channel.f90`: reading &list_channel and &list_channel_breach
- `src/m_geoinfo.f90`: preprocessing and checks of the crest (f_bank_datum, f_bank_aggr) and of the channel width
- `src/m_swflow_enc_channel.f90`: levee walls, overflow, the length of the wall carried by each edge, hydraulic modes,
  breaches, and the channel width (plan-area fraction, conveyance cap, conveyance ratio, $`q_b`$ of edge boundaries)
- `src/m_swflow_enc.f90`: the section shape σ and the transition depth, and the checks of the settings
- `src/m_swflow_enc_bc.f90`: the outlet flux of channels that end at an open edge boundary
- `src/m_swflow_enc_adv.f90`: not counting cells behind a wall in the advection term

**Contents**

1. [Levees (virtual walls)](#1-levees-virtual-walls)
2. [Subgrid channel width](#2-subgrid-channel-width)
3. [Cross-section shape (sigma law)](#3-cross-section-shape-sigma-law)
4. [Breach](#4-breach)
5. [Parameters and the basis of their defaults](#5-parameters-and-the-basis-of-their-defaults)
6. [Verification cases](#6-verification-cases)
7. [Changes that altered results (for comparing with earlier versions)](#7-changes-that-altered-results-for-comparing-with-earlier-versions)

## 1. Levees (virtual walls)

A virtual wall that does not widen the cells is erected on every edge
(diagonals included) between channel cells and landside cells. No wall is
erected on edges against the sea cells of the sea mask (fn_sw) (the river
mouth opens automatically; [Channels](channel.md#river-mouth)). The crest is
set from the channel-side cell's value with the following datum.

| f_bank_datum | crest $`z_c`$ |
|---|---|
| 0 | bed (after incision) + height |
| 1 (default) | landside cell elevation + height; the values of the landside cells among the 8 neighbours are aggregated as the mean (f_bank_aggr = 0), minimum (1) or maximum (2) |
| 2 | absolute elevation |

A crest is placed on cells that are in the channel mask, outside the sea mask, and whose height value is greater than
−900. With f_bank_datum = 1, channel cells with no landside cell (a cell in the domain outside both the channel mask and
the sea mask) among their 8 neighbours get no crest. The crest is converted to an absolute elevation at the start of
the run and fixed.

The effective crest of each edge never falls below the landside ground
$`z_l`$ or the channel bed $`z_b`$:

```math
z_{c}^{\mathrm{eff}} = \max\!\left(z_c,\ z_l,\ z_b\right)
```

An edge whose crest is at or below the ground on both sides gets no wall;
the ground itself enters the ordinary shallow-water computation as a step
(this matters on natural banks in V-shaped valleys and when the crest is
given as an absolute elevation. `bank0 = 0` is not the same as no levee:
with the default f_bank_datum = 1 / f_bank_aggr = 0 edges toward landside
cells lower than the mean get a wall. No levee means omitting bank0). An edge
whose crest a breach has lowered to the ground on both sides is treated as an
edge without a wall as well (§4).

![How the levee crest is set and which edges get a wall](../../figs/channel_crest_en.svg)

**Figure 1:** How the crest is set and which edges get a wall (schematic). (a) Settings that give the same crest of
11.3 m with each of the three references of f_bank_datum. With 1, "ground + height" of the landside cells among the
eight neighbours is combined into one value by the mean, the minimum or the maximum. (b) A wall stands only on edges
where the crest is higher than the higher ground of the two sides. Even with bank0 = 0, edges toward landside cells
lower than the mean get a wall.

Whatever exceeds the crest spills to the landside as Honma weir overtopping
([hydraulic laws](hydraulics.md) §1). The discharge of the formula is multiplied
not by the passage width of the edge but by the length of the wall that the edge
carries ([Length of the wall and passage widths of the
edges](#length-of-the-wall-and-passage-widths-of-the-edges) below).

The weir formula has no inertia. When the levee is deeply submerged (landside
ponding far above the crest, a closed depression), the water moved in one step
would overshoot the level difference between the two sides and the flow direction
would reverse every other step. To prevent this, the discharge is capped at the
amount that just removes the level difference in one step. The cap is set as if
all wall edges of a cell carried the same discharge per unit width; where water
moves through wall edges only, the new level stays between the levels of the two
sides. The cap has no effect on ordinary overtopping, where the level difference is
large. Where water passes over a deeply submerged wall or through a deeply submerged
breach with some crest left (§4), the level difference is small and this cap sets the discharge. The amount that passes grows as the time step is
refined, while the water levels hardly change (over the submerged ridges of the
example [paddy_dam](../../../examples/paddy_dam/en/README.md), about 1.8 times with a
time step of 0.25 s instead of 1 s, with levels within 2 mm; a trial).

**Opening correction (f_bank_opening = 1).** The passage width of openings
blocked by levee walls is reallocated to the open channel–channel edges of
the same cross-section. In an axis-aligned one-cell channel the blocked
diagonal openings go to the normal edge; in a diagonal (8-connected)
one-cell channel the blocked axis openings go to the diagonal edge. Either
way the passage width becomes the natural width of the cell (axis: the
cell width; diagonal: cell area / diagonal path length = 0.707 cell width).
Where a channel crosses a lateral Neumann edge together with its levees, the
boundary faces are reallocated by the same rule. This corrects the
under-conveyance of one-cell channels regardless of
orientation; 0 means no correction (in experiments outside Run.sh of
[test/bendloss](../../../test/bendloss/en/README.md), the uniform-flow depths of
straight and diagonal one-cell channels match the Manning values; there is no
judgement; developer.md §68.11, Japanese). Where a levee is breached to the
ground, the reallocation is undone for the part that is open (§4). The openings blocked by a levee on its
landside and the openings blocked by terrain and water level are handed back by
the dynamic reassignment (`f_opening_dynamic`). The overall idea is in
[Passage-width adjustment](passage_width.md).

**Hydraulic mode (f_bank_mode).** Real pumping stations and sluices use the pumps and culverts of the
[structures chapter](structure.md).

- 0 (default): overtopping only. Impermeable up to the crest in both directions; the excess overtops as a weir.
- 1: sluice gate (a shortcut for a check valve). While the landside level is at or above the channel level, the edge is
  computed as ordinary flow without a levee, at any level relative to the crest, and passes landside → channel only
  (the reverse flow is set to 0); while the channel level is higher, it is impermeable up to the crest and the excess
  overtops as a channel → landside weir. While landside → channel flow passes, the diagonal edges open too, so the total
  passage width across a section can slightly exceed the face length (in the drainage direction only; developer.md
  §18).
- 2: forced drainage (for compatibility and experiments). While both levels are at or below the crest, the landside
  water drains into the channel at its full depth with the critical-depth drop flux
  $`q = (2/3)^{3/2}\sqrt{g h_l}\,h_l`$ ($`h_l`$: the landside depth; the same formula as the river-mouth drop
  f_rivermouth_drop), whatever the channel level. Every wall edge of the levee becomes an outlet, and there is no
  pump-capacity limit. Once either level is above the crest, the edge switches to the two-way weir of mode 0 (an
  idealized pump means something only in the range of levels where the levee is working).

**Advection.** The advection term does not count a cell behind a virtual wall
as a momentum donor, a parallel link or an opening, even when it is wet (it is
treated like a dry cell; [advection schemes](advection.md) §4.4,
[test/wallpond](../../../test/wallpond/en/README.md)). Even when the landside
behind the walls is flooded, the flow in the channel does not change, and the
flow on the landside does not depend on the water in the channel either. Because
whether an edge is a wall does not depend on the water level, the cell behind
the wall is not counted during overtopping or submergence either. For shallow
overtopping this matches a resolved levee, whose thin overflow sheet on the
crest cell hardly affects the momentum exchange at the lateral faces; when a
levee is deeply submerged and both banks form one flow, it is an approximation
that does not count the lateral momentum exchange across the wall (the shear
between the channel flow and the landside flow; the exchange of water is
counted by the weir formula. developer.md §134). The diffusion term of the
momentum equation ([diffusion](diffusion.md) §3) and the horizontal mixing of
water quality ([water quality](wq_models.md) §7) do not pass the walls either.

### Length of the wall and passage widths of the edges

The formula for the overflow of a weir or levee gives the discharge per unit
length of the wall. A wall on a grid is a staircase of cell sides, so a rule is
needed for counting the length of an oblique wall. A wall at an angle θ (0 to
45°) to a grid axis, counted by the length of its staircase, becomes
cos θ + sin θ times too long, 1.41 times at 45°. Counted as 1 for each step along
an axis and √2 for each diagonal step, it becomes cos θ + 0.414 sin θ times: exact
at 0° and 45°, and at most 8 % too long in between (at 22.5°)[^dorst87].

**Length carried by an edge (`f_wall_length = 1` of `&list_enc`; default).** A wall
is crossed by edges along the grid axes and by diagonal edges. With the default
`p_diagratio` the passage width of every edge is 0.414Δ (Δ: grid spacing), but this is
the width that lets flow in any direction pass equally over open water
([Passage-width adjustment](passage_width.md) §2), not a length measured along a
wall. One cell of a wall along a grid axis is crossed by one axis edge and two
diagonal edges, and a diagonal edge covers a length of 0.293Δ along the wall. The
sum is 0.414 + 2 × 0.293 = 1, exactly Δ (Figure 2 (a)). The discharge of the
overflow formula is multiplied by this length instead of the passage width. The
rule is common to the levees of channels, seawalls (`fn_seawall`) and the ridges of
paddy plots (`fn_pd_plot`); the way the length is shared out is ENCflow's own
(developer.md §203).

- **Oblique walls**: the axis edges and diagonal edges along the staircase use the
  same lengths, so the total is cos θ + 0.414 sin θ times the length of the wall.
- **Rivers one cell wide joined only at corners** (Figure 2 (b)): the land cells on
  either side of the river touch at corners as well. If water passed through the
  diagonal edge between them, it would cross the river to the other side whatever
  the height of the levee. As the river is joined at the corner, the land is taken
  to be separated there, and this edge is closed. The length that the corner
  carried is added to the four axis edges that meet at the corner, 0.146Δ each. For
  seawalls, cells on the sea side are treated like the river. Along a river without
  levees the edges are not closed.
- **Walls that end at the edge of the domain**: there is no diagonal edge beyond the
  end, so its 0.293Δ is added to the axis edge.
- **Walls that reach a lateral Neumann edge**: the outside of a type 3 edge
  (`f_bc_* = 3`) is the mirror image of the inside ([structure and boundary
  hydraulics](hydraulics.md#5-edge-boundaries) §5), so the wall continues straight
  on outside, normal to the edge. The diagonal boundary faces that cross the wall
  carry the 0.293Δ, and nothing is added to the axis edge. An overflow that is
  uniform along the wall is the same in the row at the edge as in the rows inside.
- **Rectangular cells**: the length covered by a diagonal edge depends on which axis
  the wall follows. It is chosen from the arrangement of water and land in the four
  cells that meet at the corner, and is the mean where the arrangement does not
  decide.
- **Discharges that are not multiplied**: the flow that passes from the landside to
  the channel as in the ordinary computation through a check valve
  (f_bank_mode = 1), and discharges set by the width of a device, such as paddy
  outlets and culverts.
- **Velocity in the cells beside a wall**: the velocity of an edge is the component,
  in the direction of the edge, of the velocity of the overflow formula (discharge
  divided by the head over the crest). The velocity of a cell is the sum of the
  velocities of its edges, multiplied by the same lengths as the discharge. Where a
  wall ends at the edge of the domain, and at the corners of a river, the length of
  an axis edge exceeds its passage width. The velocity counts that part as well, so
  the discharge divided by the velocity is the head over the crest everywhere.

![Length of the wall carried by the edges that cross it, and the overflow per length of the wall](../../figs/channel_wall_length_en.svg)

**Figure 2:** Counting the length of a wall. (a) Edges that cross a wall along a grid axis, cell by cell (schematic).
(b) A river one cell wide joined only at corners (schematic); × marks the closed edge. (c) Overflow per unit length of
the wall divided by the value of the overflow formula. Lines are the theoretical values from counting the edges; points
are computations of the verification case [test/wallflow](../../../test/wallflow/en/README.md).

In the verification case, the discharges of 23 walls that differ in direction, width of the river and kind of wall agree
with these theoretical values within 0.5 %, and the velocities in the land cells beside the walls agree with the discharge
divided by the head over the crest within 0.6 %.

- **Remaining error**: over oblique walls the discharge is up to 8 % too large. On rectangular cells it is larger, up to
  20, 26 and 35 % for aspect ratios of 1.5, 2 and 3 (the value of the formula for walls along a grid axis; trials). With
  `p_diagratio = 0` (4 neighbours) the diagonal edges have no width, so the length of the staircase remains (1.41 times at
  45°).
- **Velocity without the reassignment of openings**: with `f_opening_dynamic = 0` (and with 1 in runs without a channel mask),
  the part of the length that exceeds the passage width at the ends of walls and at the corners of a river is not counted in
  the velocity. The overflow does not change, but the velocity in the cells beside the wall is 0.41 times the right value on a
  grid one row wide, 0.59 to 0.74 times in the end rows of a wall and 0.74 to 0.81 times at the corners of a river (trials with
  the panels of the verification case).
- **Walls that meet a lateral Neumann edge obliquely**: outside the edge the wall is taken to continue normal to it, so the
  overflow in the row at the edge differs from that of the rows inside (1.21 and 0.50 times in a trial with a levee at 45°;
  [boundary conditions](boundary.md#what-it-cannot-do-and-the-limits-of-accuracy)).
- **`f_wall_length = 0`**: every edge uses its full passage width, and the edges that cross a river are not closed. One
  cell of a wall along a grid axis then counts as 3 × 0.414Δ = 1.243Δ, and the overflow is, per unit length of the wall,
  1.17 to 1.31 times the value of the formula (0.88 to 1.24 times for a river one cell wide joined only at corners). On the
  landside of levees and at the ridges of paddy plots, the diagonal openings blocked by the wall are not handed back to the
  axis edges either, and the flow along the wall becomes slower
  ([passage-width adjustment](passage_width.md#7-limits-and-known-biases-of-the-adjustment) §7). Use it only to reproduce
  results of earlier versions (§7).

## 2. Subgrid channel width

On a cell with width $`W`$ the plan-area fraction

```math
f_w = \max\!\left(\min\!\left(\frac{W L_{\mathrm{ch}}}{\Delta^2},\ 1\right),\ f_{\min}\right)
```

($`L_{\mathrm{ch}}`$: the channel length inside the cell, the sum of half the distances to the neighbouring channel
cells: $`\Delta`$ along a straight channel, $`\sqrt{2}\,\Delta`$ along a 45° channel, $`\Delta/2`$ at the cells at the
upstream and downstream ends of a channel, and $`\Delta`$ for an isolated cell with no neighbouring channel cell.
$`\Delta^2`$ is the cell area, and $`f_{\min}`$ is min_gv of the [geographic information](geoinfo.md), 0.001 by
default; developer.md §18) is used for storage (water volume of the cell = $`f_w\,\Delta^2 h`$), and the ratio of the
width to the face length $`\min(W/\text{face length}, 1)`$ is used as the conveyance cap, and the depth, level and
discharge represent only the channel portion of the cell. The landside portion of the cell is treated as nonexistent,
and the exchange between channel and landside takes place directly with the adjacent landside cells. This differs from
models that carry two water levels (slope and channel) per cell, such as RRI[^sayama12]: it cannot represent storage or
inundation of the landside portion within the cell, and in exchange there is no model switching as the river width
crosses the grid spacing, so a single formulation solves from the thin uppermost streams to the large downstream river
(developer.md §18). The inundation area is resolved at cell granularity; where flooding inside the channel cell itself
must be resolved, make the grid spacing finer than the river width and move to a resolved channel. How the missing
landside inside channel cells affects the hydraulics of the floodplain (a narrower floodplain along the river, overflow
going straight into the next cell, the ground elevation beside the river and the treatment of rain), with guides to its
size, is summed up in [Channels](channel.md#subgrid-channel-width).

![Plan-area fraction and conveyance cap of channel-width cells](../../figs/channel_width_cells_en.svg)

**Figure 3:** Plan-area fraction and conveyance cap of channel-width cells (schematic). (a) $`L_{\mathrm{ch}}`$ is the
sum of half the distances to the neighbouring channel cells: $`\Delta`$ along a straight channel, $`\Delta/2`$ at the
upstream and downstream end cells and $`\sqrt{2}\,\Delta`$ along a 45° channel. (b) The conveyance cap applies to
channel–channel edges and to edges between a channel cell and a sea cell, not to channel–landside edges. Open side
boundary faces take $`q_b`$.

- **Channel cells side by side.** Besides the cells along the flow, $`L_{\mathrm{ch}}`$ also includes the distance to a
  channel cell lying beside it. When a river is represented by two or more rows of cells, $`f_w`$ becomes larger than the
  fraction occupied by the river, the storage increases and the leading edge of a flood is late (for the size of the
  effect and the choice of the grid see [Channels](channel.md#limits-on-coarse-grids); developer.md §248.6).
- **Edges where the conveyance cap applies.** The conveyance cap $`q = \min(W/\text{face length}, 1)`$ applies to
  channel–channel edges and to the faces against the sea cells of the sea mask (fn_sw) (the river mouth of a width
  channel = a channel of the same width continuing into the sea), and not to channel–landside edges (the exchange
  between channel and landside is handled by the width model). Open edge-boundary faces use $`q_b`$ below
  (developer.md §18). The same holds together with the section shape σ: σ acts on the fluxes and the stage through
  the rectangular-equivalent depth, and the width is used only for the plan-area fraction of storage and the
  conveyance cap. Because the flux is based on the cross-sectional area (§3), the conveyance width is not multiplied
  by σ(h) (doing so would make the actual width matter at low flow; differences from earlier versions in §7).
- **Natural banks and dynamic opening correction.** Without a levee the
  exchange between the channel and the hillslopes stays the ordinary
  shallow-water computation, and the conveyance of blocked diagonal
  openings is corrected dynamically by f_opening_dynamic (on by default;
  [ENC grid explained](encgrid.md)). The normalisation of the in-channel
  velocity (conveyance ratio) uses the same blocked fraction every step,
  so a cell adjacent to a dry, high hillslope gets the same velocity as
  with a wall. On edges that involve a cell whose width is narrower than
  the cell, the reassignment is restricted to channel-to-channel edges even
  under the default 3, which reassigns on all edges (2 behaves the same),
  because the exchange between a width cell and the hillslope is
  handled by the width model; a double correction blows up
  (developer.md §68.38). Do not combine natural banks with f_opening_dynamic = 0,
  which makes the velocity of channels narrower than the cell too small.
  A width without a specified levee gets no automatic zero-height levee
  (a wall whose crest is the ground of the floodplain): on natural banks
  whose hillslope is above the crest, its weir overflow becomes a drop flow
  and diverges (for the difference from earlier versions and the settings
  that place a zero-height levee, see §7).
- **Cells of extremely small width.** Giving the width from the covered
  fraction of a channel polygon or a high-resolution mask produces cells that
  the channel edge only grazes at a corner (slivers a few metres wide). The
  dynamic opening correction and the conveyance ratio count a channel cell
  whose width is below 5 % of the width (capped at the face length) of the cell
  it is compared with as outside the domain ([passage width](passage_width.md)
  §4.3; developer.md §137, Japanese; specific to ENCflow). The advection term
  still counts such a cell as a wet neighbour, so the result differs slightly
  from the configuration without the slivers (0.6 % of the depth when a row of
  cells 0.01 m wide is added beside an axis-aligned two-cell channel). When
  making the mask from the covered fraction, a cutoff in preprocessing that
  leaves cells below 5 % out of the channel is recommended
  ([examples/coarse_channel](../../../examples/coarse_channel/en/README.md)). In
  cells so narrow that the plan-area fraction falls to its floor $`f_{\min}`$, a
  change of water volume moves the depth by $`1/f_w`$ times as much, and the time
  step becomes short (developer.md §18).
- **Edge boundaries.** Where the channel reaches the domain edge, the
  faces of open edge boundaries (free outflow, long-wave radiation, side
  Neumann) get one factor per cell, $`q_b = \min(W/W_n, 1)`$. $`W_n`$ is the
  sum of the open face lengths projected onto the channel direction, so
  the total outflow is $`W u h`$ (the boundary cannot drain the small storage
  of a narrow channel). On a lateral Neumann edge the diagonal faces blocked by
  levees (§1) are not counted as open. Inflow faces keep $`q = 1`$ and deliver the
  prescribed discharge.
- **Insensitivity to the width value.** The width is only ever used in ratios capped at 1 (the plan-area
  fraction and the conveyance cap), so any value beyond the grid spacing gives strictly
  identical results. Strictly, only the cells at the upstream and
  downstream ends of a channel need twice the grid spacing to saturate the
  plan-area fraction, so paint reaches to be treated as resolved with at
  least 2 × the grid spacing (e.g. 9999). They still differ from a resolved
  channel without a width in how the outlet at an open edge boundary is set
  (from the channel direction and the upstream channel velocity;
  developer.md §68.30, Japanese) and in that they cannot be cells of a dam
  capture zone ([structures](structure.md#dams-and-lakes-list_struct_dam)).
- **Advection.** `f_channel_advection = 0` drops the advection term on
  edges involving channel cells (a stabilisation option under strong width
  heterogeneity; default 1). It acts only while a levee (bank0 / fn_bank)
  is active; giving 0 in a run without a levee stops at initialisation,
  with or without a width (enabling it in the wall-less width mode diverged
  in tests; developer.md §18, Japanese).
- **Friction.** The hydraulic radius of friction stays the depth $`h`$ (the wide-channel approximation; developer.md
  §18), and side-wall friction is not counted. In channels whose width is only a few times the depth, the velocity
  comes out larger than with Manning's formula using the hydraulic radius of a rectangular section
  $`R = Wh/(W + 2h)`$ (about 1.3 times for $`W = 4h`$ and about 1.13 times for $`W = 10h`$; our own estimate).
- **Accuracy limits.** The channel is a raster (channel mask + width) and
  channel cells are connected by the implicit rule "adjacent cells are
  connected". Unlike one-dimensional channel-network models, which hold
  the connectivity between reaches explicitly, the correspondence at
  confluences and bifurcations and the separation of nearby parallel
  channels cannot be specified exactly, so unintended connections or
  breaks can occur. Where the topology of the river network dominates the
  result this limits the accuracy; refine the grid spacing at suspect
  locations. Applying the width to a small river that meanders within one
  cell underestimates the channel length and makes discharge and velocity
  too large.
  The width cap is a treatment that assumes a channel one cell wide, like a
  line; when a river wider than one cell is represented by width cells side
  by side, the cells are also linked to the downstream cells by diagonal
  edges and carry more than the river width (up to 20 % for rivers 2 cells
  wide along a grid axis or at 45°; a consequence of this project's own simplification;
  section 5 of [examples/coarse_channel](../../../examples/coarse_channel/en/README.md)).
  How to make the channel mask and width on a coarse grid, with guides to
  the errors, is in
  [Channels](channel.md#making-the-channel-mask-and-width-coarse-grids).

## 3. Cross-section shape (sigma law)

A one-parameter cross-section shape with the fraction of the
water-surface width at depth $`h`$ (wetted-width fraction)
$`\sigma(h) = (h/D)^m`$. The rectangular-equivalent depth $`v_h`$ (section
area ÷ width) is

```math
v_h = \int_0^h \sigma\,dh' =
\begin{cases}
\dfrac{D}{m+1}\left(\dfrac{h}{D}\right)^{m+1} & (h < D)\\[8pt]
h - \dfrac{m}{m+1}\,D & (h \ge D)
\end{cases}
```

The flux is velocity × section area (width × $`v_h`$) and the stage comes
from the inverse map from $`v_h`$ to $`h`$. $`m = 0`$ is the rectangle, 0.5
roughly parabolic and 1 roughly triangular; at $`h \ge D`$ the dynamics
degenerate to the rectangle.

![Cross-section shape σ and the rectangular-equivalent depth](../../figs/channel_section_en.svg)

**Figure 4:** Cross-section shape σ (schematic and graphs). (a) Sections for $`m = 0`$, 0.5 and 1 with water at depth
$`h = 0.5D`$. (b) Wetted-width fraction $`\sigma(h)`$. (c) Rectangular-equivalent depth $`v_h`$. For the same $`v_h`$
(volume) a larger $`m`$ gives deeper water, and for $`h \ge D`$ every $`m`$ gives a rectangle.

**Transition depth D.** Not specified directly. For each channel cell, when a levee is active and the crest $`z_c`$ of
the cell is above the input bed $`z_b`$, $`D = z_c - z_b`$ (with f_bank_datum = 1, bank0 + landside elevation − bed; bank0 +
depth_rw when channel cell and landside have the same ground level; with f_bank_datum = 0, bank0). Otherwise, when the
incision depth_rw is positive, the initial bed + depth_rw (the ground before incision) is taken as the crest and
D = depth_rw; with neither, D = 0 and the cell stays rectangular. With f_bank_datum = 1, inner channel cells that touch
no landside cell have no crest (§1), so depth_rw sets their D. Pond cells (fn_rscap) and the cells of a dam capture
zone do not use σ, since it would compete with their own storage mechanisms. When the bed moves (bedload of
[sediment and landform change](geomorph.md), for example) the crest (the levee crest, or the initial bed + depth_rw) is
fixed and D follows the difference to the bed every step: bed lowering deepens the section (larger bankfull capacity),
deposition makes it shallower, and once filled to the crest it returns to the rectangle. When D changes the stored
volume is preserved and only the depth is re-read.

**Inaccurate widths.** With σ active the width enters only the plan-area
fraction of storage and the conveyance cap, and neither depends on the
depth. When the width is overstated (the grid spacing or a uniform
convenience value), the low-flow state admits an equivalent interpretation
as a multi-thread section (many thin braided threads flowing across the
overly wide bed), but at high flow ($`h \ge D`$) the section becomes a
rectangle of the given width, so the excess storage and conveyance of the
overstated width remain. Give values close to the real width in reaches
where the high-flow stage and discharge matter.

**Hydraulic radius of friction.** On cells with a section shape, too, the hydraulic radius of friction stays the depth
$`h`$ (our own simplification). For $`h < D`$ the hydraulic radius of a σ section is, in the wide shallow-section
approximation, $`v_h/\sigma(h) = h/(m+1)`$, so at the same depth the uniform-flow velocity is $`(m+1)^{2/3}`$ times the
value with the section's hydraulic radius (1.31 times for $`m = 0.5`$ and 1.59 times for $`m = 1`$), and the stage for
the same discharge comes out lower (our own estimate). When m and the roughness are fitted to observed low-water
stages, this difference goes into m and the roughness.

**Floor of the wetted-width fraction.** Where σ(h) is used as a factor (the depth-dependent re-evaluation of the
conveyance ratio, and the wetted width of entrainment and deposition of suspended sediment and the mixing layer), σ has
a floor of 0.01 (so that the sensitivity is not amplified in cells that are drying out; our own numerical setting).

**Exchange of water with other modules.** Modules that add water to or take
it from the surface water $`h`$ outside the shallow-water computation
(infiltration and seepage of groundwater, the salt layer, the conduit layer,
pore water released or taken up by landform change, soil buried by lava, the
VZ outlet, melt water of snow and glaciers, evapotranspiration, and the change
of the void ratio when buildings are destroyed) add and subtract in $`v_h`$,
not in the depth, on cells with a section shape. For an amount $`\Delta v`$
(rectangular-equivalent depth) the depth becomes

```math
h' = v_h^{-1}\!\left(v_h(h) + \Delta v\right)
```

so that the volume changes by exactly $`\Delta v`$ (raising the depth itself by
$`\Delta v`$ would add only $`\sigma(h)\,\Delta v`$ of volume). Infiltration
sets its amount by the drop of the water level $`\Delta h`$ (infiltration over the
wetted width) and hands the ground the volume actually removed,
$`v_h(h) - v_h(h - \Delta h)`$. The equalization limit of the exchange with the
conduit layer is an approximation linearized at the current depth, assuming
that the water level moves by $`1/\sigma(h)`$ times the volume (the volume
exchanged is exact). The proportional transfer of water quality also uses the
ratio of volumes. All of this is our own treatment, verified by
[test/gwsect](../../../test/gwsect/en/README.md) (moving the depth as it is would
lose water on seepage and melt, and infiltration would hand the ground
$`1/(m+1)`$ of the volume removed while the depth is below D; differences
from earlier versions in §7).

The shape exponent m is a single domain-uniform value. Mountain streams
upstream and the large river downstream naturally have different section
shapes, so an extension to per-cell specification via a distribution file
is a candidate for the future, to be considered when the need arises.

## 4. Breach

The flow through a gap in a levee takes one of two forms. While the water level on the landside is low, the water passes
through the critical state in the breach and falls, and the discharge is set only by the total head on the river side (free
overflow)[^chow59]. Once water has ponded on the landside the breach is submerged, and the discharge is set, as in a channel, by
the level difference between the two sides, the friction on the floor and the momentum of the water that comes from the river. A
weir formula alone lacks the momentum and the inertia of the submerged flow. The shallow-water equations alone have nothing that
holds a flow falling over a step at a single edge to the critical state, and give too large a discharge. For flow over
structures inside a two-dimensional computation, the manual of HEC-RAS advises choosing the weir formula for falling flow and the
two-dimensional equations for submerged flow[^hecras].

The height of the floor sets the discharge too. After a levee of soil or sand has broken, the flow also digs into the ground
under the levee (at six breaks of the Missouri River in 1993, the deepest point was 6–16 m below the floodplain[^schalk97]). In
a river whose bed is lower than the landside, the sill of the flow goes down by the depth of the scour, and the discharge grows.

A breach of a virtual wall in ENCflow lowers the crest over time as given in the input ("How the crest is lowered" below), and
where the crest has come down to the ground it switches the edge to an equation that serves falling and submerged flow alike
("Flow and sediment at fully breached edges"). Where the levee is made of terrain cells (a resolved levee) there is no virtual
wall, and the breach is handled by [prescribed bed motion](bedmotion.md) §5 (lowering the ground of the breach cells over time).

### How the crest is lowered

The crest of the single boundary edge of a site (a pair of adjacent channel
and landside cells) is lowered with the remaining fraction $`r(t)`$ (linear
interpolation of br_series):

```math
z_c^{\mathrm{eff}}(t) = z_l + r(t)\,\bigl(z_c - z_l\bigr)
```

with $`z_l`$ the landside elevation of the input ground and $`z_c`$ the crest of the channel cell (neither changes when
the ground moves during a run). A failure spanning several cells is specified as several
sites; the breach width is per edge. While some crest is left, the flow is the overflow of the Honma formula, as over a
levee. The rules for numbering the sites, the number of points and the times are in
[Channels](channel.md#specifying-sites).

### Length of the breach and the diagonal edges (f_br_diag)

With f_br_diag = 0 the
edges that are not sites (the diagonal links included) remain walls. A normal edge
carries 0.414 times the side of a cell (§1), and the measured discharge is
0.37–0.44 times that of the resolved levee (table below). With the default f_br_diag = 1 the
diagonal edges that carry the two ends of a site's side (the border between its
channel cell and its landside cell) are lowered to the effective crest of the site
as well. A diagonal edge straddles the two sides that meet at a corner, half of it
(0.146Δ) on each, so only the half on the side of the site is lowered. Diagonal
edges inside the breach are lowered completely by the sites on both sides; at the
two ends of the breach one half remains a levee (the discharge is the mean of the
two halves). For a levee along a grid axis, a breach of n sites thus opens a length
of exactly nΔ. For a levee at 45° too, the opened length equals the length of the
wall carried by the n sides (0.707Δ each). In between it is a little longer: 1.05
to 1.14 times for breaches of 1 to 4 sites at 26.6°
([test/wallflow](../../../test/wallflow/en/README.md)). A site of two diagonally
adjacent cells (8 neighbours) lowers only its own edge and creates no coupled
diagonal edges. The rules of the coupling are ENCflow's own simplification.

Measured in the supplement of examples/levee_breach (10 m cells, 1.5–1.7 m of head, the
default advection scheme 3; the breach fails fully between 70 and 80 min and
the discharge at 100 min is compared):

| Breach width (cells) | Resolved levee Q (m³/s) | f_br_diag = 0 Q / ratio | f_br_diag = 1 Q / ratio |
|---:|---:|---:|---:|
| 1 | 34.3 | 12.7 / 0.37 | 33.6 / 0.98 |
| 2 | 64.6 | 25.0 / 0.39 | 63.4 / 0.98 |
| 3 | 92.2 | 37.1 / 0.40 | 88.8 / 0.96 |
| 5 | 138.1 | 60.4 / 0.44 | 132.8 / 0.96 |

![Diagonal coupling of breaches and the breach discharge](../../figs/channel_breach_diag_en.svg)

**Figure 5:** Diagonal coupling of breaches (schematic and measured values). (a) A breach 3 cells wide. With
f_br_diag = 0 only the normal edges (the middle 0.414Δ of each side) open; with f_br_diag = 1 the diagonal edges open
too, on the side of the sites, and the opened length equals the breach width. (b) The discharges of the table above
divided by the discharge of the resolved levee.

The resolved levee gives 0.85–0.93 times the broad-crested weir estimate derived from the critical depth,
$`Q = (2/3)^{3/2}\sqrt{g}\,B\,H^{3/2} \approx 1.7\,B\,H^{3/2}`$[^chow59] (B = cells × dx, H = river level − floor):
34 vs 37 for one cell, 138 vs 162 for five; the wider the opening, the more the rising landside level holds it below
the weir formula. The discharge with f_br_diag = 1 is 0.96–0.98 times that of the resolved levee (the coefficient 0.35
of the Honma formula corresponds to 0.91 times the estimate above).

### Flow and sediment at fully breached edges (f_br_flow)

An edge whose crest has come down to the higher of the present grounds on its two sides (a fully breached edge) is solved, with
the default f_br_flow = 1, by the shallow-water equations as an edge without a wall, and only its discharge is capped at the
value of the free-overflow formula.

```math
\lvert q \rvert \le \mu\,\sqrt{2g}\;H^{3/2}, \qquad
H = w_s + \frac{u_s^2}{2g} - \max(z_b,\ z_l)
```

$`w_s`$ is the water level of the cell that sends the water, $`u_s`$ the component of the mean velocity of that cell towards the
edge, and $`z_b`$ and $`z_l`$ are the present grounds on the two sides. $`\mu`$ is 0.35, the same as for the overflow of levees
(the value of `bank_cw` if given). Where the cap acts, the velocity is reduced in the same ratio as the discharge.

- **Falling flow gives the weir formula and submerged flow the shallow-water solution.** There is no condition that tells the two
  apart and no fitted coefficient. The cap at "the amount that removes the level difference in one step" (§1) is not applied, so
  the discharge of a submerged breach hardly changes with the time step.
- **The floor moves.** In runs with a moving bed, the sill goes down and the discharge grows when the surroundings of the breach
  are scoured, and the discharge falls when they fill up.
- **Sediment passes.** Bed load (mixed sizes too), bank erosion and the sediment transport by waves pass for the part of the edge
  that is open (half at the two diagonal end edges of `f_br_diag = 1`). Edges with some crest left, and the edges of an unbroken
  levee, pass none even when water flows over them.
- **It becomes the same as having no wall.** So that a high step between the river bed and the landside does not stop the flow,
  the hydrostatic lower limit at the edge of a step
  ([overflow and drops](overflow.md#33-f_overfall--1) §3.3; ratio 1) is used whatever the setting of `f_overfall`, and the passage
  width that the levee had reassigned to the direction of the river (the opening correction of §1) is given back for the part
  that is open. In a run in which a levee across a river is breached along its whole length, the bed is the same as in a run
  without a levee within 0.2 mm (the bed moves by up to 0.82 m;
  [test/breachflow](../../../test/breachflow/en/README.md)).
- **Advection and horizontal mixing pass too.** The advection term, the diffusion term of the momentum and the horizontal mixing of
  water quality do not count fully breached edges as walls (§1). For the mixing, the diagonal end edges of `f_br_diag = 1` count as
  open over their whole length.
- **An opening that reaches a type 3 edge of the domain is taken to continue outside the edge.** Water and sediment pass there in the
  same way as inside ([hydraulics supplement](hydraulics.md#5-edge-boundaries) §5).
- The hydraulic mode of the levee, `f_bank_mode`, has no effect on fully breached edges.

With f_br_flow = 0 the edge keeps using the weir formula that applies while some crest is left, with the height
$`\max(z_l, z_b)`$ of the input ground as the crest, and passes no sediment (the setting that reproduces the results of earlier
versions).

This combination is ENCflow's own. Its parts are the coefficient of the Honma formula used for the overflow of
levees[^honma40] and the shallow-water equations.

### Comparison with experiments and resolved levees

The discharge divided by that of the counterpart:

| Conditions | Bed | Counterpart and quantity | f_br_flow = 1 | f_br_flow = 0 |
|---|---|---|---:|---:|
| Laboratory experiment with sand levees, 3 tests (levee 0.3 m high, channel bed at the height of the landside)[^rifai19] | fixed | measured discharge (200–600 s) / total outflow | 1.03–1.04 / 1.09–1.11 | 1.02–1.03 / 1.08–1.09 |
| The same, 3 tests with a sand bed | moved by bed load | the same | 1.00–1.07 / 1.08–1.12 | 0.95–0.99 / 1.01–1.02 |
| Full-scale flume experiment (levee 3 m high, breach 53 m wide, river bed at the height of the landside)[^kakinuma14] | fixed | observed discharge, 52 m³/s | 0.97 | 0.98 |
| The same | moved by bed load | the same (mean of 5–60 min) | 1.01 | 0.73 |
| River whose bed is 3 m below the landside (levee 3 m high, five cells fail between 70 and 90 min) | fixed | total discharge of the run with a resolved levee | 0.97 | 0.98 |
| The same | moved by bed load | the same | 0.96 | 0.46 |
| The same river with the landside lowered by 2.5 m and enclosed | fixed | largest discharge of the run with a resolved levee | 0.86 | 0.83 |
| A real breach of a river whose bed is up to 17 m below the landside (Mississippi River, 1993; breach 470–625 m wide)[^jacobson97] | fixed | total of the discharges measured on 15 days | 0.48 | 0.46 |
| The same, with the scour surveyed after the flood given from the start | fixed | the same | 1.07 | 0.78 |
| The same, without the surveyed scour (river transport formula `f_esform = 4`) | moved by bed load and suspended load | the same | 0.71 | 0.47 |
| The same, without the surveyed scour (discharge of the suspended sediment not rearranged, `f_scalar_flux = 0`; Itakura–Kishi formula) | the same | the same | 0.57 | 0.40 |

The rows of the laboratory experiment are the runs of the example [breach_flume](../../../examples/breach_flume/en/README.md), and
those of the Mississippi River the runs of the example [breach_mississippi](../../../examples/breach_mississippi/en/README.md); both
are given only the measured width of the breach. The rows of the full-scale experiment and of the river whose bed is 3 m lower are
trials; that river is the computation of the supplement of examples/levee_breach with bed load added, and its two conditions are
compared with the runs of a resolved levee, not with measurements. The trials with bed load include the bed-slope term
(`fluv_slope = 1`). In the river whose bed is 3 m lower, only the bed of the row at the downstream end, where the water level is
prescribed, does not move, because the row touches an edge with free outflow (see the caution in
[cells with a prescribed water level](boundary.md#prescribed-water-level-cells-list_bound_stage)).

- **In runs with a moving bed the difference is large.** With f_br_flow = 0, the sediment that comes from the river piles up on
  the river side of the breach and obstructs the flow (under the full-scale conditions the discharge falls to 0.72 times the
  observation after 30 minutes and to 0.67 times after an hour), and a step at the height of the input ground remains even where
  the ground beyond the breach is scoured.
- **In runs with a fixed bed little changes where the water falls through the breach, but a submerged breach changes.** With
  f_br_flow = 0 the cap of §1 holds back the discharge of a submerged breach, and the discharge therefore depends on the time step.
  At the breach on the Mississippi River with the surveyed scour given, it was 0.73 times the discharge with f_br_flow = 1
  and grew by 16 to 21 % when the time step was halved (a trial; the change was within 1.5 % with f_br_flow = 1). For the low, enclosed landside, the
  momentum of the river flow, which is not counted while the water falls, adds to the difference. The highest level of the landside
  differs from the run with the resolved levee by 0.29 m with f_br_flow = 1 and by 0.45 m with 0.
- **In the laboratory experiment with sand levees, f_br_flow = 0 comes slightly closer to the measured total outflow.** The sand of
  the collapsing levee refills the breach, so the floor in the experiment stays, on average, at about the height of the initial
  ground. f_br_flow = 1 does not count this sand and scours the floor, and more water passes by that much. The discharge over
  200–600 s is within the accuracy of the measurements (6–7 %) with both.

### Choosing a representation, and the limits

- **A virtual-wall breach can be used in runs with a fixed bed and with a moving bed.** Where the grid is coarser than the width of
  the levee, use a virtual wall. On a grid that represents the levee with two cells or more, a resolved levee ([prescribed bed
  motion](bedmotion.md) §5) can be used as well, and shows the shape of the scour inside the breach in detail.
- **In a river whose bed is lower than the landside, scour can increase the discharge greatly, and the computed scour underestimates
  the increase.** For the breach on the Mississippi River in the table above, the run with a fixed bed gave 0.48 times the measured
  discharge, and the scour surveyed after the flood, given as the ground, 1.07 times. Moving the bed by sediment transport gave 0.71
  times: the scoured volume comes close to the survey, but the channel deeper than 5 m is only half as wide and two-thirds as long as
  surveyed. This run uses the river transport formula (`f_esform = 4`) for the suspended load; with the Itakura–Kishi formula and
  without rearranging the discharge that carries the sand (`f_scalar_flux = 0`), the channel stayed one cell wide and the discharge
  was 0.57 times. The scoured volume also depends on the formula of the suspended load and on the assumed grain size
  ([limits of sediment and landform change](geomorph.md#what-it-cannot-do-and-the-limits-of-accuracy)). In the trial with a bed 3 m lower,
  too, moving the bed made the total discharge 1.9 times as large, and runs with a fixed bed do not include this increase in
  either representation.
- **For such rivers, run both a fixed bed and a ground with an assumed scour, and present the results as a range.** The former
  underestimates the discharge; the latter, given a large scour from the start, overestimates the discharge soon after the breach.
  Surveys of past breaches give an idea of the size of the scour to assume. The one on the Mississippi River was about 20 m deep and
  about 500 m wide at the breach and extended 2.2 km inland, with a mean width of 350 m[^jacobson97]. The discharge with a given scour also
  depends on the roughness of the land (in this example, from 0.7 to 1.3 times the roughness coefficient, 16 % more to 11 % less).
- **The sediment of the levee body that falls into the breach is not counted.** A virtual wall has no volume. In the laboratory
  experiment with a sand levee, the floor of the breach was scoured 3–6 cm deeper than measured on average (10–20 % of the height of
  the levee). The same happens when a resolved levee is lowered by prescribed bed motion, because the soil by which it is lowered does
  not stay in the breach.
- **When a levee is breached completely at once, the discharge just after that is too large.** In a real breach it takes time for
  the floor to go down to the base after the opening has widened. Lower the crest fraction over time.
- **In runs that look at the highest level of a low, enclosed landside, compare with a resolved levee as well** (the row of
  the table above with the landside lowered by 2.5 m and enclosed).
- **For a breach with vertical edges in a levee along a flowing river, the discharge comes out too large.** The contraction of the
  flow at the two ends of the opening is not counted. In trials of steady flow through breaches 1 to 5 cells wide beside a river
  flowing at 3 m/s, the discharge was 1.4 to 1.5 times that of a shallow-water solution on a fine grid. Runs with a resolved levee
  are too large by about as much, so the rows of the table above that compare with a resolved levee do not show it. The rows that
  compare with experiments do not show a difference of this size
  ([passage-width adjustment](passage_width.md#limits) §7). For resolved levees, `f_opening_dynamic = 4` reduces the difference
  to 1.0 to 1.3 times (the same trials; [passage-width adjustment](passage_width.md#corner-rule) §5.4). The setting has no effect
  on breaches in virtual walls.
- **With the advection term of the channel dropped (`f_channel_advection = 0`), the discharge of a breach comes out too large.** The
  advection term is dropped at the edges of the breach as well, and the head needed to accelerate the flow is no longer counted. In
  trial runs of a breach along a river, the volume of water that left for the land was 1.1–1.2 times that of the run with the resolved
  levee with a fixed bed, and 1.5 times with a moving bed. The default of 1 is recommended for runs with a breach.
- Edges that are not fully breached (a fraction above 0, or a crest above the ground of one side) keep the weir formula and pass no
  sediment.
- The sill of a salt wedge ([salt explained](salt_models.md)) and the [non-hydrostatic correction](nonhydrostatic.md) use the
  original wall of the levee even at breached edges.

## 5. Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default).

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| f_bank_datum | 1 | datum of the levee height | **method** the landside-elevation datum is natural when building a levee-height map in GIS and rarely produces crests below the ground |
| f_bank_aggr | 0 | aggregation of the crest for datum = 1 | **method** the mean of the adjacent landside cells suppresses DEM noise. 1 is faithful to the onset of overtopping, 2 conservative |
| f_bank_mode | 0 | hydraulic mode | **method** overtopping only by default; the check valve (1) is a shortcut and the forced drainage (2) is for compatibility and experiments; real works are [structures](structure.md) |
| bank_cw | 0.35 | free-overflow coefficient of the levee overflow (when omitted, the Honma formula is used as it is) | **literature value** the coefficient of the Honma formula[^honma40]. The submerged overflow uses C × 0.91/0.35 (continuous at the switch). Change it to see the sensitivity to side overflow and to other crest shapes ([hydraulic laws](hydraulics.md) §1) |
| f_bank_opening | 1 | opening correction | **verification case** in experiments outside Run.sh of [test/bendloss](../../../test/bendloss/en/README.md), the uniform-flow depths of one-cell straight and diagonal channels match the Manning values (no judgement; §1) |
| p_sect_m | 0 | shape exponent of the section | **compatibility** rectangle by default; the recommended 0.3–1 is empirical (table in the chapter) |
| f_channel_advection | 1 | advection term on edges involving channel cells (0 only in runs with a levee; without a levee it stops) | **method** normal by default; 0 is for stabilisation under strong width heterogeneity |
| f_wall_length (`&list_enc`) | 1 | width that multiplies the discharge over a wall | **method** the length of the wall carried by the edge. The overflow of a straight wall stays within 1.00–1.08 times the value of the formula per unit length of the wall. With 0 (the full passage width) it is 1.17–1.31 times; for reproducing earlier results; the passage width of rows next to a wall also returns to the earlier treatment (§1) |
| f_br_diag | 1 | coupling of the diagonal edges of a breach | **method** makes the opened length equal to the breach width (normal 0.414 + diagonals 2 × 0.293 per cell); with 0 only 0.4 times the discharge of a resolved levee's breach passes (§4) |
| f_br_flow | 1 | flow and sediment at fully breached edges | **verification case** the bed of a channel crossed by a fully breached levee agrees within 0.2 mm with that of a channel without a levee ([test/breachflow](../../../test/breachflow/en/README.md)). With a moving bed under the conditions of the full-scale breach experiment, the discharge is 1.01 times the observation (0.73 times with 0). 0 is for reproducing earlier results (§4) |
| rn0_rw | — | channel roughness | **customary value** Manning n (concrete 0.015–0.02, sand bed 0.025–0.035, gravel bed 0.035–0.05, vegetated floodplain 0.05–0.1; Chow's tables[^chow59]) |

**Where to look when revising the defaults**

- For the channel roughness, prefer the n used in the river
  administrator's backwater computations (river improvement plans,
  inundation-mapping reports); otherwise read it from the bed material and
  vegetation with Chow's tables[^chow59].
- The shape exponent p_sect_m can be fitted from surveyed cross-sections
  as the depth–width relation $`B \propto h^{m}`$ (0 for a rectangle, 1 for
  a triangle).

## 6. Verification cases

- [test/bendloss](../../../test/bendloss/en/README.md): in a one-cell-wide channel, compares the depth under lateral inflow with the theory of spatially varied flow (judged) and the artificial loss at 90° bends with a straight channel (displayed). Uniform flow in subgrid-width and diagonal channels and with the opening correction are experiments outside Run.sh, with no judgement.
- [test/chichibu](../../../test/chichibu/en/README.md): real-terrain examples comparing channel masks, roughness, width and levee settings through flood-wave behaviour.
- [test/wallpond](../../../test/wallpond/en/README.md): a test with a still pond behind the virtual walls of straight and 45° channels, judging that the channel level agrees with the runs whose landside behind the walls is dry and with a resolved levee (that the advection term does not count the cells behind the wall).
- [test/wallflow](../../../test/wallflow/en/README.md): a test judging that the overflow of levees, seawalls and paddy ridges that differ in direction and width of the river, and the velocity in the cells next to them, equal the values of the overflow formula per unit length of the wall. It also judges the width of breaches, leakage across rivers joined only at corners, and the oscillation of the levels on the two sides of a deeply submerged wall (§1, §4). It also checks that runs with breaches and with a section shape, saved and restarted on the way, agree with the uninterrupted runs (§3, §4).
- [test/breachflow](../../../test/breachflow/en/README.md): a test judging that the flow through fully breached levees agrees with the free-overflow formula and with the energy equation of the flow over a step, and that sediment passes as in a channel without a levee. It also compares the volume released by a breach along a river with a run in which the levee is terrain (§4).
- [test/sliver](../../../test/sliver/en/README.md): a test judging that the channel level of a 45° one-cell channel and an axis-aligned two-cell channel agrees with and without added channel cells 0.01 m wide (that a cell of extremely small width counts as outside the domain in the reassignment of openings and the conveyance ratio).
- [test/bankhalo](../../../test/bankhalo/en/README.md): a test in a closed box with a levee-lined channel, judging that the levels of both banks become equal over a deeply submerged levee and that the result agrees with one rank even when an MPI band boundary crosses the channel (the overflow cap of §1).
- [test/gwwidth](../../../test/gwwidth/en/README.md): a test of the exchange of water between channel-width cells and groundwater and the conduit layer, judging that the volume exchanged is conserved and matches the rain total and a control without a channel width.
- [test/gwsect](../../../test/gwsect/en/README.md): exchange of water between cells with a section shape and groundwater (seepage, infiltration), the conduit layer and snowmelt; checks that the total storage of a closed valley is conserved and that the concentration of a rain tracer stays at 1.
- [test/crossing](../../../test/crossing/en/README.md): a grade-separated crossing of rivers with levees (bank0) joined by a culvert; checks the depth at the crossing, the discharge law and conservation of water.
- [test/stg](../../../test/stg/en/README.md): a check that writing ENC settings such as fn_channel on the legacy STG grid stops the run at start-up.

## 7. Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. As a guide when comparing with
results run earlier, the main changes in the channel chapter are listed (newest first). "Settings that reproduce earlier
results" state the defaults before that date explicitly; changes with an empty cell cannot be undone by settings.
Changes to the advection term
that concern channels (`f_advection_lateral` and others) are in the table of §9 of the
[advection term](advection.md), and changes to the transfer of blocked openings (`f_opening_dynamic`) in the table of
§11 of the [passage-width adjustment](passage_width.md). The development record (developer.md) is in Japanese.

| Date | What changed | Effect on the results | Settings that reproduce earlier results | Development record |
|---|---|---|---|---|
| 2026-12-24 | Levees and seawalls that reach a lateral Neumann edge (type 3) also hold water and bed load back on the boundary faces of the edge (the overflow is set by the formula of the wall; §1) | Runs in which a levee (`fn_bank`, `bank0`) or a seawall (`fn_seawall`, `seawall0`) reaches a type 3 edge. Before, water passed round to the other side of the wall at the edge even when its level was below the crest (in a trial with a seawall nine cells long and the sea 0.5 m below the crest, 22 m³ per metre of wall within 40 s; with a level 1 m above the crest the overflow was 1.7 times as large). Runs in which no cell at a type 3 edge has a wall on its sides do not change | | §220 |
| 2026-12-24 | Edges of a breach whose crest has come down to the ground on both sides are solved by the shallow-water equations with the discharge capped at that of the free overflow, instead of a weir formula with the input ground as the crest. The floor is the present ground, and sediment passes (`f_br_flow = 1`; §4) | Runs with breaches (`&list_channel_breach`) that have sites whose remaining fraction becomes 0. Runs with a moving bed change greatly: before, the sediment from the river piled up on the river side of the breach, and the discharge was 0.63 times the observation under the conditions of the full-scale experiment and 0.46 times that of a resolved levee in the river with a low bed (now 1.01 and 0.96 times). In runs with a fixed bed the discharge changes by about 2 % (the peak of the supplement of examples/levee_breach from 135 to 133 m³/s), and on a low, enclosed landside the largest discharge grows by 4 % | `f_br_flow = 0` | §226 |
| 2026-12-23 | The floor of a breach (§4), and whether the depth of the section shape is measured from the levee crest (§3), are set by the input ground (`fn_z`) instead of the ground at the moment the run starts | Runs that start from a saved state when the ground moved before the save and the run uses a breach (`&list_channel_breach`) or a levee with a section shape (`p_sect_m` > 0). In a restart (`f_state_restore = 1`) these were set again from the ground at the time of the save, so the run did not agree with the uninterrupted run (the virtual-wall run with bed load of §4, saved at 80–120 min and restarted: the total discharge through the breach grew by 7–27 %, and by 33 % with the movable soil limited to 0.5 m; the section shape differed only when the bed was above the crest at the time of the save). In runs that use a saved state as the initial condition (`f_state_restore = 2`), the floor of the breach changes from the inherited ground to the input ground. Runs that do not use a saved state do not change | | §7.11 |
| 2026-12-23 | The velocity in the cells beside a wall also counts the part of the wall carried by an axis edge that exceeds its passage width (§1) | Runs in which water overflows walls: the velocity in the cells beside walls that end at the edge of the domain and beside rivers one cell wide joined only at corners, and what is computed from it (advection, sediment, drifting objects, trees and so on). Before, in versions after the change in the next row, the overflow was right but the velocity was 0.41 times the right value on a grid one row wide, 0.59 to 0.74 times in the end rows of a wall and 0.74 to 0.81 times at the corners of a river | | §211 |
| 2026-12-23 | The discharge over walls (levees of channels, seawalls, ridges of paddy plots) is multiplied by the length of the wall carried by the edge instead of its passage width (§1). The diagonal edges between land cells that cross a river one cell wide joined only at corners are closed. The diagonal edges at both ends of a breach open only over the half on the side of the breach (§4). The cap on the discharge of one step is relaxed from the amount that halves the level difference to the amount that removes it, and applies to seawalls too | Runs in which water overflows levees (`fn_bank`, `bank0`), seawalls (`fn_seawall`, `seawall0`) or ridges (`fn_pd_plot`), runs with breaches, runs in which a river with levees is joined only at corners, and runs that drain through walls (forced drainage, `f_bank_mode = 2` and `f_seawall_mode = 2`; flaps in seawalls, `f_seawall_mode = 1`). Before, the overflow was, per unit length of the wall, 1.17–1.31 times the value of the formula (0.88–1.24 times for rivers one cell wide joined only at corners, 1.8–2.1 times for seawalls whose sea is computed). The discharge of a breach was 1.58 / 1.21 / 1.07 / 0.97 times that of a resolved levee (breaches 1 / 2 / 3 / 5 cells wide in the supplement of examples/levee_breach, time step 0.5 s) and rose to 1.80 / 1.46 / 1.31 / 1.18 times with 0.25 s. The flow through flaps in seawalls was 1.5–1.6 times the flow without a wall. Where a river was joined only at corners, water below the crest passed to the other bank (25 % in 100 s for the river at 26.6° in test/wallflow). The two can be compared in [test/wallflow](../../../test/wallflow/en/README.md) | `f_wall_length = 0` (`&list_enc`) | §203 |
| 2026-12-19 | The default of the coupling of the diagonal edges of a breach, `f_br_diag`, changed from 0 to 1 (§4) | Runs that use breaches (`&list_channel_breach`) without writing `f_br_diag`. Before, only the site edges dropped and the diagonal edges between neighbouring sites and at both ends of the opening stayed walls, so the discharge through the breach was 0.37–0.44 times that of a resolved levee (breaches 1–5 cells wide in the supplement of examples/levee_breach; now 0.96–0.98 times) | `f_br_diag = 0` | §184 |
| 2026-11-27 | The dynamic reassignment of openings and the conveyance ratio count a channel cell whose width is below 5 % of the width (capped at the face length) of the cell it is compared with as outside the domain (§2) | Runs with a channel width that includes cells of extremely small width (slivers), such as widths made without a cutoff of the covered fraction. Before, slivers also counted as open openings and the channel carried more (in the oblique rivers without a cutoff in examples/coarse_channel, the median of conveyance width ÷ river width was 0.80 / 0.93 / 0.93 for rivers 1.2 / 2 / 3 cells wide; now 0.95 / 0.96 / 1.00. In test/sliver the difference in level when the slivers were added was 1,216 mm for the 45° channel and 329 mm for the axis-aligned channel; now 0.7 mm and 17.5 mm). Runs whose widths are all at least 5 % of the compared cell do not change | | §137 |
| 2026-11-24 | In MPI parallel runs, the cap on the overflow of deeply submerged levees (§1) reads the effective area factor of the neighbouring cell across a band boundary at its value in the current step | Runs that combine levees with a channel width, a section shape or porosity changed by building collapse, run with MPI on 2 or more processes. Before, levee edges at a band boundary read stale values and the results did not match the serial run (with 2 and 4 processes in test/bankhalo, water levels differed by up to 1×10⁻⁴ m and velocities by up to 0.058 m/s). Serial results do not change | | §128 |
| 2026-11-04 | In cells with a section shape σ, the water exchanged with processes outside the shallow-water flow (infiltration and seepage of groundwater, the conduit layer, pore water of landform change, melt water of snow and glaciers, etc.) is handled as volume (§3) | Runs that combine a section shape with groundwater, the conduit layer, landform change, snowmelt and the like. Before, seepage and melt raised the surface volume by only $`\sigma(h)`$ times the water and the rest was lost, and infiltration handed the ground $`1/(m+1)`$ of the volume removed (while the depth was below D) | | §26.2 |
| 2026-11-03 | In channel-width cells, water moved from the subsurface to the surface is converted to depth on the plane of the channel (1/wfrac times; [subgrid channel width in the chapter](channel.md#subgrid-channel-width)) | Runs that combine a channel width with groundwater, the fresh/salt two-layer model, landform change or the conduit layer. Before, the volume released to the surface shrank to wfrac times and the rest was lost, and the concentration of spring water looked 1/wfrac times higher (in the closed valley of test/gwwidth, the total water after the rain went from 50.8 mm to 22.1 mm in 6 hours) | | §26.1 |
| 2026-10-22 | The faces between channel-width cells and the sea cells of the sea mask (fn_sw) get the same conveyance cap as channel–channel edges (treated as a channel of the same width continuing into the sea; §2) | Runs in which a channel with a width flows into the sea of the sea mask. Before, the river-mouth face flowed with the cell width and drained a narrow channel slightly faster (in a trial with a channel 3 m wide flowing into a sea at tide level 0 on a grid with Δx = 10 m, the domain storage (S in `Log.txt`) after 5 minutes was 0.002614 m; now 0.002636 m, closer to the 0.002792 m of the same channel flowing to an open edge boundary. The difference is small because the drainage is set by the conveyance of the upstream channel–channel edges) | | §18 |
| 2026-10-13 | The default of the levee height datum `f_bank_datum` from 0 (bed) to 1 (ground of the landside cell) (§1) | Runs that give levees (`fn_bank`, `bank0`) without writing `f_bank_datum`. Before, the crest was bed + height, so a levee as high as the channel incision had its crest at the landside ground, and the whole length overflowed once the water level passed the ground (incision 3 m and levee 3 m in examples/levee_breach) | `f_bank_datum = 0` | §17 |
| 2026-10-04 | Levees are walls only on edges whose crest is above the ground on both sides (lower edges are solved by the shallow-water equations as a step of the ground), and the overflow discharge of deeply submerged levees is capped so that one step closes at most half the level difference between the two sides (§1) | Runs with levees that have edges whose crest is at or below the ground (zero-height levees, crests given as absolute elevations, aggregation by the mean or minimum of the ground), and runs in which levees are deeply submerged. Before, the weir formula, which has no inertia, reversed the flow direction every other step in deep water (in a trial run of Chichibu, the level of a channel cell by a levee sunk in the pond at the outlet moved by 9.16 m per step on average; now 0.0015 m), and zero-height levees could diverge within an hour | | §68.25, §68.29 |
| 2026-10-04 | When channel-width cells touch a free-outflow or long-wave-radiation edge, the open boundary faces are treated as the same channel continuing outward, and the total outflow matches the channel width. The outlet flux of the end cell is set by the velocity of the upstream channel and the channel direction (§2) | Runs in which a channel whose width (`fn_width`) is narrower than the face length ends at a free-outflow or long-wave-radiation edge. Before, the boundary faces passed the discharge of the natural width (in an axis-aligned channel 4 m wide in test/bendloss, the depths of the last 3 cells were 3.05 / 3.14 / 0.36 m; now the Manning uniform-flow depth of the interior, 2.380 m), and a diagonal channel ending diagonally at an edge diverged in 1.6 s | | §68.26, §68.28, §68.30 |
| 2026-10-04 | In cells with a section shape σ, the transition depth D follows bed change as "crest − bed", and transported quantities (suspended sediment, water quality, salt, driftwood, debris) use the concentration column quantity ÷ $`v_h`$, so that they move at the speed of the water. Entrainment and deposition of suspended sediment are multiplied by the wetted-width fraction σ(h) (§3) | Runs that combine a section shape with processes that move the bed (landform change, glaciers, lava and the like) or with transported quantities. Before, D stayed at the value set by the initial bed, and quantities moved slower than the water and accumulated in section-shape cells (in pure advection of suspended sediment in test/bendloss, the column quantity in the section-shape reach was 0.00200 m; now 0.00110 m, matching the inflowing sediment discharge) | | §26 |
| 2026-10-04 | The face flux of a section shape σ is based on the cross-sectional area ($`u\,v_h`$), and the conveyance width is no longer multiplied by σ(h) (§2, §3) | Runs with a section shape. Before, the conveyance was overestimated by a factor of (m + 1) relative to the storage (1.5 for m = 0.5), and runs could diverge at drops and free outflow | | §68.28 |
| 2026-10-03 | A subgrid channel width (`fn_width`) without a specified levee (`fn_bank`, `bank0`) has no wall (natural banks; §2) | Runs that use a channel width without a levee. Before, a zero-height levee (a wall whose crest is the ground of the floodplain) was placed automatically, so on natural banks whose hillslope is above the crest its weir overflow became a drop flow and could diverge (within 1–2 hours in trial runs of Chichibu) | `bank0 = 0`, `f_bank_datum = 1` | §68.24 |

The § numbers of the development record are sections of docs/developer.md.

## References

[^dorst87]: Dorst, L. and Smeulders, A. W. M. (1987): Length estimators for digitized contours. *Computer Vision, Graphics, and Image Processing*, 40(3), 311–333. doi:10.1016/S0734-189X(87)80145-7. (a comparison of ways to measure the length of lines on a grid; counting 1 for each step along an axis and √2 for each diagonal step always overestimates)
[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (tables of Manning's n; critical flow and broad-crested weirs)
[^honma40]: Honma, M. (1940): Coefficient of discharge of low overflow weirs. *J. Jpn. Soc. Civil Eng.*, 26(6), 635–645; 26(9), 849–862 (in Japanese). (Honma formula; coefficients 0.35 and 0.91)
[^sayama12]: Sayama, T., Ozawa, G., Kawakami, T., Nabesaka, S. and Fukami, K. (2012): Rainfall–runoff–inundation analysis of the 2010 Pakistan flood in the Kabul River basin. *Hydrological Sciences Journal*, 57, 298–312. doi:10.1080/02626667.2011.644245. (the RRI model: a cell with a channel holds two water levels, the slope and the channel)
[^rifai19]: Rifai, I., El kadi Abderrezzak, K., Erpicum, S., Archambeau, P., Violeau, D., Pirotton, M. and Dewals, B. (2019): Flow and detailed 3D morphodynamic data from laboratory experiments of fluvial dike breaching. *Scientific Data*, 6, 53. doi:10.1038/s41597-019-0057-y. (laboratory experiments on overtopping breaches of sand levees; open data of the discharge, the water level and the topography of the breach)
[^hecras]: U.S. Army Corps of Engineers, Hydrologic Engineering Center: *HEC-RAS 2D User's Manual*, version 6.5, Hydraulic Structures Inside of 2D Flow Areas. https://www.hec.usace.army.mil/confluence/rasdocs/r2dum/6.5/development-of-a-2d-or-combined-1d-2d-model/hydraulic-structures-inside-of-2d-flow-areas (whether to use the weir formula or the two-dimensional equations at structures inside a two-dimensional computation)
[^kakinuma14]: Kakinuma, T. (2014): *Study on the breach mechanism of levees in alluvial-fan rivers and its quantitative evaluation* (the title is translated here). Doctoral thesis, Hokkaido University (in Japanese). doi:10.14943/doctoral.r6920. (full-scale breach experiments in the Chiyoda Experimental Channel of the Tokachi River, and computations)
[^schalk97]: Schalk, G. K. and Jacobson, R. B. (1997): *Scour, sedimentation, and sediment characteristics at six levee-break sites in Missouri from the 1993 Missouri River flood*. U.S. Geological Survey Water-Resources Investigations Report 97-4110. (surveys of the depth, width and volume of the scour at levee breaks)
[^jacobson97]: Jacobson, R. B. and Oberg, K. A. (1997): Geomorphic changes on the Mississippi River flood plain at Miller City, Illinois, as a result of the flood of 1993. *U.S. Geological Survey Circular*, 1120-J. https://pubs.usgs.gov/publication/cir1120J (measured width and discharge of the breach of 1993, and surveys of the scour and the deposits)
