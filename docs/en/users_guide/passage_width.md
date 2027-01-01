# Passage-width adjustment -- why the eight-direction passage widths are adapted to the situation, and what it buys (supplement to the shallow water chapter)

> English mirror of docs/users_guide/passage_width.md. The Japanese file is the master copy.

[Back to the shallow water chapter](swflow.md) | [Back to the user's guide index](../users_guide.md) | [ENC grid and time integration](encgrid.md) | [Choosing the diagonal share d](diagratio.md)

The ENC grid sets virtual **passage widths** for four axis edges and four
diagonal edges on top of a rectangular raster. Where everything
around a cell is open, this split carries the flow correctly as it is; but
where some directions are blocked -- walls, high dry banks, the edge of the
computational domain, one-cell-wide channels -- the share of the blocked
directions has to be handed back to the open directions. This is the
**reassignment**. The rule that measures where, and how much, a direction is
blocked has the options 0 to 4 of `f_opening_dynamic` (the default is 3; §5).
How to choose the split itself (the share $`p_d`$ by which a side is
divided between the normal edge and the diagonal edges) is in
[Choosing the diagonal share d](diagratio.md) (for how the two relate, see
[ENC grid and time integration](encgrid.md) §2).

This matters particularly in ENCflow because the channels are not solved
separately with a one-dimensional channel model but are represented on the
raster as they are. A river narrower than a cell becomes a one-cell-wide
channel, and since the banks block its diagonal openings, its conveyance is
decided by how the passage widths are handled (§3.1). Representing channels
on the raster has advantages. Subgrid channels narrower than a cell
(`fn_width` in [channels](channel.md)) and resolved channels wider than a
cell are handled seamlessly by the same formulation, without switching
models. Geomorphic change in which the position and shape of the channels
themselves change -- the development of meandering rivers, the formation of
river deltas -- can also be computed directly, as an outcome of the raster
terrain and the flow ([examples/meander](../../../examples/meander/en/README.md),
[examples/delta](../../../examples/delta/en/README.md)). It also has costs. A
channel network finer than a cell (how confluences and bifurcations connect,
the separation of channels running close together), which a one-dimensional
channel model can specify explicitly, cannot be represented exactly (the
limits of accuracy in §2 of the [channel models page](channel_models.md)).
And carrying channels correctly on the raster needs situation-specific
corrections such as the reassignment of passage widths. The way of measuring
what counts as blocked is fitted to assumed situations such as banks, walls
and slopes, so the conveyance is biased in terrain and flows that do not fit
them (§5 compares the ways of measuring; §7 lists the known biases).

This page summarizes the discussion around the passage-width adjustment for
users -- why the adjustment is
needed, how blockage is measured, and what was learned. It then takes the
view that adjusting the passage width per direction is not "extra work that
a 4-neighbour grid does not need" but "a means of passing terrain smaller
than a cell on to the flow", and presents, with the verification numbers and
the limits, the view that **even a coarse grid can represent one-cell-wide
terrain with the correct conveyance; that is, the effective resolution is
higher**.

The equations are in [ENC grid and time integration](encgrid.md) §2 and §4,
the list of settings in the [shallow water chapter](swflow.md), and the
levee and channel-width side in the [channel models page](channel_models.md).
The master records of the design and verification are developer.md (§18,
§68.8 to §68.44, §84.7, §89.4, §231, §232) and [docs/opening_plan.md](../../opening_plan.md)
(both in Japanese). The page is for intermediate to advanced users and
developers; if you compute with the defaults, §1 and §8 are enough.

**Contents**

1. [Key points](#1-key-points)
2. [Virtual passage widths in eight directions](#2-virtual-passage-widths-in-eight-directions)
3. [When a direction is blocked -- why the adjustment is needed](#3-when-a-direction-is-blocked----why-the-adjustment-is-needed)
4. [Reassignment -- handing blocked shares back to open directions](#4-reassignment----handing-blocked-shares-back-to-open-directions)
5. [How to measure "blocked" -- 2 and 3](#5-how-to-measure-blocked----2-and-3)
6. [What the adjustment means -- the view of effective resolution](#6-what-the-adjustment-means----the-view-of-effective-resolution)
7. [Limits and known biases of the adjustment](#7-limits-and-known-biases-of-the-adjustment)
8. [Choosing and checking](#8-choosing-and-checking)
9. [Related parameters](#9-related-parameters)
10. [Verification cases](#10-verification-cases)
11. [Changes that altered results (for comparing with earlier versions)](#11-changes-that-altered-results-for-comparing-with-earlier-versions)

<a id="summary"></a>

## 1. Key points

- The ENC grid splits each side of a cell into three parts: the middle is
  the passage width of the normal (axis) edge, and the two ends belong to
  two diagonal edges. By default all eight widths are $`0.414\Delta`$ (§2).
- If all eight directions are open, this split carries a uniform flow in any
  direction correctly and no adjustment is needed. If a direction is
  blocked, the conveyance of its share is lost (64 % of Manning in a
  one-cell-wide channel; §3).
- Handing the blocked share back, up to the natural width, to the open edges
  that share the same side is the reassignment (§4). Levees are handled
  statically (`f_bank_opening`), terrain and water level dynamically at
  every step (`f_opening_dynamic`).
- The hard part is how to measure "blocked". A channel with high banks on
  both sides must be told apart from the upslope side of a uniform slope
  (part of a plane, blocking nothing). The default 3 measures the **rise of
  the blocking cell's ground above the local plane** (§5).
- At the corners of an opening a few cells wide in a wall (a gate, a breach,
  a gap between buildings) the opposite happens: a diagonal edge takes a
  short cut across the corner, and the discharge comes out too large. 4 is 3
  plus a rule that closes this edge (§5.4).
- With this adjustment, one-cell-wide channels, rows along walls, thin flows
  on steep slopes, breaches and the like are represented with the correct
  conveyance whatever their orientation. A 4-neighbour grid cannot represent
  them without a finer grid (a one-cell-wide channel running diagonally is
  not connected at all) (§6).
- The reassignment is a subgrid rule of ENCflow's own, with known biases
  such as the longshore current along a uniform beach (§7). How to choose
  the settings is in §8.

<a id="virtual-widths"></a>

## 2. Virtual passage widths in eight directions

![Split of the passage widths, reassignment, and how blockage is measured](../../figs/passage_width_en.svg)

**Figure 1:** (a) How a side is split: the middle goes to the normal edge, the ends to the diagonal edges. (b) A one-cell-wide valley running diagonally: on a 4-neighbour grid the cells touch only at a corner and the flow is cut; on the ENC grid the diagonal edges connect them. (c) A one-cell-wide channel: with high banks the diagonal edges carry nothing and only the $`0.414\Delta`$ of the axis edge remains. The reassignment restores the whole side (natural width $`\Delta`$). (d) Measuring blockage: 2 counts how much the blocking cell is higher than the cell itself, so the upslope side of a uniform slope also counts as a wall. 3 measures the rise above the local plane: 0 on a slope, the same as 2 at a bank.

### 2.1 Splitting a side into three

A raster cell touches its neighbours only through its four sides; it touches
a diagonal neighbour at a single corner point. The ENC grid splits each side
into three parts and assigns the middle $`(1 - p_d)`$ to the normal edge of
that side and the two ends, $`p_d/2`$ each, to the diagonal edges that go
around those corners (Figure 1(a))[^tada26].

```math
L_{\text{axis}} = (1 - p_d)\,\Delta,
\qquad
L_{\text{diag}} = \frac{p_d}{2}\sqrt{2}\,\Delta
```

$`p_d`$ is `p_diagratio`; with the default $`2/(2+\sqrt2) \approx 0.586`$ all
eight widths are $`0.414\Delta`$ (for what this value means and its trade-offs
with other criteria, see [choosing the diagonal share d](diagratio.md)). The passage width of a diagonal edge is the
length of the end parts of the two sides at the corner, projected onto the
direction normal to the diagonal. In other words, a diagonal passage width
is not a face that exists in the raster but **a virtual width made by lending
part of the sides to the diagonal flow**. $`p_d = 0`$ lends nothing to the
diagonals and corresponds to a 4-neighbour grid.

The original paper[^tada26] regards the cell as a virtual octagon with its
corners cut off and calls $`L_k`$ the length of its sides (side length). The
diagonal sides are the cut corners, and their projections onto the x and y
axes, $`L_{k,x}`$ and $`L_{k,y}`$, are the end parts $`(p_d/2)\Delta`$ above.
This guide calls the quantity the **passage width** and keeps it apart from
physical widths such as the channel width and the water-surface width, and
from the effective flow width of river engineering practice (the terms are
matched in [ENC grid and time integration](encgrid.md) §2).

The eight widths add up to $`3.31\Delta`$, which differs from the perimeter
$`4\Delta`$. Still, the weights of the cell-velocity reconstruction sum to 1,
so a uniform flow with everything open is carried correctly in any direction
([ENC grid and time integration](encgrid.md) §4). On flat open water with
everything open, the blockage ratio (§4.3) is 0, the reassignment does
nothing, and the result is bit-identical to a run without reassignment.

### 2.2 Natural width

On this page, the passage width that a flow in a given direction should have
through a cell is called its **natural width**: the area of the cell divided
by the length of the path across the cell in that direction.

| Direction | Natural width | Default passage width | Passage width / natural width |
|---|---|---|---|
| Axis (east-west, north-south) | $`\Delta`$ (side length) | $`0.414\Delta`$ | 0.41 |
| Diagonal | $`\Delta x\,\Delta y/\Delta r = 0.707\Delta`$ | $`0.414\Delta`$ | 0.59 |

Where everything is open, a flow in a given direction is carried jointly by
the edge in that direction and the edges of the neighbouring directions that
share the same side (for a diagonal, the same corner), and together they make
up the natural width (for a uniform flow along an axis, as fractions of the
side, $`0.414 + 2 \times 0.293 = 1`$). When a sharing partner is blocked, its
part becomes a shortfall of conveyance.

<a id="why-adjust"></a>

## 3. When a direction is blocked -- why the adjustment is needed

### 3.1 One-cell-wide channels

Take a one-cell-wide channel running along an axis, with high dry ground on
both banks. The diagonal neighbours are bank cells, so the diagonal edges
carry no flow and only the middle $`0.414\Delta`$ of the side can be used
(left of Figure 1(c)). The same discharge passes through 0.414 times the
width, so the edge velocity becomes $`1/0.414 = 2.4`$ times the cell velocity
and the friction becomes excessive.

- The uniform-flow depth is 30 % deeper than the Manning value (1.789 m
  against 1.373 m) and the conveyance is 64 % of Manning
  ([test/bendloss](../../../test/bendloss/en/README.md),
  [test/uniflow](../../../test/uniflow/en/README.md)).
- In a one-cell channel running diagonally (8-connected), the axis
  neighbours are blocked, the passage width is 0.59 of the natural width, and
  the uniform-flow depth is 17 % deeper (test/bendloss).
- Momentum-conservative advection (the default scheme 3) transports momentum
  through differences of the edge velocity. The 2.4-fold velocity amplifies
  acceleration and deceleration: in a dam break in a one-cell-wide channel
  the bore lagged the Stoker analytical solution[^stoker57] by 36 % (with
  reassignment +1.1 %, about the same as in a wide channel;
  [test/dambreak](../../../test/dambreak/en/README.md)).

### 3.2 Rows along walls

Even in a channel several cells wide, the rows next to the banks lose the
diagonal edges on one side. In a channel five cells wide, the velocity in
the bank rows was 0.80 of the interior rows and the depth 1.04 times the
uniform-flow depth (test/uniflow). In the meandering-channel examples,
without reassignment the flow at the bank toe comes out weak and the outer
bank erodes only slowly (developer.md §84.7).

### 3.3 Difference from a 4-neighbour grid

On a 4-neighbour grid each side of a cell belongs to exactly one neighbour.
If that neighbour is blocked the side is closed; if it is open the whole
side carries flow. Nothing is lent or borrowed, so this kind of adjustment
problem does not arise. In exchange, cells that touch only at a corner are
not connected: a one-cell-wide valley running diagonally is cut at the cell
corners (Figure 1(b)). Connecting it requires redrawing the valley as a
4-connected staircase (a 90° turn at every cell, and a path $`\sqrt2`$ times
longer) or a finer grid.

The ENC grid connects eight directions by lending part of the sides to the
diagonals. In exchange, when the cell a share was lent to is blocked, it has
to decide where that share goes back. **The need for adjustment is the
other side of being connected in eight directions.**

<a id="reassignment"></a>

## 4. Reassignment -- handing blocked shares back to open directions

### 4.1 Rule

A blocked share is handed back, up to the natural width, to the open edges
that share the same side (right of Figure 1(c); Figure 2).

![Amount of the reassignment and the blockage ratio](../../figs/passage_width_reassign_en.svg)

**Figure 2:** Amount of the reassignment and the blockage ratio (values for the default $`p_d = 0.586`$). (a) Axis edge: according to $`n_b`$, the blocked fraction of the diagonal links through the corners at the two ends of the side, the end shares of $`0.293\Delta`$ each go back to the axis edge: $`0.707\Delta`$ in a row along a wall and the whole side $`\Delta`$ in a one-cell-wide channel. (b) Diagonal edge: according to $`m_b`$, the blocked fraction of the side cells p and q, $`0.146\Delta`$ goes back per cell; with both sides blocked the width is the diagonal natural width $`0.707\Delta`$. (c) Blockage ratio $`s`$: the fraction of the cell's water column below the ground of d. It is 1 until the water surface reaches the ground of d and then falls continuously as $`dz/h_c`$.

- **Axis edges**: with $`n_b`$ (0 to 2; the average seen from the two end
  cells of the edge) the blocked fraction of the diagonal shares at the two
  ends of the side, the passage width becomes
  $`L_{\text{axis}} + n_b\,(p_d/2)\,\Delta`$. In a one-cell channel blocked
  on both banks, $`n_b = 2`$ and the passage width is the whole side
  $`\Delta`$ (natural width).
- **Diagonal edges**: with $`m_b`$ (0 to 2) the blocked fraction of the two
  side cells shared by the two end cells, the passage width becomes
  $`L_{\text{diag}} + m_b\,(0.707\Delta - L_{\text{diag}})/2`$. In a diagonal
  one-cell channel blocked on both sides it is the diagonal natural width
  $`0.707\Delta`$.

Only the blocked part is handed back, and the natural width is never
exceeded. The weights still sum to 1, so the cell-velocity reconstruction
needs no extra correction. The rule is ENCflow's own (developer.md §18,
§68.11, §68.14).

### 4.2 Which mechanism handles what

| Mechanism | Target | How blockage is decided | Setting |
|---|---|---|---|
| Static opening correction | openings on the channel side blocked by levees (virtual walls) | whether there is a wall (once, at initialization); next to a breach that has failed down to the ground, handed back for the part that is open | `f_bank_opening` (&list_channel; default 1) |
| Dynamic reassignment | openings blocked by terrain and water level (high dry banks, outside the domain, invalid cells) and, of the openings blocked by walls (virtual walls), those on the landside of levees and on both sides of seawalls and of the ridges of paddy plots | blockage ratio $`s`$ (0 to 1) from the depth and ground at every step; 1 behind a wall | `f_opening_dynamic` (&list_enc; default 3) |
| Corner rule | diagonal edges that cut the corner of a wall (corners of the openings of gates, breaches and gaps between buildings). The walls are what the dynamic reassignment above counts as blocked (it does not act at breaches in virtual walls) | weight $`c`$ of cutting a corner (0 to 1), from the blockage ratios at every step (§5.4) | `f_opening_dynamic = 4` |
| Subgrid channel width | channels narrower than a cell | conveyance cap and storage area fraction from the width $`W`$ | `fn_width` (&list_channel). On edges that involve a width cell, the dynamic reassignment is limited to channel-to-channel edges (to avoid a double correction). A channel cell of extremely small width (below 5 % of the width it is compared with) counts as outside the domain in the reassignment and the conveyance ratio (§4.3) |
| Diagonal linkage of breaches | the diagonal openings of a breach (at both ends, the half on the side of the site) | follows the lowering of the crest at the breach sites | `f_br_diag` (&list_channel_breach; default 1) |

The discharge over walls (levees, seawalls, ridges of paddy plots) is set by the overflow formula and is not subject to
the reassignment. Its width is not the passage width either, but the length of the wall carried by the edge
(`f_wall_length`; [channel models page](channel_models.md#length-of-the-wall-and-passage-widths-of-the-edges)).

With the default settings, where the first two mechanisms of the table work together, a row next to a wall has the same conveyance as
the interior rows on either side of the wall, whether or not there is water behind it
([test/uniflow](../../../test/uniflow/en/README.md)). The settings that leave openings beside a wall blocked are in §7.

Blockage by terrain is not put into a static table because, when the
landside floods, the diagonal flow comes back and would be counted twice
together with the statically reassigned share (developer.md §18). The
dynamic reassignment varies the blockage ratio continuously with the water
level.

### 4.3 Blockage ratio

Let $`d`$ be the cell that may block (for an axis edge, the diagonal
neighbours at the two ends of the side; for a diagonal edge, the side cells)
and $`c`$ the cell itself. The blockage ratio is the fraction of the cell's
water column that lies below the ground of $`d`$ (the definition of value 2;
Figure 2(c)).

```math
s = \mathrm{clamp}\!\left(\frac{z_d - z_c}{h_c},\ 0,\ 1\right)
```

If the water surface is below the ground of $`d`$, $`s = 1`$ (fully
blocked); if the water surface rises above that ground, the diagonal edge
carries the excess and the blockage is partial; if $`d`$ is lower, $`s = 0`$.
It is a continuous function of the water level, so there is no flicker at a
threshold, no history and no extra parameter. Outside the domain and invalid
cells give 1, sea cells 0. A cell behind a wall (levee, seawall or ridge of a
paddy plot) gives 1 whatever its water level and ground, so the share blocked by
the wall goes to the axis in the same way as outside the domain. There are two
exceptions.

- Seen from the channel side of a levee, the landside gives 0, so as not to hand
  back twice what the static opening correction already hands back.
- On edges across a wall whose flap gate (`f_bank_mode` or `f_seawall_mode` = 1) is
  open, the ratio is taken from the terrain and water level alone, as without the
  wall, because the water flows as in a computation without the wall.

A breach that has failed down to the ground (`f_br_flow = 1`, the default) counts as
if the wall were gone: from either side of the wall, the ratio is taken from the
terrain and water level alone. On the channel side, the share that the static opening
correction handed back is taken back as well, so where the whole wall has failed the
passage widths are the same as in a computation without the levee. The diagonal edges
at both ends of a breach open by only half, and the other half stays a wall. A breach
whose crest still remains, and any breach with `f_br_flow = 0`, counts as a wall,
because the discharge through it is set by the weir formula and it does not carry the
flow along the wall. Counting the cells behind a wall as 1 is ENCflow's own convention
(developer.md §134.9, §229, Japanese).

In computations with a subgrid channel width, a blocking cell $`d`$ that is a
channel cell of extremely small width counts as 1, the same as outside the
domain. This applies when both ends of the edge and $`d`$ are channel cells and
the width of $`d`$ is below 5 % of the narrower width of the two ends (capped at
the face length of that path). Cells that the channel edge only grazes at a
corner when the width is given from the covered fraction of a channel polygon
(slivers a few metres wide) are of this kind. The path through such a cell is
almost closed by its width cap, so counting it as open would keep its share of
the passage width from being handed back to the edge and lower the conveyance
(by 10–20 % on oblique rivers whose mask has no cutoff of the covered fraction).
For the same reason, the normalisation of the in-channel velocity (conveyance
ratio) leaves out of its opening sums the edges to neighbours whose width is
below 5 % of the cell's own width. Channels of uniform width (one-cell-wide
line channels and 4-connected staircases) are unchanged. The 5 % is a value
specific to ENCflow (developer.md §137, Japanese).

The column $`h_c`$ is the depth of the flow: the water depth h in water-only
computations, and the flow depth h + hs when the sediment-flow model is active
(`f_debris` of [sediment and landform change](geomorph.md)), because the flow
surface is then z + h + hs.

<a id="blockage"></a>

## 5. How to measure "blocked" -- 2 and 3

The options 0 to 4 of the dynamic reassignment successively widen "the situations where the virtual passage widths
match the actual shape of the flow". 0 does no dynamic reassignment and only hands back, statically, the openings
blocked by levee walls (`f_bank_opening`). 1 hands back at the banks of the channel mask, 2 at all banks and along
walls, and 3 (the default) also tells banks from slopes. 4 adds to 3 a rule that closes the edges cutting the corner
of a wall (§5.4). 2 and 3 differ in how they measure "blocked".

### 5.1 Why 2 does not fit slopes

The blockage ratio of 2 counts how much higher the blocking cell's ground is
than the cell itself, $`z_d - z_c`$. On a uniform slope of gradient $`S`$ the
upslope diagonal neighbour is higher by $`S\Delta`$, so although nothing
blocks, it counts $`s = S\Delta/h`$ and hands the diagonal share to the axis.
The conveyance becomes too large, and the velocity and bed shear stress come
out too large. The rule of 2 is a measure meant for channels between high
banks, and it does not tell this apparent blockage on slopes apart.

Since $`s \approx S\Delta/h`$, the bias is stronger for steep slopes, shallow
flows and coarse grids ([docs/opening_plan.md](../../opening_plan.md) §1.3,
in Japanese).

| Setting | Typical values | $`S\Delta/h`$ |
|---|---|---|
| River with a gentle slope | $`S \approx 10^{-3}`$, $`\Delta \approx 10`$ m, $`h \approx 1`$ m | 0.01 (small effect) |
| Mountain stream | $`S \approx 0.02`$ to $`0.2`$, $`h \approx 0.1`$ to $`0.5`$ m, grid of a few m | 0.1 to 1 |
| Sheet flow on a hillslope during rain | $`h`$ of a few mm | saturates at 1 |

In sheet flow, $`s`$ stays saturated at 1 even on a finer grid, so the bias
of 2 does not decrease with grid refinement (the V-shaped catchment of §5.3).

### 5.2 How 3 measures

3 measures how much the blocking cell's ground rises above the local plane
(Figure 1(d), Figure 3). With $`o`$ the cell at the other end of the face, the minimum
of three quantities is taken as the blocking height.

```math
dz = \min\left(z_d - z_c,\ \ z_d - z_o,\ \ \kappa\right),
\qquad
s = \mathrm{clamp}\!\left(\frac{dz}{h_c},\ 0,\ 1\right)
```

- $`z_d - z_c`$: the same quantity as in 2. In a channel between high banks
  this is the minimum, and the value of 2 remains.
- $`z_d - z_o`$: the height seen from $`o`$, the other end of the face. $`d`$
  lies beside $`o`$, so a uniform longitudinal gradient gives 0 here.
- $`\kappa`$: the second difference across the face (for an axis edge
  $`z(o+b) + z(o-b) - 2z(o)`$ with $`b`$ the transverse neighbour; for a
  diagonal edge $`z_p + z_q - z_c - z_o`$ with $`p, q`$ the two side cells).
  It is 0 on a plane, so on planes tilted across the flow or oriented
  diagonally the blockage is also 0.

![The cells 3 uses for the blocking height](../../figs/passage_width_plane_en.svg)

**Figure 3:** The cells 3 uses for the blocking height, and how the three quantities compare. (a) The part of an axis edge seen from c: d is the diagonal neighbour of c and the cell beside o; $`\kappa`$ is the second difference across o (the numbers at the lower right of the cells are its coefficients). The part seen from o has the same shape with c and o swapped. (b) Diagonal edge: d is the side cell p or q, and $`\kappa = z_p + z_q - z_c - z_o`$. (c) The three quantities in sections. On a uniform slope and on a plane tilted across the flow the minimum is 0, and the apparent blockage counted by 2 disappears. In a channel between banks the minimum is $`H`$, and the value of 2 remains.

| Terrain | Blocking height in 2 | Blocking height in 3 |
|---|---|---|
| Flat | 0 | 0 |
| Uniform slope along the flow (upslope diagonal neighbour) | $`S\Delta`$ | 0 |
| Plane tilted across the flow (diagonal neighbour on the rising side) | $`S_y\Delta`$ | 0 |
| One-cell channel between banks of height $`H`$ | $`H`$ | $`H`$ |
| Bank of height $`H`$ on one side only (row along a wall) | $`H`$ | $`H`$ |
| Outside the domain, invalid cells, behind a wall | blockage ratio 1 | blockage ratio 1 |

When a cell used for $`\kappa`$ is outside the domain, invalid or sea,
$`\kappa`$ is not used and the height is the smaller of $`z_d - z_c`$ and
$`z_d - z_o`$. The decision does not fall back to that of 2, so a uniform
longitudinal slope is not counted as blockage even at the edge of the domain
or next to invalid cells. On a plane tilted across the flow, the blockage that
$`\kappa`$ would remove remains. There is
no additional state, communication or parameter. This rule is also
ENCflow's own (developer.md §68.41, [docs/opening_plan.md](../../opening_plan.md) §3,
both in Japanese).

### 5.3 Comparison of 2 and 3

| Test | Quantity | 2 | 3 |
|---|---|---|---|
| Steep uniform flow (T9; five cells wide, grid 1 m, depth 0.3 m) | $`\tau_b/\rho g h S`$ at the channel centre (slope 0.01, 0.05, 0.1, 0.2) | 1.014, 1.070, 1.141, 1.283 | 1.0000 to 1.0001 |
| Same | $`\tau_b/\rho g h S`$ in the columns along the walls | 1.006 to 1.120 | 0.9999 |
| Sheet flow (T10; slope 0.05, rain 100 mm/h) | local balance $`\tau_b/\rho g h S`$ (0° along the grid / 45° diagonal) | 1.34 to 1.38 / 1.29 to 1.34 | 0.96 to 0.99 / 0.95 to 0.99 |
| Uniform flow in channels one and five cells wide ([test/uniflow](../../../test/uniflow/en/README.md)) | difference of depth and velocity from Manning | 1e-3 or less | 2e-4 or less |
| Rainfall-runoff of a V-shaped catchment (v-shaped in [examples/benchmark](../../../examples/benchmark/)) | error of the outlet discharge from the theoretical value (grid 20, 10, 5 m) | 0.017, 0.027, 0.028 | 0.019, 0.020, 0.017 |

T9 and T10 are configurations of [test/rockinc](../../../test/rockinc/en/README.md).
The error of the V-shaped catchment is the root-mean-square error divided by
the peak discharge. Figure 4 plots the T9, T10 and V-shaped values of the table.

![Comparison of 2 and 3](../../figs/passage_width_compare_en.svg)

**Figure 4:** Comparison of 2 and 3 (values of the table above). (a) Steep uniform flow (T9): with 2, $`\tau_b/\rho g h S`$ departs from 1 as the slope steepens (1.283 at the channel centre at slope 0.2); with 3 it is 1.0000 to 1.0001. (b) Local balance of sheet flow (T10): the bars span the values at the points at flow lengths 10 to 50 m; 2 gives 1.29 to 1.38, 3 gives 0.95 to 0.99. (c) V-shaped catchment: the error of 2 grows with refinement (0.017, 0.027, 0.028); 3 gives 0.019, 0.020, 0.017. On the coarsest grid, 20 m, 2 has the smaller error.

- 3 matches uniform flow and the local balance regardless of the slope and
  the grid orientation.
- In the V-shaped catchment the error of 3 is about the same on every grid
  (0.019, 0.020 and 0.017 at 20, 10 and 5 m), and the rise comes at 40 min
  against the theoretical 39 min. With 2 the hillslope flow is too fast, the
  rise comes 1 to 2 minutes early at 37 to 38 min, and the error grows with
  refinement (0.017, 0.027, 0.028). On the coarsest grid, 20 m, 2 has the
  smaller error: 3 is not closer than 2 on every grid; the difference is that
  its error does not grow with refinement.
- In channels between high banks, 3 is nearly the same as 2.

<a id="corner-rule"></a>

### 5.4 4 -- closing the diagonal edges that cut the corner of a wall

2 and 3 deal with places where the diagonal path **is blocked**. At the corners of a narrow opening in a wall (a gate, a
breach, a gap between buildings) the opposite happens. The diagonal edge between cell A in front of the wall and cell B
in the opening is open, and water that has come along the wall takes a short cut across the corner into the opening
(Figure 5(a)). Real water cannot turn sharply at the corner; it leaves the corner and contracts as it passes the opening.
So the discharge through the opening comes out too large (for the size, see "The corners of narrow openings" in §7). 4
adds the following rule (the **corner rule**) to 3.

![The diagonal edge that cuts the corner of a wall, and the discharge coefficient of an opening](../../figs/passage_width_corner_en.svg)

**Figure 5:** The diagonal edge that cuts the corner of a wall, and the corner rule. (a) With 3, the water of A takes a short cut across the corner through edge A–B. (b) 4 closes A–B and moves its width to the axis edges A–Q and Q–B. (c) In the steps of a straight bank drawn on the grid, A′ beside P is just as high, so A–B stays open. (d) Discharge coefficient of steady flow through an opening of width b in a wall across a channel 5b wide ([test/gateflow](../../../test/gateflow/en/README.md)). Grey: shallow water solution on a fine grid.

**Recognizing the corner.** Of the two cells beside the diagonal edge A–B, let P be the blocked one and Q the open one, and
let A′ and B′ be the cells on the far side of A and B from Q (P is the midpoint of A′ and B′). With the blockage ratio
$`s_{XY}`$ of cell Y seen from cell X (measured as in §5.2), the weight $`c`$ (0 to 1) of cutting a corner is

```math
c = \max\{0,\ \min(s_{AP}, s_{BP}) - \max(s_{AA'}, s_{BB'})\}\;
\{1 - \max(s_{AQ}, s_{BQ})\}\;(1 - s_1 s_2)\;\min\{1,\ 10\,(1 - s_{AB})\}
```

- The first factor is how far P sticks out from the line through A′ and B′. In the steps of a straight bank drawn on the
  grid, on uniform slopes and in V-shaped valleys, A′ or B′ is blocked as much as P, so it is 0 (Figure 5(c)).
- The second is how open Q is.
- The third excludes the bends of one-cell-wide channels ($`s_1`$ and $`s_2`$ are the blockage ratios, seen from Q, of the
  cells on the far sides from A and from B). The loss of a bend is handled by `f_advection_bend` of the advection term.
- The fourth excludes edges between a channel and a bank higher than the water ($`s_{AB}`$ is the step between the ground of
  A and B ÷ the depth of the lower cell, up to 1), because no water goes round the corner there.

Like the blockage ratio, $`c`$ varies continuously with the water level.

**Closing the edge and moving its width.** The passage width of A–B is multiplied by $`1 - c`$, and what it loses goes to
A–Q and Q–B in the same way as the reassignment of §4.1 (Figure 5(b)). An edge with $`c = 1`$ has zero velocity and
discharge.

**Momentum of the water going round the corner.** Water that goes round the corner into the opening has no momentum in the
direction of the opening. The advection term multiplies $`\omega_o`$, the degree to which this water is taken as "water
flowing side by side", by $`1 - c`$, and counts the rest as a deficit of momentum along the edge, like water that joins
from the side ([advection schemes](advection.md#444-lateral-face-water-entering-from-the-side-f_advection_lateral--2)
§4.4.4). The zero velocity of a closed edge is not used as an upwind velocity in the advection terms of the edges around it.

**Corners of virtual walls.** The same rule acts on the corners of virtual walls (levees, seawalls, ridges of paddy plots), seen
from the sides on which the cells behind the wall count as blocked with ratio 1 (§4.3). The flow through an opening between walls
enclosed by virtual walls is the same as between walls of high cells ([test/gateflow](../../../test/gateflow/en/README.md)). It
does not act in two places.

- Corners seen from the channel side of a levee (the inside of a bend of the channel, for example). The static opening correction
  hands back the blocked share there, so the blockage ratio counts as 0.
- The ends of an opening in a virtual wall (a breach, a gap in a seawall). The wall has no thickness, so a cell that is behind the
  wall seen from A is still joined to B through an open edge, and there is no blocked cell P.

**Effect.** In twelve combinations of openings of 1 to 8 cells and walls 1 to 8 cells thick, the discharge coefficient is
0.96 to 1.06 times that of a shallow water solution on a fine grid (1.07 to 1.75 times with 3; Figure 5(d);
[test/gateflow](../../../test/gateflow/en/README.md)). In straight channels, on uniform slopes and in valleys, $`c = 0`$ and
the result is exactly the same as with 3. With a moving bed, tiny irregularities of the ground along a bank get a correspondingly
tiny $`c`$, and the last digits of the results may change. The remaining differences are in §7,
and the changes from 3 to 4 seen in the examples in §8.3.

**Where it can be used.** It acts only with the full dynamic wave (`f_govequation = 0`) and the momentum-conserving advection
schemes (`f_advection_scheme = 2` and `3`); otherwise it is the same as 3 (the start-up message says so). Keep
`f_advection_donor`, `f_advection_bend`, `f_advection_lateral` and `f_dry_head_cap` at their defaults. Combined with earlier
values, the head of a channel with a series of steps and the depths at a confluence got worse in some cases, so a warning is
printed at start-up. The settings that make the edge depth on river banks independent of the flow direction
(`f_hcap_upwind = 3` together with `f_dry_head_cap = 5`; [The cap on the edge depth toward higher ground
§4.2](dry_head_cap.md#42-5-the-same-edge-depth-in-both-directions-on-a-deeply-submerged-slope)) can be used with it (in trial
computations the corner rule did not change the discharge of straight rivers, and the two settings did not change the discharge
coefficient of gates). The limit of the two settings, that oscillations of the water surface settle slowly, remains.

With 4 neighbours (`p_diagratio = 0`) there are no diagonal edges to close, and only the treatment of the
momentum acts (in a trial with gates 1 to 8 cells wide, the discharge coefficient went from 0.92–0.98 to 0.81–0.86). In
[nesting](nest.md), the boundary band becomes 4 cells wide (automatic with `nest_nb = 0`). The computation takes 1.1 to 1.4
times as long as with 3 (three trial computations; the most in a town with little water and many steps in the ground).

This rule is ENCflow's own (the search for the cause and the prototypes are in developer.md §231, the implementation and
verification in §232).

<a id="effective-resolution"></a>

## 6. What the adjustment means -- the view of effective resolution

Compared with a 4-neighbour grid, adjusting the passage widths looks like
extra work that only the ENC grid has to carry. This page takes the opposite
view. The ENC grid can express, per direction and continuously with the
water level, where and how much of each cell's perimeter is open to the flow.
Whether a bank is above the water surface, where the levee crest is, whether
the channel is narrower than the cell, how far a breach has opened -- such
information about terrain smaller than a cell reaches the flow through the
passage widths. On a 4-neighbour grid the only way to pass the same
information to the flow is a finer grid. In that sense we regard **the
effective resolution of the ENC grid as higher than its grid spacing suggests**.

The following computations support this view.

1. **Connected in eight directions.** In the
   [example chichibu_flood](../../../examples/chichibu_flood/en/README.md#eight-direction-exchange-and-4-neighbours),
   the same catchment computed on the ENC grid and on a 4-neighbour grid
   (`p_diagratio = 0`) gives a peak discharge at the transect near the outlet
   of 8,559 m³/s with the ENC grid at 200 m, against 33 at 200 m, 2 at 100 m
   and 72 m³/s at 50 m with the 4-neighbour grid. Even a four times finer
   grid does not reconnect the channel network of the 4-neighbour grid,
   which is cut wherever it runs diagonally.
2. **One-cell-wide channels carried correctly in any orientation.** With the
   default reassignment, the uniform flow in a one-cell-wide channel between
   dry ground matches Manning to 2e-4 (test/uniflow). A one-cell channel
   running diagonally (the diagonal channel `param_diag.txt` of
   test/bendloss) also gets a uniform-flow depth of 0.9999 times the Manning
   value (1.17 times without reassignment; developer.md §68.44). The bore of a
   dam break in a one-cell-wide channel comes back from −36 % without
   reassignment to +1.1 % (about the same as in a wide channel;
   test/dambreak). The smallest channel the grid carries with the correct
   conveyance is one cell wide in all eight directions.
3. **Rows along walls carry their share.** In a channel five cells wide, the
   velocity of the bank rows goes from 0.80 to 1.00 of the interior rows
   (test/uniflow). In the meandering-channel examples, the velocity at the
   toe of the outer bank goes from 0.56 to 0.82 of the channel centre, and
   the outer bank retreats several times faster (developer.md §84.7). On a
   grid where the channel is only a few cells wide, the processes at the
   bank toe appear.
4. **Undulations smaller than a cell are told apart.** With 3, the bed shear
   stress of flows a few mm to a few tens of cm deep on steep slopes matches
   uniform flow and the local balance within 5 %, even with a grid spacing
   hundreds of times the depth, and does not depend on the grid orientation
   (0°, 45°) (T9 and T10 in §5.3). With 2 it comes out around 30 % too large
   in the same configurations.
5. **Levees, breaches and channel widths given finer than the grid.** With
   the diagonal linkage of breaches (`f_br_diag = 1`), the discharge through
   breaches 1 to 5 cells wide is 0.96 to 0.98 times that of a computation
   with the levee resolved in the DEM (0.4 times without the linkage;
   [channel models page](channel_models.md) §4). The subgrid channel width reduces to the resolved channel when the
   width equals the grid spacing (peak difference within 0.05 % on the 50 m
   grid of chichibu), and brings the conveyance and storage of channels
   narrower than a cell into a coarse grid.

This does not mean that "any phenomenon can be solved on a coarse grid".

- What the reassignment adjusts is the conveyance per cell. The velocity
  distribution inside a cell (across the channel, secondary flow) and the
  shape of the bank itself are not resolved.
- Where the shape of the valley floor and the slopes controls the flow,
  differences remain when the grid is refined. In the example chichibu_flood the
  upstream peaks changed by 10 to 20 % from 200 to 100 m, and the downstream
  peak by about 10 % from 100 to 50 m. Giving the coarse grids a channel
  width brought the gorge transect closer to the result of the 50 m grid, but
  moved the downstream transect, where the valley floor is wide, farther away.
- The adjustment itself is a model of ENCflow's own, with the biases of §7.

In practice, as the example chichibu_flood recommends, **first get the overall
picture on a coarse grid, then refine where and as the purpose requires**.
The passage-width adjustment is the mechanism that, at that coarse stage,
keeps one-cell-wide terrain connected and carries it with the correct
conveyance.

<a id="limits"></a>

## 7. Limits and known biases of the adjustment

- **Flow along a uniform slope**: on a uniform slope, 3 opens all diagonal
  openings. In flow along the slope (the longshore current on a beach), the
  open diagonal openings carry a friction bias of first order in
  $`\Delta z/h`$, which the upslope blockage of 2 happens to cancel. On a
  beach of slope 1/80, the momentum-balance ratio of the longshore current
  is 0.899, 0.953, 0.976 with 3 (grid 20, 10, 5 m; approaching 1 at first
  order in the grid spacing) and 0.993, 1.000, 0.999 with 2
  ([test/wfcurrent](../../../test/wfcurrent/en/README.md)). Identifying the
  cause and a remedy has not been started. Specify 2 for this configuration.
- **Bores in rows along walls**: in the row next to a wall, the reassignment
  changes the split between axis and diagonal from 0.414 : 0.586 to
  0.707 : 0.293. When the velocities of the axis and diagonal edges separate
  in an unsteady flow such as a bore, the bore in the row next to the wall
  lags by one cell and the velocity peak just behind the bore comes out up
  to 3.4 % lower in the rows near the wall (test/dambreak; developer.md
  §68.43). In a channel a few cells wide every row is such a "row along a
  wall": the bore is about 0.25 % slow and the velocity peak behind it a few
  % low. In a dam break in a two-cell-wide channel, the bore still lags by
  4 % after the reassignment (not yet analysed).
- **The height of the ground behind a wall**: in the row next to a wall, the
  $`\kappa`$ of setting 3 also uses the ground of the cell behind the wall (but
  not the water there). On uneven ground, the blockage on the side without the
  wall then varies with the height of the ground behind the wall. In a trial of
  flow 0.6 m deep on ground with a relief of ±0.25 m and a slope of 1/500
  (Δx = 10 m), the difference from a run that does not compute the cells behind
  the wall was at most 4 mm in depth (8 mm for a 45° staircase wall) and 4 % in
  unit discharge. On smooth ground there is no difference
  ([test/uniflow](../../../test/uniflow/en/README.md)).
- **Settings that leave openings beside a wall blocked**: the blocked diagonal
  share is not handed back to the axis on the landside of levees and at seawalls
  and ridges with `f_opening_dynamic = 0` or `1`; on the landside of levees and at
  ridges with `f_wall_length = 0`; and on both sides of levees with
  `f_bank_opening = 0`. In the row next to the wall, the passage width for the
  flow along the wall is then 0.71 times that of open ground (the sum of 0.414
  for the axis and 0.293 for the diagonal on the side without the wall). In a
  uniform flow the unit discharge of the row next to the wall is 0.77 to 0.82
  times the solution, and the deficit reaches two to three rows further
  (wall_off of test/uniflow, with `f_wall_length = 0`). Water that flows over
  land a few cells wide between walls comes out slower and deeper than it really
  is.
- **Shortcuts in staircase raster channels**: in channel cells arranged as a
  staircase, the two cells around a corner are connected diagonally and flow
  as a shortcut. If the real channel is smoother than the staircase, the
  shortcut acts close to the real course; but for a channel that really turns
  at right angles, the bend loss is underestimated and the conveyance
  overestimated. At bends the total passage width across the channel exceeds
  the channel width by about 25 % on one side (the limits of accuracy in §2
  of the [channel models page](channel_models.md);
  [docs/channel_model.md](../../channel_model.md) §1 and §3, in Japanese).
- **The corners of narrow openings (gates, breaches, gaps between buildings)**:
  where the flow contracts into a narrow opening in a wall, the discharge through
  the opening comes out too large.
  - **Size**: in the verification case of steady flow through an opening in a wall
    ([test/gateflow](../../../test/gateflow/en/README.md); free outflow, total head
    upstream about 0.4 m), the discharge coefficient C (from the total head E
    upstream, $`Q = 1.705\,C\,b\,E^{3/2}`$ with the width b of the opening) is 0.83 to
    0.85 in a shallow-water solution on a fine grid. With 3, ENCflow gives 0.95 to
    0.98 with 8 cells across the opening, 0.96 to 1.06 with 5, 0.99 to 1.17 with 3,
    1.01 to 1.25 with 2 and 0.89 to 1.46 with 1. The range for a given number of cells
    is the effect of the thickness of the wall; it is largest for a wall one cell
    thick. Breaches in a levee represented by the elevation of cells behave the
    same way: for a levee two cells thick along a flowing river, the discharge
    through breaches of 1 to 5 cells was about 1.5 times that of the fine-grid
    solution (trial). A breach in a virtual wall, which has no thickness
    ([channel explained](channel_models.md) §4), does not count the contraction at the
    two ends of the opening either and gives 1.4 to 1.5 times under the same
    conditions. The difference is small where the edges of the opening are gentle: in a
    trial with the terrain measured in a laboratory experiment on a sand levee with
    slopes of 1:2[^rifai19], the discharge through the breach was 0.97 times the
    measured one.
  - **Cause 1: the diagonal edge across the corner**: the two cells on either side
    of the corner of the opening are connected by a diagonal edge. Water that has
    come along the wall enters the opening through this edge without the loss of
    turning. The edge also acts as if the opening were a quarter of a cell wider at
    each end. It has the same form as the edge in "Shortcuts in staircase raster
    channels" above, and the dynamic reassignment does not tell the two apart.
  - **Cause 2: the momentum of the water going round the corner**: water that has
    come along the wall and goes round the corner has no momentum in the direction
    of the opening. The advection term counts it as water flowing side by side with
    the flow toward the opening, so part of the inertia needed to accelerate it is
    missing ([advection schemes](advection.md#444-lateral-face-water-entering-from-the-side-f_advection_lateral--2)
    §4.4.4).
  - **How to reduce it**: for gates, sluices and culverts whose discharge coefficient
    is known from measurements or formulas, give the discharge by a formula as a
    [structure](structure.md). When the opening itself has to be computed, add the
    corner rule with `f_opening_dynamic = 4` (§5.4; C becomes 0.80 to 0.89 for openings
    of 1 to 8 cells). If it is computed with 3, make the wall at least two cells thick
    (for openings of 1 to 3 cells, C is 1.17 to 1.46 with a wall one cell thick and 0.89
    to 1.01 with a thicker wall) and represent the opening with small cells (more than 10 %
    remains even with 8 cells). Values 0 to 2 of `f_opening_dynamic`, other values of similar
    settings, and 4 neighbours do not cure it (developer.md §231).
  - **What remains with 4**: at the corners of walls whose opening has its axis at 45° to
    the grid, 4 has no effect either, and C stays at 1.17 to 1.23 times the fine-grid
    solution. For openings at 18 to 37°, C of the same shape scatters from 0.93 to 1.16
    times with its position on the grid (1.00 to 1.06 times on average; 1.13 times with
    3), because where a corner of the wall becomes a step of one cell, it cannot be
    told from a step of a straight bank drawn on the grid and the rule does not act. For
    the same reason, it does not act on walls that stick out from the bank by only one cell
    ([test/gateflow](../../../test/gateflow/en/README.md)). It has no effect on breaches in
    virtual walls. For a breach of 2 to 5 cells in a levee along a flowing river, the
    discharge remains 1.2 to 1.3 times that of the fine-grid solution (trial). In a flow
    through a regular array of buildings, the loss changed from too small to too large (from
    0.81 to 0.87 times the fine-grid solution to 1.11 to 1.19 times; trial). Nor is there any
    guarantee that the depths around buildings are right.
- **Sheet flow on coarse grids**: on the 20 m grid of the V-shaped catchment,
  the error of 3 (0.019) is larger than that of 2 (0.017) (§5.3). Also, in
  sheet flow running diagonally on a slope, the unit discharge obtained from
  depth and velocity remains 0.91 to 0.93 of the value from the rainfall,
  with both 2 and 3 (T10 of test/rockinc; not yet investigated).
- **Thin flows advancing in a V-shaped valley resolved by the grid**: 3 counts
  the rise of the valley floor (the second difference across the valley) as a
  blockage. Where the flow is thinner than that rise, only the passage width
  along the axis in the bottom rows is widened. This acts only when the valley
  runs along a grid axis, so the shape of the head of the flow depends on the
  direction of the valley. At the front of an avalanche running down a gully
  (a flow without entrainment), the maximum flow depth with the gully along an
  axis is 1.5 to 1.9 times that with the gully along the diagonal (5 m and
  2.5 m grids) and does not shrink under grid refinement. With
  `f_opening_dynamic = 0` it stays within 1.1 to 1.2 times and approaches the
  solution of 4 neighbours along the grid (developer.md §130.4; a runnable
  comparison is in the example
  [snow_avalanche](../../../examples/snow_avalanche/en/README.md#grid-spacing-gully-direction-and-time-step)). For flows much
  deeper than the rise the difference is small: in a uniform V-channel (flow
  8 cells wide, flow depth 4.9 m) the spread of the discharge over the
  directions is 8 % with 3 and 3 % with 0
  ([test/vchannel](../../../test/vchannel/en/README.md)). Use 0 only for a
  V-shaped gully (one in which the deepest flow lies on the one or two rows of
  the valley line) resolved with a flow 8 cells wide or more, when the
  dependence of the head shape and the arrival on the direction of the valley
  is to be reduced (snow avalanches, debris avalanches and the like; in the
  example snow_avalanche the flow is 12 cells wide). Without the reassignment
  the blocked diagonal passage width (about 30 % of the row width) of the rows
  touching the dry banks or the valley walls is not handed back, so the
  discharge comes out low (7 to 11 % below the exact solution in this
  V-channel; it approaches it as the grid is refined).
- **Do not use 0 in a valley with a flat floor and steep walls**: in a valley
  with a flat floor (a trapezoidal valley, a channel), the blockage is only in
  the two rows touching the walls, and the reassignment of 3 gives those rows
  the passage width they would have without the walls (its original purpose,
  §4). With 0, the conveyance of a valley whose floor is N cells wide falls
  short by roughly 0.6/N. When the debris flow of the example
  [debris_fan](../../../examples/debris_fan/en/README.md) (valley floor 30 m
  wide, wall slope 0.7) is computed with 0, the sediment reaching the fan is
  smaller than in the computation with 3 by 4 % on the 2.5 m grid (floor
  12 cells wide), 8 to 11 % at 5 m (6 cells), 9 to 11 % at 10 m (3 cells) and
  30 % at 20 m (1.5 cells), the arrival at the fan apex is later by 0.5 s,
  0.4 to 2.5 s, 3 to 8 s and 12 to 28 s, and at 40 m (a grid coarser than the
  valley floor) the debris flow cannot run down the valley. With 3, the
  sediment reaching the fan is within ±3 % of the 2.5 m value on grids of 10 m
  and finer. At 2.5 m the computations with 3, with 0 and with 4 neighbours
  agree within 4 % (developer.md §130.11). 3 also depends on the direction
  of the valley: with the valley along a grid axis, the maximum flow depth and
  the maximum speed at the valley mouth come out larger than with the valley
  along the diagonal, by 10 % on the 5 m grid and by 20 to 30 % on the 10 m
  grid (3 % in the sediment reaching the fan, and within 2 s in the arrival
  at the apex).
- **Split of bedload**: by default (`fluv_route = 1`) bedload follows the water
  discharge, so the reassignment of the water acts on the sand as well. The
  distribution on the geometric passage widths (`fluv_route = 0`) and the
  direction corrections of 1 use the reassignment table of the water as it is.
  If `fluv_diagratio` differs from `p_diagratio`, these splits disagree; with
  `fluv_route = 0` and `fluv_diagratio = 0`, the bedload capacity of a
  one-cell-wide channel becomes 2.41 times as large. Keep `fluv_diagratio` at
  its default (the same value as `p_diagratio`) (developer.md §89.4 and §152.10).
- **Carrying over calibrated values**: changing the reassignment setting
  changes velocities, bed shear stress and sediment run-out. Roughness and
  sediment coefficients calibrated with another setting cannot be used as
  they are (the table in §11).
- **Comparison with observations**: the rules were checked against Manning
  uniform flow, the Stoker analytical solution, the theoretical values of the
  V-shaped catchment and the like; they have not yet been compared with
  observations of real rivers or hillslopes.

<a id="usage"></a>

## 8. Choosing and checking

### 8.1 Choosing the settings

| Situation | Setting | Reason |
|---|---|---|
| Most computations | the defaults (`f_opening_dynamic = 3`; `p_diagratio` and `f_bank_opening` also at their defaults) | §5.3 |
| An opening a few cells wide in a wall (a gate, a breach, a gap between buildings) is computed from the terrain, without the formula of a structure, and its discharge matters; or the rise of the level at a junction close to a right angle matters | `f_opening_dynamic = 4` (the three settings of the advection term at their defaults; `f_dry_head_cap` at its default or 5) | §5.4; for the remaining differences see "The corners of narrow openings" in §7, for the changes in the examples §8.3 |
| Longshore current along a beach of uniform slope (driven by waves or wind) | `f_opening_dynamic = 2` | first item of §7 |
| Reassigning only where there is a channel mask | `f_opening_dynamic = 1` | an earlier default; has no effect without a channel mask (`fn_rw`) |
| Reproducing runs calibrated with an earlier version | the defaults of that version ("Settings that reproduce earlier results" in the table of §11) | return the defaults of the advection term and `f_dry_head_cap` together |
| A flow (snow avalanche, debris avalanche and the like) advancing in a V-shaped gully resolved with a flow 8 cells wide or more, when the dependence of the head shape on the direction of the valley is to be reduced | `f_opening_dynamic = 0` | "thin flows advancing in a V-shaped valley resolved by the grid" in §7. Keep the default in valleys with a flat floor and in valleys where the flow is a few cells wide or less ("do not use 0 in a valley with a flat floor and steep walls" in §7) |
| Comparison with a 4-neighbour grid | `p_diagratio = 0` | closes the diagonal exchange (example chichibu_flood) |
| Breaches of virtual walls | the default (`f_br_diag = 1`) | 0.96 to 0.98 times the discharge of a resolved levee (breaches 1 to 5 cells wide; [channel models page](channel_models.md) §4) |
| Channels narrower than a cell | `fn_width` (the wall-free width mode if there is no levee) + the default reassignment | the double correction between width cells and slopes is avoided automatically |

### 8.2 Estimating whether it matters in your case

- **Estimate $`S\Delta/h`$**: below about 0.01, 2 and 3 give nearly the same
  results. On steep slopes, with shallow flows or coarse grids where it
  exceeds 0.1, they differ.
- **Look at one-cell-wide channels and rows along walls**: in a straight
  reach where uniform flow can be expected, compare the depth and velocity
  with the Manning values. Also check that the velocity in the bank rows is
  in line with the interior rows.
- **Check the sensitivity**: run with 2 and 3 (0 if needed, 4 if there is a
  narrow opening) and look at the differences in the quantities of interest (peak discharge, arrival
  time, maximum velocity, sediment run-out). If the differences are small
  for your purpose, the defaults are fine.
- **Computations with sediment**: changing the reassignment setting also
  changes the distribution of bedload (§7). Calibrate the bed shear stress and
  sediment transport with the setting you will use.

### 8.3 What 4 changes in the examples

The examples in which an opening in a wall, a right-angled junction or the corner of a wall affects the result, recomputed with
only `f_opening_dynamic` set to 4. Unless they say otherwise, the text and the figures of these examples are computed with
the default, 3. "Difference" is the difference from the measurement or from a shallow-water solution obtained with another
method.

| Example | Quantity | 3 → 4 | Difference |
|---|---|---|---|
| [confluence_backwater](../../../examples/confluence_backwater/en/README.md), supplement 3 | level of the main river upstream of a right-angled junction (main river 600 and tributary 400 m³/s; 300 and 700 m³/s) | 12.69 → 12.79 m, 12.79 → 12.98 m | smaller (a solution with another method: 12.84 m, 13.04 m) |
| [Test 6A of ea_2d_benchmark](../../../examples/ea_2d_benchmark/test6/en/README.md) | discharge of the gate ÷ measurement | 1.15 → 1.08 | smaller |
| [dambreak_bend](../../../examples/dambreak_bend/en/README.md) | position of the bore travelling back from the bend at 14 s | 3.00 → 2.77 m | smaller (measured 2.80 m) |
| [breach_flume](../../../examples/breach_flume/en/README.md) | volume of water through a breach given only by its width ÷ measurement (tests 38 and 53) | 1.09 → 1.08, 1.16 → 1.15 | slightly smaller |
| [breach_mississippi](../../../examples/breach_mississippi/en/README.md) | discharge through a breach 5–7 cells wide with the surveyed scour ÷ measurement (resolved levee) | 1.10 → 1.08 | slightly smaller |
| [toce_urban](../../../examples/toce_urban/en/README.md) | RMSE of the depth among the buildings (inflow Low; aligned, staggered, aligned with side walls, staggered with side walls) | 0.88 → 0.92, 1.05 → 1.04, 0.74 → 0.72, 0.74 → 0.66 cm | larger in one, smaller in three |
| [breach_forest](../../../examples/breach_forest/en/README.md) | RMSE of the depth on the coarse grids (10 cm without and with trees, 25 cm without and with trees) | 7.4 → 7.6, 4.6 → 5.9, 7.7 → 7.4, 7.0 → 6.0 mm | larger at 10 cm, smaller at 25 cm |
| [tsunami_mangrove](../../../examples/tsunami_mangrove/en/README.md) | maximum force on a box in the rows of buildings (no forest, 4 rows, 8 rows) | 113 → 131, 81 → 91, 56 → 61 N | larger (measured 100, 60, 46 N) |
| [tsunami_harbor](../../../examples/tsunami_harbor/en/README.md) | maximum level, mean of the 9 points in the harbor | 7.9 → 7.3 cm | larger (measured 9.0 cm) |
| [levee_breach](../../../examples/levee_breach/en/README.md) | peak discharge through the main breach (15 cells wide) and water into the landside; discharge through the breaches 5 cells and 1 cell wide of the supplement | 630 → 606 m³/s, 4.79 → 4.65 million m³, 138 → 127 m³/s, 34 → 26 m³/s | nothing to compare with |
| [sediment_bypass](../../../examples/sediment_bypass/en/README.md) | discharge into the one-cell-wide tunnel in the big flood, deposit in the reservoir and its capacity after 5 years | about 275 → about 260 m³/s, 0.27 → 0.31 million m³, 90 → 89 % | nothing to compare with |
| [timberyard](../../../examples/timberyard/en/README.md) | largest volume of timber in the town behind a tide wall with open gates | 34,436 → 32,193 m³ | nothing to compare with |
| [tsunami_town](../../../examples/tsunami_town/en/README.md) | debris deposited in the town behind a seawall with openings | 41,123 → 40,039 m³ | nothing to compare with |
| the terrain of [reservoir_sediment](../../../examples/reservoir_sediment/en/README.md) | level just upstream of the dam when 200 m³/s passes through the fully open gate, 2 cells wide (steady trial with water only) | 102.00 → 102.20 m | nothing to compare with |

- **For steady openings and right-angled junctions**, 4 comes closer to the solution on a fine grid or of another method. Use 4
  when the discharge of an opening or the rise of the level at a junction is what you want.
- **Against experiments**, the difference shrinks in some examples and grows in others, probably because the difference from a
  measurement also has causes other than the discharge of the opening (flow that the hydrostatic shallow-water equations cannot
  represent, the way the boundary is given, friction). In tsunami_harbor less water rounds the corners at the harbor mouth, and a
  level that was already low falls further. In tsunami_mangrove less water passes between the buildings and more piles up in
  front of them, and a force that was already large grows. Do not expect 4 to bring a computation around buildings or
  breakwaters closer to a measurement.
- **In your own computation**, if an opening or a junction governs the result, run both 3 and 4 and read the difference as the
  uncertainty due to the way openings are represented. In the examples above it was 1–8 % (25 % at the breach 1 cell wide) for
  the discharge of an opening, and 3–15 % for the flooding, sedimentation, levels and forces beyond it.
- The table lists all the examples that were recomputed; the others have not been compared.

<a id="parameters"></a>

## 9. Related parameters

The master tables of defaults and their basis are on the linked pages.

| Parameter | Default | Role on this page | Details |
|---|---|---|---|
| f_opening_dynamic | 3 | dynamic reassignment of openings blocked by terrain and water level (0: off, 1: channel-mask edges, 2: all edges, measured from the cell itself, 3: all edges, measured from the local plane, 4: 3 plus a rule that closes the edges cutting the corner of a wall) | [shallow water](swflow.md), [advection](advection.md) §5 |
| p_diagratio | 2/(2+√2) | split ratio $`p_d`$ of a side to the diagonals (0 gives a 4-neighbour grid) | [ENC grid and time integration](encgrid.md) §2 |
| f_bank_opening | 1 | static reassignment of openings blocked by levee walls | [channel models page](channel_models.md) §1 |
| f_br_diag | 1 | linkage of the diagonal openings of a breach | [channel models page](channel_models.md) §4 |
| f_wall_length | 1 | width that multiplies the discharge over a wall (1: the length of the wall carried by the edge, 0: the passage width). With 0, the openings blocked on the landside of levees and at the ridges of paddy plots are not handed back either (§7) | [channel models page](channel_models.md) §1 |
| fn_width | -- | subgrid channel width (conveyance cap and storage area fraction) | [channel models page](channel_models.md) §2 |
| f_dry_head_cap | 4 | caps the depth on edges towards high ground by the energy head (treats a bank above the water level like a wall). 1 caps toward a dry bank only; 2 applies the same cap to a thinly wet bank as well, as long as its bed is above the water level of the sender; 3 caps climbing edges, whether the receiver is dry or wet, counting also the velocity head of the entering flow; 4 limits the speed of that entering flow from above by the mean velocity of the sending cell (1 to 3 are earlier defaults) | [cap on the edge depth](dry_head_cap.md) |
| fluv_diagratio | 2/(2+√2) | diagonal split of bedload (keep it equal to `p_diagratio`) | [sediment and geomorphology](geomorph.md) |

<a id="verification"></a>

## 10. Verification cases

| Case | Content | Key point |
|---|---|---|
| [test/uniflow](../../../test/uniflow/en/README.md) | uniform flow in channels one and five cells wide between dry ground, and uniform flow along walls (levees, ridges of paddy plots, seawalls) | without reassignment, conveyance 64 % and bank rows 0.80; with 2 and 3, Manning within 1 ± 0.5 %. Rows next to a wall also match the uniform-flow solution within 0.011 %, whatever the water behind the wall |
| [test/bendloss](../../../test/bendloss/en/README.md) | one-cell-wide straight, bent and diagonal channels, opening correction, channel width | axis and diagonal both match Manning, with no bend loss. With the default reassignment the diagonal channel's uniform-flow depth is 0.9999 times Manning (1.17 times without reassignment) |
| [test/dambreak](../../../test/dambreak/en/README.md) | dam break in channels one and two cells wide (`Make_incised.py`) | in the one-cell channel the bore error is +1.1 % (−36 % without reassignment) |
| [test/rockinc](../../../test/rockinc/en/README.md) | steep uniform flow (T9) and orientation of sheet flow (T10) | with 3 the bed shear stress matches uniform flow and the local balance |
| [test/hillslope](../../../test/hillslope/en/README.md) | rainfall-runoff of a planar slope, a stepped slope and a V-shaped catchment | compares the arrival time on the planar slope with the kinematic wave |
| [test/wfcurrent](../../../test/wfcurrent/en/README.md) | longshore current on a beach of uniform slope | the first-order friction bias of 3 (the beach configurations specify 2) |
| [test/vchannel](../../../test/vchannel/en/README.md) | cross-channel distribution of the flow in a uniform V-channel (flow 8 cells wide) against the exact solution (flow directions 0°, 22.5° and 45°; water and the Voellmy law) | the acceleration without friction is within 1 % of g S. The discharge is 0.90 to 0.98 times the exact solution for the Voellmy law with 3, 0.89 to 0.93 times with 0, and 0.84 to 0.86 times for water |
| [test/gateflow](../../../test/gateflow/en/README.md) | discharge coefficient of steady flow through openings (1 to 8 cells) in a wall, compared with a shallow water solution on a fine grid (direction and position of the opening; thickness, height and representation of the wall) | 0.96 to 1.06 times with 4 (oblique openings: 1.00 to 1.06 times as means over five positions); 1.07 to 1.75 times with 3 |
| v-shaped in [examples/benchmark](../../../examples/benchmark/) | theoretical rainfall-runoff of a V-shaped catchment | the error of 3 stays about the same on every grid; that of 2 grows with refinement |
| [examples/levee_breach](../../../examples/levee_breach/en/README.md) | diagonal linkage of breaches | breaches 1 to 5 cells wide carry 0.96 to 0.98 times the discharge of a resolved levee |
| [examples/chichibu_flood](../../../examples/chichibu_flood/en/README.md) | ENC and 4-neighbour grids, 200, 100 and 50 m | the 4-neighbour channel network stays cut even on a four times finer grid |

<a id="changes"></a>

## 11. Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. As a guide when comparing with
results run earlier, the main changes to the passage-width adjustment are listed (newest first). "Settings that
reproduce earlier results" state the defaults before that date explicitly; changes with an empty cell cannot be undone
by settings. The development record (developer.md) is in Japanese.

| Date | What changed | Effect on the results | Settings that reproduce earlier results | Development record |
|---|---|---|---|---|
| 2026-12-24 | a cell behind a wall counts as blockage ratio 1 on the landside of levees and on both sides of the ridges of paddy plots as well (§4.2, §4.3) | runs in which water flows along the landside of a levee or along the ridges of paddy plots. In uniform flow, the discharge of the row next to the wall was 0.77 to 0.82 times the solution ([test/uniflow](../../../test/uniflow/en/README.md)). The channel side of levees and seawalls do not change | `f_wall_length = 0` (the width used for the discharge over walls also returns to the earlier treatment) | §229 |
| 2026-11-25 | in computations with the sediment-flow model (`f_debris`), the water column of the blockage ratio is the flow depth h + hs instead of the water depth h (§4.3) | flows with a thin carrier (one tenth of the flow depth in the avalanche settings). Diagonals that were submerged were counted as blocked, and the diagonal edges that kept flowing and the axis edges that received the reassignment counted the same passage width twice (discharge 21 % too large in a uniform V-shaped channel; [test/vchannel](../../../test/vchannel/en/README.md)) | | §130 |
| 2026-10-31 | the default of `f_opening_dynamic` 2 → 3 (§5) | computations in which shallow water flowing on slopes matters (40 of all 86 tests at that time gave exactly the same output). Sediment running down steep slopes travels less far (values at the time of the switch: maximum deposition outside the failure zone in test/slide 0.61 → 0.24 m, deposition below the slope break in test/debris 5.5 → 2.5 mm, and so on; [docs/opening_plan.md](../../opening_plan.md) §8, in Japanese). Computation takes 8 to 12 % longer. Roughness and sediment coefficients tuned with 2 need to be revisited | `f_opening_dynamic = 2` | §68.41 |
| 2026-10-18 | the default of `f_opening_dynamic` 1 → 2 | incised channels without a channel mask and rows along walls. With 1 the reassignment did not act: the conveyance of a channel one cell wide was 64 % of Manning, and the velocity of the bank rows of a channel five cells wide 0.80 times the interior (with 2, widths of 1 to 10 cells match Manning to 1e-3) | `f_opening_dynamic = 1` | §84.7, §68.38 |
| 2026-10-03 | the default of `f_opening_dynamic` 0 → 1 (together with `f_advection_scheme` 1 → 3 and `f_dry_head_cap` 0 → 1) | runs with a channel mask (`fn_rw`). In one-cell-wide channels without levees, blocked diagonal passage widths are handed back to the axis (otherwise the edge velocity becomes 2.4 times and flood waves are attenuated too much) | `f_opening_dynamic = 0` (together with `f_advection_scheme = 1` and `f_dry_head_cap = 0`) | §68.8 to §68.14, §68.19 |

The § numbers of the development record are sections of docs/developer.md.

## References

[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (The original paper of the ENC grid: eight-neighbourhood connected collocated grid and the split of passage widths.)
[^stoker57]: Stoker, J. J. (1957): *Water Waves*. Interscience, New York. (Analytical solution of the wet-bed dam break.)
[^rifai19]: Rifai, I., El kadi Abderrezzak, K., Erpicum, S., Archambeau, P., Violeau, D., Pirotton, M. and Dewals, B. (2019): Flow and detailed 3D morphodynamic data from laboratory experiments of fluvial dike breaching. *Scientific Data*, 6, 53. doi:10.1038/s41597-019-0057-y. (Measured discharge and terrain of sand levees along a channel breached by overtopping.)
