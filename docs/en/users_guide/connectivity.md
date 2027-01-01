# Eight and four neighbours — how cells connect, and spurious depressions (primer for the shallow water chapter)

> English mirror of docs/users_guide/connectivity.md. The Japanese file is the master copy.

[Back to the shallow water chapter](swflow.md) | [Back to the user's guide index](../users_guide.md) | [How the equations are solved (ENC grid and time integration)](encgrid.md)

**The ENCflow grid exchanges water not only with the cells that share a side but also with the cells that touch only at a corner.**
**This page explains what that means and why it matters.**

The ENCflow documents keep using the words "8-neighbour", "4-neighbour", "8-connected" and "4-connected".
This page explains what they mean. It then explains a problem that occurs in many two-dimensional models,
"spurious depressions", and its cause. Finally it explains how the ENC grid avoids the problem and what limits
come with that instead. No equations are used.

If you are in a hurry, sections [1](#terms) and [4](#enc) are enough.
Words you do not know can be looked up in the
[glossary](../glossary.md).

**Contents**

1. [Terms: 4- and 8-neighbourhood, 4- and 8-connected](#1-terms-4--and-8-neighbourhood-4--and-8-connected)
2. [What a 4-neighbour computation does: spurious depressions](#2-what-a-4-neighbour-computation-does-spurious-depressions)
3. [The root cause: water is exchanged only with cells that share a side](#3-the-root-cause-water-is-exchanged-only-with-cells-that-share-a-side)
4. [The answer of the ENC grid: exchanging water with cells that touch at a corner as well](#4-the-answer-of-the-enc-grid-exchanging-water-with-cells-that-touch-at-a-corner-as-well)
5. [The flip side of the 8-neighbourhood, and its limits](#5-the-flip-side-of-the-8-neighbourhood-and-its-limits)
6. [See it yourself](#6-see-it-yourself)

<a id="terms"></a>

## 1. Terms: 4- and 8-neighbourhood, 4- and 8-connected

![The 4- and 8-neighbourhood, and 4- and 8-connected cells](../../figs/connectivity_terms_en.webp)

On a grid of rectangular cells, a cell has 4 cells that share a side with it (above, below, left and right) and 4
cells that touch it only at a corner (the diagonals).

- **4-neighbourhood**: the 4 cells above, below, left and right that share a side (panel (a)).
- **8-neighbourhood**: the 4-neighbourhood plus the 4 diagonal cells that touch at a corner, 8 cells in all
  (panel (b)).

The terms come from image processing. In the field of cellular automata, the 4-neighbourhood is also called
the von Neumann neighbourhood and the 8-neighbourhood the Moore neighbourhood. Writing "eight
neighbours" or "four neighbours" in words means the same.

**4-connected** and **8-connected** describe how a set of cells is linked. They are used for cells laid out as
lines, such as channel masks and walls.

- **4-connected**: neighbouring cells are linked through sides. A diagonal line drawn 4-connected becomes a
  staircase (panel (c)).
- **8-connected**: cells may be linked through corners. A diagonal line is a single row of cells that touch at
  corners (panel (d)).

These documents use the terms as follows.

| Wording | Meaning |
|---|---|
| 8-neighbour computation (default of the ENC grid) | a computation that exchanges water with all 8 neighbours |
| 4-neighbour computation, 4-neighbour grid | a computation that exchanges water only with the 4 neighbours that share a side: the STG grid (legacy) and the ENC grid with `p_diagratio = 0` ([Shallow water flow](swflow.md)) |
| one cell per column (8-connected) | a line with one cell in each column, linked to the diagonal neighbour through a corner; the way to make the channel mask of a river narrower than one cell ([Channels](channel.md)) |
| 4-connected staircase | a staircase of cells linked through sides |
| D8 method | a way of setting flow lines by sending the water to the steepest-descending of the 8 neighbours[^ocm84]; the depression removal of common GIS software builds on this idea |

<a id="pits"></a>

## 2. What a 4-neighbour computation does: spurious depressions

![A spurious depression made by a 4-neighbour computation](../../figs/connectivity_pit_en.webp)

Many two-dimensional models exchange water only with the 4 neighbours that share a side. They solve the
momentum equation separately in the two directions of the grid (x and y) and compute the water balance between
a cell and its 4 neighbours. In such models, water can only flow down along 4-connected paths.

The figure shows a valley running diagonally from the upper left to the lower right. The numbers are the
elevations of the cells (m). On the real terrain, water flows down the valley floor A → B → E → I (panel (a)).

A 4-neighbour computation does the following (panel (b)).

- E (12 m) is lower than all of B, D, F and H (13, 16, 16 and 15 m), the cells that share a side with it, so
  the water cannot leave. Even though the diagonal I (11 m) is lower, water does not flow from E to I directly.
- Water ponds in E, B and A. Only when the level exceeds the 15 m of H does it flow through H to I.
- Meanwhile 3 m, 2 m and 1 m of water pond in E, B and A, and the flow is delayed for as long as the ponding
  takes.

A cell lower than its 4 neighbours, such as E, is called a **4-neighbour pit**, and a group of cells that
cannot drain through the 4-neighbourhood, such as A, B and E, a **4-neighbour depression** (the
four-neighbourhood pit and depression of Tada 2025).

The pit E causes this depression. The water of A and B flows to the lower neighbour and gathers in E, but it
cannot go on from E. As the level in E rises, water ponds in B and then in A. Without the pit E (if water could
flow from E to I), the whole depression would vanish.

As the real terrain has no such depression, the
ponded water and the delay are entirely computational errors. This page also calls them **spurious
depressions**.

**Where they occur**

- They occur in valleys oblique to the grid, not in valleys parallel to it. The narrower the valley, the more
  likely they are, and the deeper, the more water they hold.
- Valleys oblique to the grid can therefore yield less runoff, later: an artificial bias by the direction of
  the grid.

**Common depression removal does not remove them**

The depression removal of common GIS software (the D8 method) assumes that water flows in 8 directions. It
therefore removes the depressions seen in the 8-neighbourhood (groups of cells that cannot drain even through
the 8-neighbourhood) but leaves the 4-neighbour depressions.

**How large**

Tada (2025) estimated the "potential maximum storage", which depends on the terrain alone[^tada25]: the water
left in 4-neighbour depressions after rain enough to fill the whole basin, once the outflow has stopped. An
actual computation does not necessarily store this much every time.

- In **mountains** (upper Arakawa, 882 km²), the coarser the cells, the more water is stored, mostly in
  valley-floor (channel) cells.
  - With 200 m cells, it is 1,200 mm as a basin average. 973 mm remain after depression removal. Even if the
    water in channel cells is assumed to drain (as when the channel is routed by a separate model), 169 mm
    remain.
  - With 10 m cells, it is 16 mm without depression removal, and 3 mm with depression removal and the channel
    combined.
- On **flat land** (Ebina, 5 m), the remaining water spreads over the whole area but is shallow, about 9 cm on
  average, nearly the same depth as when drained through the 8-neighbourhood. The 4-neighbourhood leaves more
  puddles, and the areal average storage is about 1.5 times as large. Where the elevation differences between
  cells are around 10 cm, the effect on the distribution of inundation depth is expected to be small. Where the
  elevation differences between cells are large compared with the flow depth, however, the front of the
  flooding may be held up at the depressions.

The ENCflow examples show the same.

- In [v-valley](../../../examples/benchmark/v-valley/en/README.md) (a V-shaped valley without a channel),
  with the grid rotated by 45°, the 4-neighbour computation delays the peak of the discharge at the
  downstream end. With hillslopes of gradient 0.03 the delay is 29 min with 20 m cells, 6 min with 10 m cells
  and 1 min with 5 m cells.
- In [v-shaped](../../../examples/benchmark/v-shaped/en/README.md) (a V-shaped catchment with a channel),
  with the grid rotated by 45° and 20 m cells, the channel cells touch each other only at corners. With the
  4-neighbourhood, the outflow stays 0 for 3 hours.

<a id="cause"></a>

## 3. The root cause: water is exchanged only with cells that share a side

![The shape of the cells and the neighbours that exchange water](../../figs/connectivity_meshes_en.webp)

Many two-dimensional models exchange water through the side shared by two neighbouring cells: finite volume
methods, and finite difference methods on staggered grids that place the discharge on the sides. Cells that
touch only at a corner share no side, so water cannot move between them directly. This is the root cause of
the spurious depressions of section 2.

This view is the explanation of this page, from the shape of the cells. The original paper, Tada (2026),
describes the same problem as "grid-directional constraints". Seen through the shape of the cells:

- **Rectangular cells**: 4 neighbours share a side and 4 touch only at a corner (panel (a)).
- **Triangular cells**, often used for unstructured grids: only 3 neighbours share a side and 9 touch only at a
  corner (panel (b)). Where the valley-floor cells are linked only through corners, the same spurious
  depressions appear.
- **Hexagonal cells**: only 3 cells meet at a corner, so all 6 touching neighbours share a side (panel (c)).
  Spurious depressions of this kind do not appear, but the flow is limited to 6 directions.

Unstructured grids are not free of the problem either. Tada (2026), citing sources, also states that
grid-directional constraints, whether on structured or unstructured grids, create artificial depressions and
flow blockage in valleys[^tada26].

**What other models do**

Other models have dealt with it in ways such as the following.

- **Finer cells**: refining only the valley floor of an unstructured grid, nesting finer cells over the valley
  floor of a structured grid, and so on. The finer the cells, the shallower the spurious depressions (the
  numbers of section 2), but the heavier the computation.
- **Correcting the DEM**: filling the 4-neighbour depressions (for example, raising a 4-neighbour pit to the
  lowest elevation of its 4 neighbours[^yamamoto19]), carving the channel cells along a 4-connected path[^tanaka19],
  and so on. Either way, the valley line moves away from the real valley floor (the figure below).
- **Building in a channel model**: the valley-floor (channel) cells are routed by a one-dimensional channel
  model[^sayama12].
- **Designing the unstructured mesh carefully**.

These remedies often come at a price: a heavier computation, laborious pre- and post-processing, or a more
complex and less general model.

![A valley with a spurious depression; filling or carving it moves the valley line](../../figs/connectivity_valley_en.webp)

The figure draws the valley of section 2, with the same elevations, in 3D. The light blue cells are, in (a), the
low cells of the valley floor (E, B and A of the 4-neighbour depression, and I beyond it) and, in (b) and (c), the
valley line after the correction. In (a) water cannot flow from E to I, so E becomes a 4-neighbour pit, and this
pit makes E, B and A a 4-neighbour depression. Filling the depression as in (b)
makes A, B and E a flat 15 m, and the valley line becomes a staircase around H. Carving H as in (c) also routes
the valley line around H. Both make the valley pass through H, which is not on the real valley floor (A → B → E → I), so that a
4-neighbour computation can drain it.

<a id="enc"></a>

## 4. The answer of the ENC grid: exchanging water with cells that touch at a corner as well

The ENC grid treats each cell as an octagon with its corners cut off. The cut corners become diagonal sides,
through which water is exchanged with the diagonal neighbours that touch at a corner. In this way **it
exchanges water with all 8 touching neighbours** (panel (d) of the figure in section 3). Each of the 8 sides is
given a passage width; by default, on square cells, all 8 are equal, 0.414 times the grid spacing (the figure
at the top of [Choosing the diagonal share d](diagratio.md)).

The computation applies the finite volume method to this virtual octagonal cell and conserves water exactly
([ENC grid explanation](encgrid.md)). The passage widths are also adjusted to the terrain and the flow, making
use of the resolution of the DEM ([Passage-width adjustment](passage_width.md)).

As a result:

- **No 4-neighbour depressions form.** Water is held only by depressions that cannot drain even through the
  8-neighbourhood. Those are depressions of the DEM itself, which common depression removal (the D8 method)
  takes out. **A DEM whose depressions were removed by the D8 method can therefore be used as it is** (Step 1 of
  the [chichibu tutorial](../../../tutorials/chichibu/en/README.md)).
- **The results depend little on the direction of the grid.** In
  [v-shaped](../../../examples/benchmark/v-shaped/en/README.md), the outlet discharge matches the theoretical
  solution equally well at 0° and 45° and with 20, 10 and 5 m cells (normalized root mean square error 0.015 to
  0.020). In [v-valley](../../../examples/benchmark/v-valley/en/README.md), the discharge on the grid rotated by
  45° falls on the result at 0°.
- **A valley or river one cell wide can be represented by one line of cells linked at corners.** The channel
  mask of a river narrower than one cell is made one cell per column (8-connected) ([Channels](channel.md)).

Other models also route water in 8 directions. Kinematic-wave models often use D8 flow lines. FLO-2D solves
each direction with a one-dimensional equation that uses only the components in that direction. The ENC grid also
solves each direction separately, but its friction, advection and effective-gravity terms reflect the
two-dimensional flow consistently.

> Words such as kinematic wave and advection term are explained in the primer
> [The shallow water equations and the dynamic, diffusion and kinematic waves](shallow_water.md), and effective
> gravity in [Steep-slope gravity correction](steep_slope.md).

<a id="limits"></a>

## 5. The flip side of the 8-neighbourhood, and its limits

Being connected through the 8-neighbourhood also has a flip side and limits.

- **A diagonal wall one cell thick lets water through.** Wall cells in a diagonal row touch only at corners, so
  the water cells on the two sides of the wall stay linked through the diagonal sides. Draw diagonal walls at
  least two cells thick, or use the virtual walls for levees and seawalls (`fn_bank`, `fn_seawall`) (Step 4 of
  the [wave tutorial](../../../tutorials/wave/en/README.md)). When a levee is a single line of cells that is
  to be overtopped, arrange the crest cells like stairs, always sharing a side
  ([Overflow and free overfall](overflow.md#41-choosing-how-to-represent-a-levee-or-weir)). Things that should not
  slip diagonally through corners, such as the cells that catch driftwood, are laid out 4-connected
  ([example bridge_wood_jam](../../../examples/bridge_wood_jam/en/README.md)).
- **An oblique river whose cells touch only at corners does not separate its two banks.** Along an oblique river one
  cell wide, the land cells on either side of it touch at corners as well and are linked through the diagonal sides.
  If the river has no levees, water that has spilled onto the land can pass through these sides to the other bank
  without entering the river. Where the inundation of the two banks is to be kept apart, arrange the channel cells like
  stairs too. If the river has virtual-wall levees (`fn_bank`, `bank0`), these sides are closed and water does not pass
  ([Channels explained](channel_models.md#length-of-the-wall-and-passage-widths-of-the-edges) §1).
- **A diagonal line of cells has a cap on the width it can carry.** Even a line of resolved cells carries only
  0.71 cell widths at 45° and 0.89 at 11.3°. Conversely, 4-connected staircases and channel cells lying side by
  side can carry too much, because they are linked both through sides and through diagonal sides
  ([example coarse_channel](../../../examples/coarse_channel/en/README.md), sections 4 and 5).
- **The diagonal links smooth the flow across its direction.** This is a kind of numerical diffusion
  ([Numerical diffusion from diagonal-edge fluxes](diagonal_diffusion.md)). For the substances and the sediment that the water
  carries, the default computation suppresses it ([the same page, §3.5](diagonal_diffusion.md#scalar-flux)).
- **On bumpy ground, water passes more easily than in the 4-neighbourhood, and the level comes out lower.** Low cells that
  touch only at a corner are passages too. In a trial with water 4 to 50 cm deep running along the streets of a town, the
  highest levels with 8 neighbours were 0.4 cm lower on average than with 4 neighbours, and 1.6 cm lower at one point;
  refining the grid from 2 m to 1 m raised the highest levels of both by 0.6 to 0.7 cm on average ([Test 8B of the example
  ea_2d_benchmark](../../../examples/ea_2d_benchmark/test8b/en/README.md#why-the-levels-at-points-1-and-2-are-low)). Where a few
  centimetres matter, compare with a run on a finer grid.
- **The computation is heavier.** As momentum equations are solved in 8 directions, the cost is estimated at 2
  to 3 times that of a 4-neighbour staggered grid[^tada26].
- **Depressions of the DEM itself remain.** Water ponds in cells that are a depression even in the
  8-neighbourhood. For a real pond that is the right result; if it is an error of the DEM, remove it by
  depression removal (Step 1 of the [chichibu tutorial](../../../tutorials/chichibu/en/README.md)).

<a id="try"></a>

## 6. See it yourself

- Step 1 of [tutorials/chichibu](../../../tutorials/chichibu/en/README.md): writing `fn_enc = "-"` and
  setting `p_diagratio = 0.0` in `&list_enc` gives a 4-neighbour computation. Even on the depression-removed
  DEM, water gets caught on the diagonal flow paths.
- Step 4 of [tutorials/wave](../../../tutorials/wave/en/README.md): compares diagonal walls one and two cells
  thick.
- [examples/benchmark/v-shaped](../../../examples/benchmark/v-shaped/en/README.md) and
  [v-valley](../../../examples/benchmark/v-valley/en/README.md): compare the 8- and 4-neighbourhood with the
  grid at 0° and 45°.
- [test/vshaped](../../../test/vshaped/en/README.md) and [test/vchannel](../../../test/vchannel/en/README.md):
  verification cases that compare with theoretical and exact solutions to show that the results do not depend
  on the direction of the grid.

The figures of this page are drawn by `docs/figs/guide/fig_connectivity.py`. The elevations are those of
Fig. 2 of Tada (2025).

## References

[^tada25]: Tada, T. (2025): Influence of four-neighborhood depressions on 2-D surface flow simulation. *Journal of Japan Society of Hydrology and Water Resources*, 38(1), 32–42 (in Japanese with English summary). doi:10.3178/jjshwr.38.1831. (definitions of the four- and eight-neighbourhood and of four- and eight-connectivity; four-neighbourhood pits and depressions; potential maximum storage in the upper Arakawa and in Ebina)
[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (the original paper of the ENC grid: the finite volume method applied to a virtual octagonal cell; grid-directional constraints create artificial depressions and flow blockage in valleys on structured and unstructured grids alike, the classes of remedies, the difference from other eight-direction models (the advection and friction terms taken from the two-dimensional flow), the estimate of the computational cost)
[^ocm84]: O'Callaghan, J. F. and Mark, D. M. (1984): The extraction of drainage networks from digital elevation data. *Computer Vision, Graphics, and Image Processing*, 28(3), 323–344. doi:10.1016/S0734-189X(84)80011-0. (the D8 method)
[^yamamoto19]: 山本 道, 風間 聡, 峠 嘉哉, 多田 毅, 山下 毅 (2019): 気候変動による洪水被害に対する緩和策と適応策の評価 [Evaluation of mitigation and adaptation measures against flood damage under climate change; title translated, the journal page gives no English title]. *Journal of Japan Society of Civil Engineers, Ser. G (Environmental Research)*, 75(5), I_15–I_23 (in Japanese). doi:10.2208/jscejer.75.I_15. (raising a four-neighbourhood pit to the lowest elevation of its four neighbours; as introduced by Tada 2025)
[^tanaka19]: 田中 裕夏子, 風間 聡, 多田 毅, 山下 毅, 小森 大輔 (2019): 治水安全度を考慮した洪水・高潮リスク評価 [Flood and storm surge risk assessment considering the level of flood protection; title translated, the journal page gives no English title]. *Journal of Japan Society of Civil Engineers, Ser. B1 (Hydraulic Engineering)*, 75(2), I_109–I_114 (in Japanese). doi:10.2208/jscejhe.75.2_I_109. (carving the channel cells along a four-connected path; as introduced by Tada 2025)
[^sayama12]: Sayama, T., Ozawa, G., Kawakami, T., Nabesaka, S. and Fukami, K. (2012): Rainfall–runoff–inundation analysis of the 2010 Pakistan flood in the Kabul River basin. *Hydrological Sciences Journal*, 57, 298–312. doi:10.1080/02626667.2011.644245. (the RRI model: the channel cells are solved by a one-dimensional channel model)
