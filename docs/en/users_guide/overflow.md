# Overflow and free overfall (where formulas are used, and where the shallow water equations are solved)

> English mirror of docs/users_guide/overflow.md. The Japanese file is the master copy.

[Channel chapter](channel.md) | [Shallow water chapter](swflow.md) | [Hydraulics of structures and boundaries](hydraulics.md) | [User's guide index](../users_guide.md)

This page sorts out where the flow over levees and weirs (overflow) and the flow falling off the edge of a cliff or a
step (free overfall) are left to a formula, and where the shallow water equations are solved as they are. It covers
submerged overflow, oblique overflow, overflow of levees made of terrain, how to tell a step from a steep slope, and the
setting for flow over steps, `f_overfall` (`&list_enc`). The basis of the coefficients of the formulas is in
[Hydraulics of structures and boundaries](hydraulics.md) §1, and the design and the trials (for developers) are recorded
in docs/developer.md §201.

**Key points**

- In both overflow and free overfall, the flow becomes critical at the crest or the edge, and the upstream head alone
  sets the discharge. On a grid that can represent the crest with several cells, critical flow appears just by solving
  the shallow water equations. A formula is needed where the crest is thinner than the grid, where the water surface is
  not free, at the edge of the computed area, and where water drops into another layer (§1, §2.1).
- The drop between two neighbouring cells does not tell the middle of a slope from the edge of a step. Switching to a
  formula wherever the drop is large breaks the flow on steep slopes (§2.3).
- ENCflow uses formulas only where levees, structures, boundaries and so on are placed by the input. It never switches
  by itself on the state of the flow, the gradient or the height of a step: steps of terrain cells are solved with the
  shallow water equations, however high they are (§3.1).
- In the default computation, the discharge over a terrain step is right when the level crest is two cells or more long
  in the flow direction, the step in front is about the grid spacing or lower, and the drop beyond is up to about 10 cell
  widths. With a one-cell crest it is too large, and with higher steps it is too small (§3.2).
- `f_overfall = 1` (the default is 0) corrects both. It uses no threshold of the drop: it recognises the edge of a step
  from how the ground continues beyond the higher cell, so the flow on uniform steep slopes does not change (§3.3).
- Leave a levee as terrain if its crest can be represented with two cells or more, and use a virtual wall (`fn_bank` and
  others) if it is thinner than the grid (§4).
- Compared with an experiment on a road embankment, the free-overflow discharge is within a few per cent with the defaults
  when the crest has nine cells, and with `f_overfall = 1` when it has one. With a crest of three cells or more,
  `f_gravity_correction = 3` also gives the right upstream water level for deep overflow. In submerged overflow the
  discharge comes out too large and the upstream water level too low (§5.4).
- The falling nappe, the vortices where it lands and sharp-crested weirs cannot be represented. In an experiment with a
  submerged oblique weir, the computed flow below the weir leans to one side less than in the experiment, and the scour
  right below the weir cannot be computed (§5).

**Contents**

1. [Hydraulics of overflow and free overfall](#1-hydraulics-of-overflow-and-free-overfall)
2. [How to treat steps of the grid](#2-how-to-treat-steps-of-the-grid)
3. [Implementation in ENCflow](#3-implementation-in-encflow)
4. [How to use it](#4-how-to-use-it)
5. [What it cannot do, and the limits of accuracy](#5-what-it-cannot-do-and-the-limits-of-accuracy)
6. [Verification cases](#6-verification-cases)
- [Related documents](#related-documents)

## 1. Hydraulics of overflow and free overfall

### 1.1 Critical flow sets the discharge

For a flow with depth $`h`$ and velocity $`V`$, let $`E = h + V^2/2g`$ be the total head measured from the bed. For a
given $`E`$, the discharge per unit width is largest when the depth is two thirds of $`E`$[^chow59].

```math
q_c = \left(\tfrac{2}{3}\right)^{3/2}\sqrt{g}\,E^{3/2} \approx 1.70\,E^{3/2}
\qquad (\mathrm{m^2/s},\ E\ \text{in}\ \mathrm{m})
```

This state is critical flow. Both the flow over the crest of a levee or weir (overflow) and the flow falling off the
edge of a cliff or step (free overfall) become critical near the crest or the edge if the flow upstream is slow
(subcritical) (Figure 1 (a), (b)). Below that point the flow is fast (supercritical), and changes of the water surface
do not travel upstream. The discharge is therefore set by the upstream total head alone. Overflow and free overfall
differ only in whether the water climbs to the crest or comes along a level surface; the discharge is set in the same
way.

![Overflow, free overfall, submerged overflow and oblique overflow](../../figs/overflow_hydraulics_en.svg)

**Figure 1:** Hydraulics of overflow and free overfall (schematic). (a) Free overflow. (b) Free overfall. The streamlines
curve at the edge, so the depth at the edge is about 0.7 times the critical depth, and the critical section lies a
little upstream of the edge[^nptel]. (c) Submerged overflow. $`t`$ is the downstream water level measured from the
crest. (d) Flow crossing a crest obliquely.

### 1.2 Coefficients of the formulas

All overflow formulas are proportional to the 3/2 power of the head and differ only in the coefficient.

| Formula | Discharge per unit width (m, s) | Ratio to critical flow at the same head |
|---|---|---|
| Critical flow (broad crest without losses) | $`1.70\,E^{3/2}`$ | 1 |
| Experiments on embankments[^kindsvater64] | nearly the same as above at medium overflow depths | nearly 1. Smaller for shallow overflow because of bed friction, larger for deep overflow because of the curved streamlines |
| Honma's free overflow[^honma40] | $`0.35\,h_1\sqrt{2g h_1} = 1.55\,h_1^{3/2}`$ | 0.91 |

In Honma's formula, $`h_1`$ is the difference between the upstream water level and the crest and does not include the
velocity head. The coefficients differ by about 10 %, so as long as the grid represents the crest, using a formula or
solving the shallow water equations does not change the discharge much.

### 1.3 Submerged overflow

When the downstream level rises above the crest, critical flow remains on the crest for a while and the discharge does
not fall. When it rises further, critical flow disappears and the discharge starts to fall (submerged overflow; Figure 1
(c)). The ratio at which it starts to fall depends on how much of the velocity head the flow turns back into water level
after the crest.

- **When all of the velocity head is lost.** The depth on the crest equals the downstream level $`t`$, so the discharge
  falls from $`t/E = 2/3`$ on. Honma's submerged formula, $`q = 0.91\,h_2\sqrt{2g(h_1 - h_2)}`$ ($`h_2/h_1 \ge 2/3`$), has
  this form. The fall is gentle at first: the ratio to free overflow is 0.93 at $`h_2/h_1`$ = 0.8, 0.74 at 0.9 and 0.55
  at 0.95 (formula values).
- **When part of the velocity head is recovered.** In experiments on smooth embankments, the discharge does not fall
  until $`t/E`$ reaches about 0.84[^kindsvater64]. When the flow is deeply submerged, about 0.4 times the velocity head on
  the crest is lost (a value obtained from the measurements of the same experiments, §5.4).

A computation with the shallow water equations that also represents the downstream slope on the grid therefore passes more
water than Honma's submerged formula.

### 1.4 Oblique overflow and side overflow

Suppose the water surface and the ground are uniform along a straight crest. No force acts on the water along the crest,
so the velocity in that direction, $`V_t`$, does not change as the water crosses the crest (friction aside; this follows
from the shallow water equations). Only the head of the flow at right angles to the crest sets the discharge over it
(Figure 1 (d)).

```math
E_n = E - \frac{V_t^2}{2g},
\qquad
q_n \approx 1.70\,E_n^{3/2}\quad(\text{per unit length of the crest})
```

This tells us the following.

- If the water upstream is almost at rest, $`V_t \approx 0`$, and the direction the water comes from does not affect the
  discharge. The head and the length of the crest set the discharge. A weir that crosses a channel obliquely passes more
  water at the same level, by as much as its crest is longer.
- Only the component at right angles speeds up over the crest. The flow turns toward the normal of the crest, so below a
  weir that crosses a channel obliquely the water leans toward one bank.
- For flow over a levee along a river from the side (side overflow), $`V_t`$ is large, and the overflow coefficient
  changes with the Froude number of the river (experimental formulas are in
  [Hydraulics of structures and boundaries](hydraulics.md#1-weir-formula-honma) §1).

## 2. How to treat steps of the grid

### 2.1 Where the shallow water equations are enough, and where a formula is needed

The shallow water equations contain the condition of critical flow. With a method that can solve the change from
subcritical to supercritical flow, it is enough to represent the crest with several cells: the discharge takes the
critical-flow value without a formula. A formula is needed in the following places.

| Situation | Why the shallow water equations cannot solve it | Formula |
|---|---|---|
| The crest is thinner than the grid (levees, retaining walls, paddy ridges) | the crest does not appear in the ground averaged over each cell | weir formula on a wall placed on the border between cells |
| The water surface is not free, or the streamlines curve strongly (pipes, gates, orifices, sharp-crested weirs) | the hydrostatic assumption does not hold | pipe and orifice formulas, weir formulas with experimental coefficients |
| Edge of the computed area | there is no cell to fall into | critical-flow formula |
| Drop into another layer (inlets of gutters, stairs to an underground floor, sinkholes) | the place it falls into is not in the same plane | weir and orifice formulas |

That raising the ground of the cells that contain an embankment to its crest level is not appropriate on a coarse grid,
and that an embankment is better treated as a linear structure with an overflow formula, was pointed out from the early
days of two-dimensional inundation analysis[^iwasa80]. The same paper adds that whether the flow over an embankment can
be expressed with the weir formula also needs examination.

Some two-dimensional inundation models switch to a weir formula automatically on the edges of the grid. TUFLOW uses a
broad-crested weir formula on edges where the upstream head alone sets the discharge and the ground slopes against the
water surface (upward in the direction of flow)[^tuflow].

### 2.2 The gravity term on the edge of a step

The ground of the grid is constant in each cell, so on an edge with a drop $`D`$ the force of the water-surface gradient
(per unit mass) is $`g D/\Delta x`$. When $`D`$ exceeds the grid spacing $`\Delta x`$, it exceeds the acceleration of
gravity and pulls the water on the step harder than in reality (dashed line in Figure 2 (b)). Water that has left the
edge only falls vertically, so what pushes the water on the step out horizontally is just the hydrostatic pressure of
the water above the ground of the higher side, roughly $`g h/\Delta x`$ (blue in the same figure).

In the equations of thin water flowing along the ground, the water-surface-gradient term is multiplied by
$`1/(1 + S^2)`$ ($`S = D/\Delta x`$) (the gravity correction for steep slopes). This correction is right on continuous
slopes, but applied in the same way to a step, the force peaks at $`0.5g`$ for $`D = \Delta x`$ and approaches 0 for
higher steps (orange). The result is the opposite of reality: the higher the cliff, the harder it is for water to fall.

There is also a treatment that regards every edge as a step. The method called hydrostatic reconstruction[^audusse04]
sets the force on an edge from the depth of water above the ground of the higher side. It suits steps, but on steep
slopes where the drop over one cell exceeds the depth, it underestimates the force that pulls the water[^delestre12].
Methods rebuilt to suit steep slopes have also been proposed[^morales13][^chen17].

Which expression is right depends on whether the edge is in the middle of a slope or at the edge of a step.

![The difference between a slope and a step, the force on the edge of a step, the depth when a formula is used on steep slopes](../../figs/overflow_step_en.svg)

**Figure 2:** Treating steps of the grid. (a) "The middle of a slope" and "the edge of a step" with the same drop
(schematic). (b) Force on the edge of a step (formula values). (c) Ratio of the depth to Manning's uniform-flow depth when
the discharge on every edge of a uniform slope is set by the critical-flow formula (formula values).

### 2.3 The drop does not tell a slope from a step

If only floods on plains are computed, the gradient of the ground has an upper limit, so it is possible to regard every
edge whose drop exceeds some value as a step and use a free-overfall formula. If thin flows on steep slopes such as
mountains and badlands are computed as well, this method cannot be used: on a slope of 1 with a grid spacing of 10 m, every
edge has a drop of 10 m.

The critical-flow formula contains neither the gradient of the slope nor the roughness. If every edge of a steep slope is
switched to the critical-flow formula, the depth becomes 0.3 to 3.3 times uniform flow (Figure 2 (c)). The manual of a
model that switches automatically also says that the test for switching can be triggered by mistake in water flowing thinly
down a slope[^tuflowhpc].

Two clues can be used instead of the size of the drop.

1. **Whether the water climbs or descends the edge.** Water flowing down a uniform slope never crosses a climbing edge.
   Water climbs to the crest of a levee or weir. Limiting only the discharge of climbing edges to critical flow does not
   touch water flowing down a slope.
2. **How the ground of the higher side continues beyond (Figure 2 (a)).** In the middle of a slope it keeps rising at the
   same gradient; at the edge of a step it levels off or descends.

When there is just one edge with a drop beyond a level surface, the data do not tell whether it is a vertical cliff or a
steep slope one cell long. For the discharge leaving the upper surface, however, the two are the same: the place where a
level surface changes to a steep descent is a critical section, whether it is a slope or a cliff.

## 3. Implementation in ENCflow

### 3.1 Where formulas are used

ENCflow uses overflow and free-overfall formulas in the following places. All of them are placed by the input, and a step of the
terrain never switches to a formula by itself during a computation.

| Place | Input | Formula |
|---|---|---|
| Channel levees (virtual walls) | `fn_bank`, `bank0` ([channels](channel.md)) | Honma (free and submerged); the coefficient can be changed with `bank_cw`. A breach (`&list_channel_breach`) lowers the crest and uses the same formula; where the crest has come down to the ground, the edge is solved by the shallow water equations with the discharge capped at that of the free overflow ([channels explained](channel_models.md#4-breach) §4) |
| Seawalls (virtual walls) | `fn_seawall`, `seawall0` ([geographic information](geoinfo.md)) | Honma (free and submerged) |
| Ridges and outlets of paddy fields | `fn_paddy` ([paddy fields](paddy.md)) | Honma for the ridges; weir, notch and hole formulas for the outlets |
| Culverts, sluices, stairs to underground floors | `&list_struct_culvert` ([structures](structure.md)) | Honma; orifice and pipe formulas once the water reaches the ceiling |
| Gutter inlets, sinkholes | `&list_gwflow_conduit` ([groundwater](gwflow.md)) | weir formula; orifice formula once the pipe is full |
| Free outflow at the grid edge | `f_bc_w = 1` and others ([boundary conditions](boundary.md)) | the outflow velocity is not made smaller than that of critical flow |
| Drop at a river mouth (former method) | `f_rivermouth_drop = 1` ([shallow water flow](swflow.md)) | critical-flow formula. Not used by default |

The upper four rows are levees and structures; the lower three are places other than structures where a formula is used.

![Where formulas are used and where the shallow water equations are solved](../../figs/overflow_where_en.svg)

**Figure 3:** Examples of places where formulas are used (orange) and where the shallow water equations are solved (blue)
(schematic).

- **When a virtual wall acts.** A virtual wall is a wall without thickness placed on the border between cells. It stands
  only on edges where the crest is higher than the ground on both sides, and Honma's formula gives the discharge with
  $`h_1`$ and $`h_2`$, the differences between the water levels of the two cells and the crest. Velocities are not used.
  An edge whose crest is at or below the ground of one side gets no wall and is solved with the shallow water equations
  as a step of the ground (details are in [Channels explained](channel_models.md#1-levees-virtual-walls) §1). The value of
  the formula is multiplied by the length of the wall carried by the edge, not by the passage width of the edge
  ([same section](channel_models.md#length-of-the-wall-and-passage-widths-of-the-edges)).
- **Steps of the terrain.** Levees, weirs, cliffs and cut slopes made of terrain cells are all solved with the shallow
  water equations, whatever their height.

### 3.2 The default treatment of terrain steps

The default computation applies the gravity correction for steep slopes (`f_gravity_correction = 2`;
[Steep-slope gravity correction](steep_slope.md)) to every edge. The correction does not tell slopes from steps, so it
treats a step as a steep slope as well.

"If the problem is that the water on the step is pulled too hard, does the gravity correction alone give the right
discharge without a free-overfall formula?" The answer depends on the number of crest cells and the height of the step.
The next table shows trials of flow from a pond over a level crest and down a drop: the ratio of the discharge to the
critical-flow discharge given by the total head on the crest.

| Number of crest cells | Height of the step (relative to the grid spacing) | No correction (`f_gravity_correction = 0`) | Default | `f_overfall = 1` |
|---|---|---|---|---|
| 1 | 2 or less both in front and beyond | 1.5 to 25 | 0.85 to 9.9 | 1.00 to 1.12 |
| 1 | 5 or more in front or beyond | 1.9 to 36 | 0.06 to 5.6 | 1.00 |
| 2, 5 | 1 or less both in front and beyond | 0.84 to 0.97 | 0.85 to 0.94 | 0.85 to 0.98 |
| 2, 5 | wall in front of 2 to 30 | 0.85 to 1.06 | 0.10 to 0.84 | 0.88 to 1.10 |
| 2, 5 | drop beyond of 2 to 10 | 0.77 to 0.90 | 0.86 to 1.00 | 0.86 to 1.04 |
| 2, 5 | drop beyond of 30 to 100 | 0.73 to 0.81 | 0.06 to 1.03 | 0.98 to 1.04 |

(One-dimensional, grid spacing 10 m, critical depth 0.02, 0.1 and 0.4 times the grid spacing, roughness coefficient 0.005.
The excess of a one-cell crest grows as the overflow depth becomes smaller relative to the grid spacing.)

- **Crests of two cells or more.** The excess pull acts only within the cell next to the edge; the flow becomes critical in
  the cell upstream of it, which sets the discharge. Even without the correction, the discharge stays within 0.73 to
  1.06 times critical flow.
- **One-cell crests.** Water enters the edge cell, thinned and accelerated by the pull, straight from the upstream pond.
  There is no place where the flow becomes critical, so the discharge becomes too large. The correction weakens the pull,
  but the excess does not go away. When the downstream level is below the crest, the pull is stronger and the excess
  larger still (§5.4).
- **High steps.** The correction acts too strongly, the force that pushes the water out approaches 0, and the discharge
  becomes too small (§2.2). `f_gravity_correction = 3` also removes the shortfall for high walls in front, but not the one
  for large drops beyond.

### 3.3 f_overfall = 1

With `f_overfall = 1` in `&list_enc`, flows over and down steps are treated as follows. No weir formula and no empirical
coefficient is used: a floor and a cap are put on the force and the discharge of the shallow water equations, only at the
edges of steps. The combination is ENCflow's own.

![Step-edge ratio, floor of the force, cap for one-cell crests](../../figs/overflow_overfall_en.svg)

**Figure 4:** The three parts of `f_overfall = 1`. (a) Step-edge ratio $`r_s`$ (formula values). Orange edges are treated
as edges of steps. (b) Floor of the force. (c) Cap on the discharge of the edge that climbs to a one-cell crest.

**Step-edge ratio.** On an edge between two cells whose ground levels differ, let H be the higher cell, L the lower cell
and B the cell on the side of H opposite to L. The ground levels $`z_H`$, $`z_L`$, $`z_B`$ give the following ratio.

```math
r_s = 1 - \min\!\left(\max\!\left(\frac{z_B - z_H}{z_H - z_L},\ 0\right),\ 1\right)
```

It is 1 (the edge of a step) if the ground of the higher side is level or descends beyond, 0 (the middle of a slope) if it
keeps rising at the same gradient, and changes continuously in between. There is no threshold of the gradient or of the
drop. If $`B`$ is outside the computed area, the ratio is 0.

**Floor of the force.** On the edge of a step, the force that moves the water (per unit mass) is not allowed to become
smaller than the difference of the hydrostatic pressures of the water above the ground of the higher side.

```math
\lvert F \rvert \ge r_s\,g\,\frac{\lvert d_H - d_L \rvert}{\Delta s},
\qquad
d_H = h_H,
\qquad
d_L = \max(z_L + h_L - z_H,\ 0)
```

$`\Delta s`$ is the distance between the cell centres. Counting only the water above the ground of the higher side is the
same idea as hydrostatic reconstruction[^audusse04] and as the way the flow depth between cells is taken in[^bates10].

**Cap for one-cell crests.** On an edge whose receiving cell is higher than the sending cell (a climbing edge), and only
if the ground falls beyond the crest, the discharge per unit width is limited to critical flow for the upstream total head
$`E`$ (measured from the crest).

```math
\lvert q \rvert \le c\,\sqrt{\tfrac{8}{27}}\,\sqrt{g}\,E^{3/2}\,\max\!\left(1,\ \frac{E}{D}\right)
```

$`D`$ is the drop from the crest R to the lowest ground of the three neighbours beyond (in the direction of flow and at
±45°; $`k = 1, 2, 3`$). If the neighbour in the same direction as seen from the sending cell S is lower as well, that
descent is subtracted.

```math
D = \max_{k}\left\{\,(z_R - z_{R,k}) - \max(z_S - z_{S,k},\ 0)\,\right\}
```

$`z_{R,k}`$ and $`z_{S,k}`$ are the ground levels of the neighbours of R and of S in the same direction $`k`$. The
subtraction keeps the side walls of steep valleys from being taken for crests. On an edge that climbs obliquely from the
valley floor to the side wall, the next side-wall cell downstream is lower by the slope of the valley × the grid spacing. The
side wall keeps rising beyond and is not a crest. The floor cell descends by the same amount to the next floor cell
downstream, so the subtraction gives 0. For the same reason $`D`$ is nearly 0, and there is no limit, on edges that climb
slightly along the crest of a levee. On edges that cross a levee standing on level ground there is no descent on the
sending side, and $`D`$ is simply the drop beyond the crest.

If $`D`$ is 0 or less (the crest continues for two cells or more, or the ground rises beyond), there is no limit. For
steps whose drop is smaller than the head, the limit is relaxed by up to $`E/D`$, so that the small humps of a bumpy bed
do not act as resistance. $`c`$ is the cosine between the direction of the edge and the velocity (1/√2 or more); it makes
the total passage width of the edges in eight directions equal to the length of the crest
([Choosing the diagonal share d](diagratio.md)). The downstream level is not used: if submergence makes the discharge
smaller than this limit, nothing happens.

A steady flow with total head $`E`$ never carries more than critical flow, so a cap on climbing edges does not act on flows
that are solved correctly. The same cap on descending edges would throttle the change from subcritical to supercritical
flow, so none is put there.

### 3.4 Effect

![Results of test/overfall](../../../test/overfall/en/figs/result.svg)

**Figure 5:** Results of the verification case [test/overfall](../../../test/overfall/en/README.md). Orange is the
default 0, blue is 1.

- **Free overflow.** For one-cell and three-cell crests alike, with drops of 0.3 to 30 times the grid spacing and walls in
  front of 0.5 to 30 times, the discharge is 0.83 to 1.02 times critical flow (the default gives 0.11 to 8.55 times for
  one cell and 0.10 to 1.00 times for three cells). The exception is 1.35 times for a one-cell crest whose drop is only
  0.6 times the total head.
- **Submerged overflow.** The same as free overflow up to $`t/E`$ = 0.8, 0.87 times at 0.91 (three-cell crest) and 0.5
  times at 0.98 to 0.99.
- **Oblique overflow.** For one-cell levees at 0°, 26.6° and 45° to the grid axis, the discharge per unit length of the
  levee is 1.00, 1.09 and 1.00 times critical flow (the default gives 2.4 to 2.5 times).
- **Steep slopes and steep valleys.** The depths on uniform slopes of 0.3 to 3, and the flow in straight valleys with a
  floor one cell wide (slopes of 0.25 to 0.5), are exactly the same as in the default computation.
- **Bumpy beds.** The mean depth on a slope with bumps of ±0.3 m in every cell differs from the default by less than 1 %.

## 4. How to use it

### 4.1 Choosing how to represent a levee or weir

| Width of the crest | Representation | Notes |
|---|---|---|
| Two cells or more in the flow direction | terrain cells | `f_overfall = 1` if the step in front is higher than the grid spacing or the drop beyond exceeds 10 cell widths. With side slopes and a crest of three cells or more, `f_gravity_correction = 3` gives a better upstream water level (§5.4) |
| One cell | terrain cells and `f_overfall = 1` | join the crest cells by their sides (note below). Do not use the depth and velocity of the crest cells |
| Thinner than the grid (channels, coasts, paddy ridges) | virtual walls (`fn_bank`, `fn_seawall`, paddy plots) | the velocity of the river does not affect the overflow. Examine the uncertainty of the overflow coefficient by changing `bank_cw` |
| Thinner than the grid (road and railway embankments, secondary levees) | an embankment one cell wide and `f_overfall = 1` | the difference from the experiments on a road embankment is in §5.4. Virtual walls can be placed only along the edges of channels, the sea mask and paddy plots. The embankment takes up the area of one cell. [teton_dam](../../../examples/teton_dam/en/README.md) shows how to keep crests from finer elevation data |
| Pipes, gates, stairs | culverts | [structures](structure.md) |

**Note: join the crest cells by their sides.** When an oblique levee is a single line of cells and the crest cells touch
only at their corners, water leaks through the diagonal edges between them without going over the crest. In a trial, the
discharge became 5.6 to 8 times critical flow. Arrange the cells like stairs, always sharing a side
([Eight and four neighbours](connectivity.md)).

### 4.2 When a levee made of terrain is overtopped

There is no switch to a formula: the water crosses the crest cells by the shallow water equations. Whether the discharge
is right depends on the number of crest cells. The next table shows trials of flow over a levee with a crest 5 m wide, a
height of 4 m and side slopes of 1:2 (roughness coefficient 0.02; ratio to critical flow).

| Grid spacing | Number of crest cells | Default: overflow depth 0.3 m | Default: 1.0 m | `f_overfall = 1`: 0.3 m | `f_overfall = 1`: 1.0 m |
|---|---|---|---|---|---|
| 1 m | 5 | 0.90 | 0.93 | 0.91 | 0.94 |
| 2.5 m | 3 | 0.82 | 0.88 | 0.84 | 0.91 |
| 5 m | 1 | 1.70 | 1.22 | 1.00 | 1.00 |
| 10 m | 1 | 3.23 | 1.96 | 1.00 | 1.00 |

Honma's free overflow is 0.91 in this ratio. When the downstream level rises (overflow depth 1 m, grid spacing 2.5 m,
`f_overfall = 1`), the ratio stays at 0.95 or more up to $`t/E \approx 0.9`$ and becomes 0.79 at 0.95. This is more than
Honma's submerged formula because the water level recovers on the downstream slope, the same tendency as in the
experiments on embankments (§1.3). The difference from those experiments themselves is in §5.4.

To lower the crest by erosion, lower the ground of the breach with [prescribed bed motion](bedmotion.md) (example
[levee_breach](../../../examples/levee_breach/en/README.md)), or solve it with a [movable bed](geomorph.md) (the example
[breach_flume](../../../examples/breach_flume/en/README.md) compares both with the measurements of a laboratory experiment, and
[breach_mississippi](../../../examples/breach_mississippi/en/README.md) with field measurements at the breach of a large river).

### 4.3 Flow crossing at an angle

- **Virtual walls.** The water levels on the two sides alone set the discharge; neither the direction nor the speed of the
  incoming water is used. If the water upstream is slow, this is enough (§1.4). Where a fast flow along a river spills
  over sideways, look at the change of the coefficient with `bank_cw`.
- **Levees made of terrain.** The shallow water equations solve everything, including the flow along the crest. In trials
  of side overflow over a one-cell levee from a river flowing along the crest at 1.5 to 3 m/s, the discharge was 1.04 to
  1.13 times critical flow (`f_overfall = 1`; relative to the head of the flow at right angles to the crest). The default
  gives 2.35 to 2.55 times, and a three-cell crest gives 0.74 to 0.76 times with either setting.

### 4.4 Terrain with steep slopes and cliffs

- **Steep slopes.** Compute with the defaults. There is no need to switch to a free-overfall formula. Even with
  `f_overfall = 1`, the results on uniform slopes do not change, and the mean depth on bumpy slopes differs by less than
  1 % (§3.4).
- **Cliffs, waterfalls, check dams, edges of cuts.** To look at the discharge, or the upstream water level, where water
  crosses or falls off a step higher than the grid spacing, set `f_overfall = 1`. Even for a cliff smoothed over 2 to 3 cells
  by the DEM, the discharge leaving the upper surface is 0.95 to 1.02 times critical flow (trials).
- **Terrain with both.** In a DEM of mountains, slopes and cliffs are mixed. `f_overfall = 1` tells them apart edge by
  edge, so there is no need to specify places. A slope that keeps rising, such as the side wall of a valley, is treated
  neither as the edge of a step nor as a crest (§3.3; in winding valleys the cap still acts on some of the edges that climb
  the side walls, §5.1).
- **Debris flows.** For debris flows in steep valleys, keep the default 0 (§5.1).

### 4.5 Checking the overflow discharge

When a levee or weir made of terrain is the key point of a computation, obtain the following ratio from the results.

1. Two to three cells upstream of the crest, read the depth $`h`$, the ground level $`z`$ and the velocity $`V_n`$ at
   right angles to the crest, and compute the head from the crest,
   $`E_n = z + h - z_{\text{crest}} + V_n^2/2g`$.
2. Obtain the discharge $`q`$ per unit length of the crest from a flux transect ([measurement](record.md)) or from the rate
   at which the volume of water stored downstream grows.
3. Compute $`q/(1.70\,E_n^{3/2})`$. For free overflow, 0.8 to 1.1 is the guide.

| Ratio | Possible cause | What to do |
|---|---|---|
| Larger than 1.2 | The crest is one cell wide. The crest cells are joined only at their corners | set `f_overfall = 1`, widen the crest to two cells, or correct the way they are joined |
| Smaller than 0.7 | The step is high and the default correction acts too strongly | set `f_overfall = 1` |
| Same | The downstream side is submerged. The crest is long and rough | the result may be right. Look at the downstream level and at how the water surface falls along the crest |

## 5. What it cannot do, and the limits of accuracy

### 5.1 List

- **The falling nappe.** Water only moves horizontally into the cell below the step. The distance the nappe flies, the
  impact where it lands, the air behind it and the vortices at the landing point are not represented. What is right is the
  discharge over the step; the depth and velocity in the few cells right below it are only a guide.
- **Depth and velocity in the crest cell.** With a one-cell crest, the depth in that cell varies between 0.2 and 1 times
  the critical depth with the conditions (the real depth at the edge is about 0.7 times). To look at the velocity, shear
  stress or scour on the crest, represent the crest with three cells or more.
- **Sharp-crested weirs, and weirs whose overflow depth is about the width of the crest.** The curvature of the streamlines
  makes the coefficient larger, but it does not enter the shallow water equations.
- **Low one-cell steps.** If the drop beyond a one-cell crest is smaller than the total head, some excess remains even with
  `f_overfall = 1`. In trials it was 1.3 to 1.4 times when the drop is 0.75 times the total head, and 1.1 to 2.2 times when
  it is 0.35 to 0.6 times (the default gives 1.3 to 2.9 times). Where a low embankment is deeply covered by water, make the
  crest two cells or more.
- **Overflow length of virtual walls.** The overflow per unit length of the wall is the value of the formula for walls
  along a grid axis and at 45°. In between it is larger, because a wall drawn as a staircase is counted longer than it is
  (at most 8 % on square cells, at 22.5°). Relative to critical flow it is 0.91 to 0.98 times. On rectangular cells the
  difference is larger, up to 20 % for an aspect ratio of 1.5
  ([Channels explained](channel_models.md#length-of-the-wall-and-passage-widths-of-the-edges) §1).
- **Winding steep valleys, and high ground jutting into a valley.** The cap for one-cell crests of `f_overfall = 1` does not
  act on the side walls of straight valleys, but in winding valleys it still acts on some of the edges that climb the side
  walls. In trials with valleys whose floor is one cell wide and winds with an amplitude of 60 m and a wavelength of 400 m
  (slopes of 0.25 and 0.5, 10 m grid), the mean depth on the floor differed by 0.1 % and the depth in a single cell by up to
  0.10 m (depth 4 to 6 m). In a trial of a flood in the mountains (Chichibu, 100 m grid), the cap acted where water crosses
  a single cell several metres higher than the valley floor, at bends and spurs of the valley, on edges carrying 0.4 % of the
  flow. The peak discharge changed by less than 1 %, but where the flow over such a cell fell to about half, the maximum
  depth on the floor next to it rose from 3.7 m to 4.8 m.
- **Debris flows in steep valleys.** Where the collapsed material piles up on the valley floor, heaps form whose height
  changes by 10 m within one or two cells, and their edges are treated as steps. In trials with
  [examples/debris_fan](../../../examples/debris_fan/en/README.md), `f_overfall = 1` increased the sediment left in the valley
  by 3 to 8 % on the 10 m grid and by 18 % on the 5 m grid, and reduced the sediment reaching the fan by 2 to 3 % and by
  8 %, which moves the amount reaching the fan away from the default computation on a finer grid.
- **Settings it works with.** `f_overfall = 1` can be used only on the ENC grid with the dynamic wave
  (`f_govequation = 0`).
- **Steep channels in which drops follow one another.** Under conditions where the velocity fluctuates strongly,
  `f_overfall = 1` can make its peaks larger. One configuration of
  [test/cascade](../../../test/cascade/en/README.md) with the former settings of the advection term stops because the Courant
  number exceeds 1 (it reaches 0.81 even with `f_overfall = 0`). The configuration with the default advection term does not
  stop, and its mean discharge changes by less than 0.1 %.

### 5.2 Comparison with an experiment: an oblique weir with an opening

An experiment on a weir that crosses a channel obliquely (Une and Ohmoto, 2018)[^une18] was used to see how much can be
computed. A channel 0.4 m wide with a gradient of 1/500 is covered with sand of 1.7 mm mean diameter, and the weir is
placed at 30° from the direction at right angles to the flow. The discharge is 4.3 L/s, the downstream depth 6.5 cm, the
height of the weir 2.5 to 4.5 cm and the overflow depth 1 to 3 cm; the overflow is submerged in every condition. Some
conditions have an opening 10 cm wide in the middle of the weir, others have none. The flow, too weak to move the sand
away from the weir, ran for 24 hours or more.

The computation uses a grid spacing of 1 cm, a roughness coefficient of 0.015 and `f_overfall = 1`, and the bed stays flat.
The scour was examined separately with a computation in which the sand moves ([movable bed](geomorph.md)).

| Quantity | Experiment | Computation |
|---|---|---|
| Depth upstream of the weir | about 5.5 cm | 5.3 to 5.8 cm |
| Velocity 20 to 50 cm downstream of the weir, no opening (weir height 3 cm) | 20 to 30 cm/s near the left bank, below 10 cm/s in parts of the centre and toward the right bank | 19 cm/s toward the left bank, about 16 cm/s elsewhere |
| Velocity in the same range, with the opening (weir height 3 cm) | about 25 cm/s downstream of the opening, about 10 cm/s near the banks | 18 to 21 cm/s downstream of the opening, 13 to 16 cm/s toward the banks |
| Largest scour depth | 9.8 cm without the opening (along the left bank), 10 cm with it (at the tip of the weir facing the opening) | 1.0 cm without the opening, 0.8 cm with it (both in cells touching the weir) |

(The velocities of the experiment were measured 2 cm below the water surface and read from the figures of the paper; those
of the computation are averages over the depth.)

- **What agrees.** The upstream water level, and the water turning toward the normal of the weir after crossing it, which
  brings it to the left bank (§1.4).
- **What comes out too weak.** The concentration on the left bank and the fast streak downstream of the opening. The
  velocities of the experiment were measured after the bed had been scoured, so part of the difference comes from the
  shape of the bed.
- **What cannot be computed.** The scour. Even in the computation in which the sand moves, only the cells touching the weir
  and those in the opening were scoured, and the depth stopped at about 1 cm. More than 3 cm away from the weir, the computed
  dimensionless shear stress is at most 0.03 and does not reach the value at which this sand starts to move (about 0.04 by
  Iwagaki's formula). The paper explains the scour in the experiment by vertical flow. Without the opening, the vortex of the
  curving flow (a secondary flow) points down near the left bank, at about 75 % of the cross-sectional mean velocity. With the
  opening, the vortex that forms in front of the weir points down at the tip of the weir. The depth-averaged shallow water
  equations contain neither flow.

Use a computation of such a flow to look at the discharge, the water level and the rough direction of the flow, and estimate
the scour depth right below the weir from experiments, empirical formulas or three-dimensional computations (the same applies
to [local scour around bridge piers and structures](usecases.md#uc-local-scour) in the use cases).

### 5.3 Comparison with an experiment: a step up from a reservoir to a channel

In an experiment in which the gate of a reservoir is opened suddenly and the water flows into a dry channel (Soares Frazão
and Zech, 2002)[^soares02], the bed of the reservoir is 0.33 m below that of the channel, and the water enters the channel
over the step. The example [dambreak_bend](../../../examples/dambreak_bend/en/README.md) computes it on a grid of 2.06 cm
(the step is 16 times the grid spacing). The flow out of the reservoir and the times when the front advancing in the channel
reaches 7 points are as follows.

| Setting | Discharge (ratio to the critical flow for the water level of the reservoir) | Arrival times of the front (ratio to the experiment) |
|---|---|---|
| Default | 0.15 | 2.2 to 2.7 |
| `f_overfall = 1` | 0.98 | 0.92 to 1.16 |

In the default computation, the shortfall for a high wall in front (§3.2) appears as it is, and the water level in the channel
does not reach half the experimental one. With `f_overfall = 1` the arrival times of the front differ from the experiment by
0.11 s or less (both with `f_front_velocity = 1`).

### 5.4 Comparison with an experiment: a road embankment

The example [embankment_flume](../../../examples/embankment_flume/en/README.md) computes the experiments on 1:9 models of the
embankment of a two-lane road[^kindsvater64]. In prototype dimensions the embankment is 3.2 m high, the roadway is 9.1 m wide,
the side slopes are 1:2 and the overflow depth is 0.2 to 2 m. The next table gives the results of the 45 tests that were
computed with different settings. The discharge is the ratio to the experiment at the same water levels; each range is the
smallest and the largest of the means over bins of the water level. The difference of the upstream level is computed minus
measured at the same discharge (smallest and largest, prototype dimensions).

| Representation of the roadway | Discharge, free overflow | Discharge, submerged overflow | Difference of the upstream level: free overflow | Submerged overflow |
|---|---|---|---|---|
| 18 cells (grid spacing 0.5 m) | 0.97 to 1.01 | 1.05 to 1.42 | −1 to +6 cm | −7 to +1 cm |
| 9 cells (1 m) | 0.97 to 1.02 | 1.04 to 1.23 | −1 to +6 cm | −5 to +1 cm |
| 9 cells, `f_gravity_correction = 3` | 1.01 to 1.04 | 1.06 to 1.21 | −1 to 0 cm | −5 to 0 cm |
| 3 cells (3 m) | 0.97 to 1.08 | 0.95 to 0.97 | −2 to +6 cm | −1 to +4 cm |
| 2 cells (4.6 m) | 1.04 to 1.10 | 0.91 to 0.93 | −6 to −1 cm | 0 to +5 cm |
| 1 cell (9.1 m) | 1.47 to 1.67 | 1.03 to 1.10 | −45 to −5 cm | −5 to 0 cm |
| 1 cell, `f_overfall = 1` | 1.01 to 1.06 | 1.04 to 1.08 | −1 to 0 cm | −4 to 0 cm |
| virtual wall (1-cell grid) | 0.90 to 0.95 | 0.71 to 0.85 | 0 to +18 cm | +3 to +20 cm |
| virtual wall, `bank_cw = 0.385` | 0.98 to 1.05 | 0.77 to 0.86 | −1 to +4 cm | +2 to +14 cm |

![Experiments on a road embankment, and computations with different grids and settings](../../../examples/embankment_flume/en/figs/grid.svg)

**Figure 6:** Discharge over the embankment (ratio to critical flow) against the downstream level (horizontal axis $`t/E`$; the
closer to 1, the deeper the submergence). Black: experiment, blue: default, orange: `f_overfall = 1` (lower right: virtual
wall). The points on the left (near 0.5) are free overflow.

- **With a one-cell crest, `f_overfall = 1` is needed.** With the default, the free-overflow discharge is 50 to 70 % too large
  and the upstream level is up to 45 cm too low (the excess of §3.2). For the free overflow in the table, the downstream
  level was set to half the overflow depth. When it is below the crest, the default gives 1.5 to 6.3 times the measured
  discharge, and the error is largest for thin flow. With `f_overfall = 1` it is 0.99 to 1.08 times whatever the
  downstream level (values of single tests).
- **On a finer grid, submerged overflow moves further from the experiment.** In the experiment, the flow separates at the
  downstream shoulder with a large eddy below it, and about 0.4 times the velocity head on the crest is lost. The shallow water
  equations do not contain this loss. What the computation loses comes from the coarseness of the grid: about 0.2 times with
  nine cells and 0.14 times with 18. The grids with two and three cells are closer to the experiment because they lose 0.5 to
  0.6 times, close to the loss in the eddy. They will not necessarily agree for embankments of other shapes.
- **In deep free overflow, the steep-slope gravity correction makes the discharge too small.** Over the upstream slope the water
  surface is almost level and the water does not flow along the slope, but the correction (`f_gravity_correction = 2`) still acts
  there ([Steep-slope gravity correction](steep_slope.md#62-what-it-cannot-do-and-accuracy-limits) §6.2).
- **With `f_gravity_correction = 3`, deep free overflow agrees, too.** This setting removes the correction where the water surface
  is level and applies the same correction as 2 where the water runs down along the slope. Free overflow then agrees with the
  experiment to about 1 % at overflow depths of 0.8 m or more, too. The depth of the water running down the downstream slope is
  within about 5 % of the experiment with both 2 and 3 (18 cells across the roadway). Without the correction (0), the upstream
  level is right, but the water on the slope is about 10 % too shallow. Setting 3 agrees better when the crest has three cells or
  more. With two cells, the default (2) agrees better, because its superfluous correction offsets the excess discharge of the
  coarse grid.
- **The difference is small for low embankments and large for rough surfaces.** For embankments 1.6 m and 0.8 m high, the
  submerged discharge is 0.95 to 1.03 times the measured one. With wire mesh or lead shot on the surface, it is 1.05 to 1.46 times.
- **A virtual wall gives too little discharge.** Expressed as a coefficient of the same form as Honma's formula, the measured free
  overflow is 0.36 to 0.40, more than the default 0.35. Honma's formula also starts to reduce the discharge at a lower downstream
  level (§1.3). With `bank_cw` = 0.385, the value for critical flow, free overflow agrees within 5 %, but submerged overflow stays
  14 to 23 % too small.

## 6. Verification cases

- **[test/overfall](../../../test/overfall/en/README.md)** — `f_overfall`. Free overflow and submergence over one-cell and
  three-cell crests, oblique levees, still water, uniform steep slopes, a bumpy slope, steep valleys.
- **[test/brink](../../../test/brink/en/README.md)** — the free overfall at the outlet of a pond. The water-surface profile
  and the position of the hydraulic jump are compared with one-dimensional theory.
- **[test/slopefric](../../../test/slopefric/en/README.md)** — uniform-flow depth of thin flows on steep slopes.
- **[test/wallpond](../../../test/wallpond/en/README.md)**, **[test/bankhalo](../../../test/bankhalo/en/README.md)** — ponds
  beyond virtual walls, and deeply submerged levees.
- **[test/wallflow](../../../test/wallflow/en/README.md)** — the overflow of virtual walls (levees, seawalls, paddy ridges),
  the velocity in the cells next to them and the discharge of breaches equal the values of the formula per unit length of the
  wall, whatever its direction.
- **[test/breachflow](../../../test/breachflow/en/README.md)** — falling and submerged flow through a virtual-wall levee
  breached to the ground.
- **[test/culvert](../../../test/culvert/en/README.md)**, **[test/floors](../../../test/floors/en/README.md)** — the weir
  formula of culverts and stairs.
- **[examples/levee_breach](../../../examples/levee_breach/en/README.md)** — overtopping and breaching of a levee made of
  terrain.
- **[examples/breach_flume](../../../examples/breach_flume/en/README.md)** — the discharge in a laboratory experiment in which a
  sand levee fails by overtopping, computed with a levee made of terrain and with a virtual wall.
- **[examples/breach_mississippi](../../../examples/breach_mississippi/en/README.md)** — the discharge through the breach of a large
  river whose bed is lower than the land, computed with a levee made of terrain and with a virtual wall.
- **[examples/reservoir_sediment](../../../examples/reservoir_sediment/en/README.md)** — the overflow section of a dam made
  of terrain (two-cell crest).
- **[examples/retention_basin](../../../examples/retention_basin/en/README.md)** — an overflow levee of virtual walls, and
  the range of `bank_cw`.
- **[examples/dambreak_bend](../../../examples/dambreak_bend/en/README.md)** — a high step up from a reservoir to a channel
  (§5.3).
- **[examples/embankment_flume](../../../examples/embankment_flume/en/README.md)** — free and submerged overflow of a road
  embankment, compared with flume experiments (§5.4).
- **[examples/teton_dam](../../../examples/teton_dam/en/README.md)** — the flooded area of a real flood, computed with and without
  the crests of roads, railways and levees kept as embankments one cell wide.

## Related documents

- [Hydraulics of structures and boundaries](hydraulics.md) — the basis of the coefficients of Honma's formula, coefficients
  of side overflow, culvert formulas
- [Channels explained](channel_models.md) — how the crest of virtual walls is set, hydraulic modes, width of a breach
- [Steep-slope gravity correction](steep_slope.md) — the equations of `f_gravity_correction` and where they apply
- [The cap on the edge depth toward higher ground](dry_head_cap.md) — `f_dry_head_cap`, which keeps water from climbing to
  ground higher than its energy head
- [Eight and four neighbours](connectivity.md) — how to join crest and wall cells
- [Shallow water flow computation](swflow.md) — list and defaults of the parameters of `&list_enc`
- docs/developer.md §201, §203 and §226 (record of the design, trials and verification)

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Critical flow and broad-crested weirs)
[^nptel]: Thandaveswara, B. S.: Hydraulics, Unit 10.2 (free overfall). NPTEL, Indian Institute of Technology Madras. https://archive.nptel.ac.in/content/storage2/courses/105106114/pdfs/Unit10/10_2.pdf (the depth at the edge is 0.715 times the critical depth)
[^kindsvater64]: Kindsvater, C. E. (1964): Discharge characteristics of embankment-shaped weirs. U.S. Geological Survey Water-Supply Paper 1617-A. https://pubs.usgs.gov/wsp/1617a/report.pdf (the free-overflow coefficient of embankment-shaped weirs is nearly equal to the ideal critical-flow value 3.09 (ft, s), and submergence begins near t/H1 = 0.84 on a smooth surface)
[^honma40]: Honma, M. (1940): Discharge coefficients of low overflow weirs (in Japanese). *Journal of the Japan Society of Civil Engineers*, 26(6), 635–645; 26(9), 849–862. (Honma's formula; coefficients 0.35 and 0.91)
[^iwasa80]: Iwasa, Y., Inoue, K. and Mizutori, M. (1980): Hydraulic analysis of overland flood flows by means of numerical method (in Japanese). *Annuals of the Disaster Prevention Research Institute, Kyoto University*, 23 B-2, 305–317. https://www.dpri.kyoto-u.ac.jp/nenpo/no23/23b2/a23b2p21.pdf (treating an embankment as a linear structure with an overflow formula instead of raising the ground of the cells; Honma's formula for the inflow through a breach)
[^tuflow]: BMT: *TUFLOW Classic/HPC User Manual 2026.0*, 7.4.2 2D Upstream Controlled Flow (Weirs and Supercritical Flow). https://docs.tuflow.com/classic-hpc/manual/2026.0/CLASpecific-2.html (the weir formula is used only where the gradient of the ground is opposite to that of the water surface)
[^tuflowhpc]: BMT: *TUFLOW Classic/HPC User Manual 2026.0*, chapter on TUFLOW HPC. https://docs.tuflow.com/classic-hpc/manual/2026.0/HPC-specific-2.html (in the description of sub-grid computation: the test that limits the water-surface gradient can be triggered by mistake in water flowing thinly down a slope)
[^audusse04]: Audusse, E., Bouchut, F., Bristeau, M.-O., Klein, R. and Perthame, B. (2004): A fast and stable well-balanced scheme with hydrostatic reconstruction for shallow water flows. *SIAM Journal on Scientific Computing*, 25(6), 2050–2065. (Hydrostatic reconstruction. Not read in full; the contents follow the description in the next reference)
[^delestre12]: Delestre, O., Cordier, S., Darboux, F. and James, F. (2012): A limitation of the hydrostatic reconstruction technique for Shallow Water equations. *Comptes Rendus Mathematique*, 350, 677–681. doi:10.1016/j.crma.2012.08.004 (https://arxiv.org/abs/1206.4986)
[^morales13]: Morales de Luna, T., Castro Díaz, M. J. and Parés, C. (2013): Reliability of first order numerical schemes for solving shallow water system over abrupt topography. *Applied Mathematics and Computation*, 219, 9012–9032. doi:10.1016/j.amc.2013.03.033 (https://arxiv.org/abs/1210.6265)
[^chen17]: Chen, G. and Noelle, S. (2017): A new hydrostatic reconstruction scheme based on subcell reconstructions. *SIAM Journal on Numerical Analysis*, 55(2), 758–784. doi:10.1137/15M1053074
[^bates10]: Bates, P. D., Horritt, M. S. and Fewtrell, T. J. (2010): A simple inertial formulation of the shallow water equations for efficient two-dimensional flood inundation modelling. *Journal of Hydrology*, 387(1–2), 33–45. doi:10.1016/j.jhydrol.2010.03.027. (The flow depth between cells is taken as the higher water level minus the higher ground level. Not read in full)
[^une18]: Une, H. and Ohmoto, T. (2018): Effects of oblique weir with an opening on river bed and flow structure (in Japanese). *Journal of Japan Society of Civil Engineers, Ser. B1 (Hydraulic Engineering)*, 74(5), I_829–I_834.
[^soares02]: Soares Frazão, S. and Zech, Y. (2002): Dam break in channels with 90° bend. *Journal of Hydraulic Engineering*, 128(11), 956–968. doi:10.1061/(ASCE)0733-9429(2002)128:11(956)
