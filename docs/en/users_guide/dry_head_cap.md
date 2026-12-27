# The cap on the edge depth toward higher ground (f_dry_head_cap)

> English mirror of docs/users_guide/dry_head_cap.md. The Japanese file is the master copy.

[Advection schemes](advection.md) | [Shallow water chapter](swflow.md) | [User's guide index](../users_guide.md)

This page explains the rule that caps, by the energy head, the depth on edges
toward ground above the water surface (banks, the land behind them, valley
walls). It describes what `f_dry_head_cap` of `&list_enc` (default 4)
prevents, how options 1 to 5 differ, their limits, and what to set to
reproduce earlier results. How the edge depth is defined in the first place
is in [ENC grid and time integration](encgrid.md), the advection schemes are
in [Advection schemes](advection.md), and the records of the design and the
numerical experiments (for developers) are in docs/developer.md §68.16 (1),
§108 (2), §110.24, §110.30 and §110.32 (3), §112.11, §113 and §114 (4), and
§221 (5) (in Japanese).

**Key points**

- The pressure term stops water from climbing onto ground above the water
  surface, but where the advection term wins, water can leak over at bore
  fronts and in incised channels. Capping the edge depth toward high ground by
  the energy head prevents it.
- 3 (an earlier default) caps climbing edges (edges where the bed
  of the receiver is above the bed of the sender), whether the receiver is dry
  or wet. The velocity head also counts the flow entering the sending cell.
  The time and amount at which channel water starts to spill onto a bank do
  not depend on the time step.
- The default 4 limits the speed of "the flow entering the sending cell" of 3
  from above by the mean velocity of the sending cell. In a one-cell-wide
  channel oblique to the grid, it keeps water from getting too early onto a
  bank that lies ahead of a diagonal link (§4.1; use it together with the
  three values of the advection term).
- In a river with sloping banks represented by a few cells, the default caps
  also act on the deeply submerged bank slopes, and the water level comes out
  somewhat high. 5 together with `f_hcap_upwind = 3` makes this error smaller
  (§4.2; not the default).
- Of the earlier defaults, 1 caps only while the receiver is dry, and 2 also
  caps a wet receiver as long as its bed
  is above the water level of the sender. Both take the velocity head from the
  velocity of the edge itself, so the onset of spilling depends on the time
  step.
- To reproduce cases computed or calibrated with an earlier version, set the
  defaults of that version explicitly (§7).

**Contents**

1. [What the rule prevents](#1-what-the-rule-prevents)
2. [Options](#2-options)
3. [Formula and idea of 3 (the basis of the default 4)](#3-formula-and-idea-of-3-the-basis-of-the-default-4)
4. [Limits of 3](#4-limits-of-3)
5. [1 and 2 (the earlier defaults)](#5-1-and-2-the-earlier-defaults)
6. [Verification cases](#6-verification-cases)
7. [Changes that altered results (for comparing with earlier versions)](#7-changes-that-altered-results-for-comparing-with-earlier-versions)
- [Related pages](#related-pages)

## 1. What the rule prevents

The pressure term stops water from climbing onto ground above the water
surface, but where the advection term wins, water can leak over at bore
fronts and in incised channels. `f_dry_head_cap` caps the edge depth toward
high ground by the energy head and prevents it (Figure 1(a) in §3).

1, 2 and 3 are all ENCflow's own rules built on the Bernoulli relation "water
does not climb onto ground above its energy head". $`\sigma`$ of 3 (§3) is the
same quantity as the flow depth between cells taken as "the higher water level
minus the higher bed level" in flood inundation models[^bates10]. Taking the
velocity head from the entering flow, its limit, and the harmonic-mean floor
are ENCflow's own.

## 2. Options

| Value | Edges that are capped | Where the velocity head comes from |
|---|---|---|
| 0 | none | — |
| 1 | edges whose receiving cell is dry | the velocity of the edge itself, $`u_n^2/2g`$ |
| 2 | as 1, and also edges whose receiver is wet but has its bed above the water level of the sender (with a transition at the threshold) | the same |
| 3 | climbing edges (the bed of the receiver above the bed of the sender), whether the receiver is dry or wet | the larger of the velocity of the edge itself and the flow entering the sending cell (for a supercritical flow, up to the specific energy of the critical flow of the same discharge) |
| 4 (default) | the same as 3 | the same as 3, except that the speed of the entering flow is limited from above by the mean velocity of the sending cell projected on the edge (§4.1) |
| 5 | the same as 3 | the same as 4. Only the floor on submerged steps changes, from the harmonic mean to the mean of the two sides (use with `f_hcap_upwind = 3`; §4.2) |

0 to 3 are the defaults of earlier versions, for reproducing the results of
those versions (§7). 1 prevents the leaks and the blow-up at bore fronts and in incised channels.
It does not act at ordinary wet/dry fronts, where it is the same as 0.

## 3. Formula and idea of 3 (the basis of the default 4)

3 caps the edge depth on climbing edges (edges where the bed of the receiver
is above the bed of the sender), whether the receiver is dry or wet, by

```math
h_e \le \max(w\,h_\mathrm{harm},\ \sigma + v_h,\ 0)
```

with the following symbols.

- $`\sigma`$: the water level of the sender minus the bed of the receiver (the
  thickness of the water that goes over).
- $`v_h = \max(u_n^2/2g,\ v_a)`$: the velocity head. $`u_n`$ is the velocity of
  this edge.
- $`v_a`$: the part of the flow entering the sending cell along the same line.
  When its speed $`u_a`$, i.e. the unit-width discharge of the next edge
  upstream divided by the depth of the sender $`h_s`$, is subcritical
  ($`u_a^2 \le g h_s`$), it is the velocity head $`u_a^2/2g`$, and when it is
  supercritical, it is the specific energy of the critical flow of the same
  discharge minus the depth of the sender, $`\tfrac{3}{2}h_c - h_s`$, where
  $`h_c = (u_a^2 h_s^2/g)^{1/3}`$ is the critical depth.
- $`h_\mathrm{harm}`$: the harmonic mean of the depths on both sides.
- $`w = \min(\max(\sigma/h_r, 0), 1)`$ ($`h_r`$ is the depth of the receiver).

![The cap on the edge depth of a climbing edge](../../figs/dry_head_cap_rule_en.svg)

**Figure 1:** The cap on the edge depth of a climbing edge (values 3 and 4). (a) Section across an edge from the sender s to the receiver r on higher ground. Without the cap, the edge depth is the mean of the depths on both sides (grey hatching), and when the edge velocity points toward r it carries water even though the water level $`\eta_s`$ is below the ground of r. The cap limits the edge depth to the part of the sender's energy head $`\eta_s + v_h`$ above the receiver's ground $`z_r`$, that is, to $`\sigma + v_h`$ (orange). (b) Besides the velocity $`u_n`$ of this edge, the velocity head $`v_h`$ counts the part $`v_a`$ of the flow entering the sender along the same line. Its speed $`u_a`$ is the unit-width discharge $`q_a`$ of the edge one step upstream divided by the depth $`h_s`$ of the sender. (c) The upper limit against the sender's water level when the receiver is dry (schematic). With 3 and 4 it rises continuously from the moment the energy head reaches the ground ($`\sigma = -v_a`$). With 1 and 2 the velocity of a closed edge returns to 0 every step, so where the edge opens is set by the velocity the edge gains in one step and depends on the time step (band); once open, the velocity grows and water enters at once (for the actual computation, see the result figure of [test/bankspill](../../../test/bankspill/en/README.md)). (d) Specific energy against depth at the same discharge. The velocity head is the horizontal distance from the line of zero velocity head to the curve. For a subcritical sender $`v_a = u_a^2/2g`$; for a supercritical sender, only the part of the actual velocity head up to the specific energy of the critical flow, $`\tfrac{3}{2}h_c`$, is counted (§4).

**Why the velocity head of the entering flow.** 1 and 2 take the velocity head
from the velocity of the edge itself, but the velocity of an edge closed by
the cap is reset to 0 every step, so whether the edge opens depends on the
time step, and water enters all at once at the moment it opens (the steps of
examples 1 and 2 in §5.2). 3 uses the velocity head of the entering flow, which has
a value even while the edge is closed, so water starts to enter thinly when
the energy head of the sender reaches the bed of the receiver and increases
continuously with the water level (Figure 1(c)). There is no transition (§5.2). For a bank
pocket directly ahead of the flow, the difference in the water level at the
onset of spilling between time steps of 6 s and 1.5 s is 0.001 m against
0.14 m with 2, and the rise of the depth in the minute of opening is 0.08 m
against 0.5–0.9 m ([test/bankspill](../../../test/bankspill/en/README.md)).

**The first term is a floor for submerged steps.** It is the harmonic mean
when the water level of the receiver is not above that of the sender. It is
nearly the mean of both sides for a gentle step, and close to 0 when the
receiver holds only a thin film. Without the floor a wave travelling up a
gentle slope becomes slower.

**Flow parallel to the bank.** There is no velocity head toward the bank, so,
as with 2, water does not climb onto a bank above the water level
([test/bankcap](../../../test/bankcap/en/README.md)).

## 4. Limits of 3

- **The rise of the water surface at the outer bank of a bend.** How much the
  water surface rises at the outer bank of a bend cannot be resolved by a
  one-cell-wide channel; what is satisfied is only that the level in the
  pocket does not exceed the energy head upstream.
- **Where a supercritical flow meets a high cell head-on.** Where a
  supercritical flow (a Froude number above 1) meets a high cell head-on, for
  example at a bend just below a drop, the entering flow is counted not by its
  velocity head itself but by the specific energy of the critical flow of the
  same discharge (Figure 1(d); it is determined by the discharge alone and is smaller
  than the actual specific energy; the height to which a supercritical flow
  runs up a bank directly ahead is counted on the low side). The velocity head
  is not counted as it is because the "speed of the entering flow" is taken as
  the discharge divided by the depth of the sender. For the same discharge,
  the gradient of the specific energy $`h + q^2/2gh^2`$ with respect to depth
  is $`1 - Fr^2`$, which is negative in a supercritical flow, so a slight
  change in depth changes the velocity head greatly in the opposite direction.
  If it is counted as it is, where a flow that has fallen over a drop meets a
  hillslope cell 8 m above the water level, the edge opens and closes and the
  discharge in the pool just downstream oscillates
  ([test/chutepool](../../../test/chutepool/en/README.md)). Even when it is
  counted by the specific energy of the critical flow, where a supercritical
  flow meets a bank, water climbs onto bank cells above the water level of the
  channel (in a run on the 100 m grid of the Chichibu basin, there are 3
  places where about 1 m of water sits on a cell 3–9 m above the maximum water
  level of the adjacent channel).
- **Runs where a movable bed reaches a free-outflow boundary.** With 3,
  erosion from the downstream end advances more easily than with 2 (with 2,
  the flow that crosses the sill of sediment deposited at the downstream end
  with the mean depth of both sides keeps the sill). Make the last few columns
  at the downstream end a non-erodible bed (a distribution with soil thickness
  0; `f_sdtype = 1` and `fn_sd`;
  [test/sedfeed](../../../test/sedfeed/en/README.md)).
- **Deeply submerged bank slopes.** The harmonic mean of the first term is
  smaller than the mean of the two sides, so where the ground slopes under deep
  water, as at the bank of a river, less water passes toward the bank. The flow
  from the bank back to the middle is also capped, by the depth of the shallow
  side (`f_hcap_upwind`). When a river with sloping banks is represented by a
  few cells, this raises the water level
  ([Advection schemes](advection.md#445-limits-of-the-default-rules) §4.4.5,
  [test/rivsect](../../../test/rivsect/en/README.md)). 5 together with
  `f_hcap_upwind = 3` makes it smaller (§4.2).
- **Edges of a channel where sand is deposited.** The cap acts only on the flow of
  water. With the default distribution of the bed load (`fluv_route = 0`) the sand
  flux of an edge comes from the velocities and depths of the two cells, so when
  less water passes over a climbing edge, the sand does not decrease in
  proportion. Sand keeps reaching the shallow bank just outside the channel, and
  the bank can grow to the water surface while only one cell wide and close the
  channel. In a run where a river 30 m wide (6 cells of 5 m) with a discharge of
  30 m³/s enters the sea, no mouth bar formed, and the channel extended straight
  offshore between narrow banks. With cells of half the size (2.5 m) the bank
  stays 0.6–0.7 m below the water surface, and the sand spreads sideways into a
  mouth bar (whether the cap is 2 or 4). On the 5 m grid too, with
  `f_dry_head_cap = 2`, or with `fluv_route = 1`, which lets the bed load follow
  the discharge of water through the edge ([sediment and landform
  change](geomorph.md#bedload-f_fluvial)), the bank does not grow to the surface
  and a mouth bar forms. When the discharge in the same channel is 1/10 (3 m³/s),
  however, the channel between the banks first grows straight offshore even with 2
  and even with cells of 2.5 m, and spreads sideways only after the banks break
  near the mouth. Much of this shape comes from the default distribution, which
  makes sand drift toward the deep side where the depth varies across the flow
  ("Distribution of the bed load over the 8 directions" in [sediment and landform
  change](geomorph.md#bedload-f_fluvial)). In a trial that aligned the direction of
  the sand with the discharge instead of the cell velocity, and also with
  `fluv_route = 1`, the straight channel does not last, and the sand spreads
  sideways early into a fan. In a run where sand is
  deposited along the edges of a channel, check with a finer grid or with one of
  these two settings whether the growth of the banks changes (developer.md §241).
- **Differences from 2.** Compared with 2, the results with 3 change; for
  example, the downstream peak falls by the amount that the step at the onset
  of spilling had added (how to reproduce earlier results is in §7).

### 4.1 4 (default): the speed of the entering flow limited by the mean velocity of the cell

The "speed of the entering flow" $`u_a`$ of 3 is the unit-width discharge of
the edge one step upstream divided by the depth of the sender. The unit-width
discharge of an edge is per passage width of that link, so on a diagonal link
of a one-cell-wide channel oblique to the grid (passage width 0.707 times the
grid spacing; [ENC grid and time integration](encgrid.md)) it is 1.41 times
the velocity of the channel. 3 counts this as it is in the velocity head, so
in a staircase channel (east and northeast links alternating; Figure 2) the run-up
height onto a bank cell lying ahead of a diagonal link (on the extension of
its line) is counted twice. When 2,000 m³/s flows through a staircase channel
whose banks are 10 m above the bed, a flow with a depth of 6.6 m and a
velocity head of 1.9 m is counted as having a velocity head of 3.7 m, water
gets onto the bank before the water level reaches it, and the channel becomes
deeper (configuration `zs` of
[test/stairbank](../../../test/stairbank/en/README.md): 8.05 m against 6.60 m
in the walls-only channel).

4 limits $`u_a`$ from above by the component, in the direction of the edge,
of the mean discharge $`(M, N)`$ of the sending cell (the unit-width
discharge in the actual direction of the flow, composed from the discharges
of the eight links).

```math
u_a \leftarrow \min\!\left(u_a,\ \frac{\max(M\,n_x + N\,n_y,\ 0)}{h_s}\right)
```

$`(n_x, n_y)`$ is the unit vector of the edge (from the sender to the
receiver). In a uniform flow and in a straight axis or diagonal channel the
two are the same value and nothing changes from 3. In a cell of a staircase
(entered through a diagonal link and left through an axis link) the mean
velocity of the cell points in the actual direction of the channel (26.6°),
and its component along the diagonal is 1.06 times the velocity of the
channel (the velocity head is 1.125 times, 2.1 m, and does not reach the
bank). The 2,000 m³/s of `zs` above becomes 6.60 m (the same as with walls
only). The treatment is original to ENCflow (developer.md §112.11 and §113).

![How value 4 caps the speed of the entering flow in a staircase channel](../../figs/dry_head_cap_stair_en.svg)

**Figure 2:** How value 4 caps the speed of the entering flow in a one-cell-wide staircase channel oblique to the grid (configuration `zs` of [test/stairbank](../../../test/stairbank/en/README.md), 2,000 m³/s). (a) A channel whose links alternate between east (axis) and northeast (diagonal), with bank cells (bed + 10 m) among its eight neighbours. The sender s is a cell entered through a diagonal link and left through an axis link; the receiver r is the bank cell on the extension of the incoming diagonal link (further along its line). (b) Speeds at s. The passage width of the diagonal link is 0.707 times the grid spacing, so its unit-width discharge divided by the depth is 1.41 times the channel velocity U (the velocity of the axis link): the $`u_a`$ of 3. The mean velocity of the cell is $`(M, N)/h_s = (U,\ U/2)`$, pointing in the actual direction of the channel (26.6°), and its diagonal component is 1.06U: the value at which 4 caps $`u_a`$. (c) Section along the line. The flow 6.6 m deep has a velocity head of 1.9 m, but 3 counts 3.7 m, so the energy head is above the bank and water gets onto the bank before the water level reaches it. Value 4 counts 2.1 m and the edge stays closed.

Use 4 together with `f_advection_donor = 4`, `f_advection_bend = 2` and
`f_advection_lateral = 2` of the advection term
([Advection schemes](advection.md) §4.4; the default is these four). When 4
alone is added to the rules of the old values of the advection term (3, 1,
1), there is a case where the ups and downs
of the discharge grow instead (in a run that steps the discharge up and down
on a reach cut out of the 50 m grid of the Chichibu basin, the largest
standard deviation of the discharge rises from 1,218 to 5,296 m³/s and the
maximum velocity in the domain from 26.8 to 41.3 m/s; developer.md §113). The
limits are those of 3 (§4). The height
to which the flow actually runs up the outer bank of a bend is counted only
by the component of the mean velocity of the cell.

### 4.2 5: the same edge depth in both directions on a deeply submerged slope

**What happens on a submerged slope.** Where the ground slopes under deep
water, as at the bank of a river, neighbouring cells have different depths
even when the water surface is almost level. The thickness of the water that
flows between the two cells should be the depth halfway down the slope (at the
edge), that is, the mean of the two depths. The two default caps use values
that differ between the two directions of the flow and are both smaller than
the mean (with a level surface).

| Direction of the flow | Cap that acts | Default edge depth |
|---|---|---|
| from the shallow side to the deep side (edge running down) | `f_hcap_upwind = 1`: up to the upstream depth | the depth of the shallow side |
| from the deep side to the shallow side (climbing edge) | the floor of `f_dry_head_cap = 4` (the first term of §3) | the harmonic mean of the two depths |

In a river with sloping banks represented by a few cells, the water moving
between the bank and the middle flows less easily, and the difference between
the two directions becomes a circulation that does not exist in reality. The
water level comes out higher by that much
([test/rivsect](../../../test/rivsect/en/README.md)).

**Use the two settings together.** `f_hcap_upwind = 3` takes the edges running
down and `f_dry_head_cap = 5` the climbing edges. On a submerged slope under a
nearly level surface, both make the edge depth the mean of the two sides (at
most twice the depth of the shallow side).

- **Climbing edge (`f_dry_head_cap = 5`)**: the harmonic mean in the first
  term of §3 is replaced by the following value. The rest is the same as 4.

  $`h_\mathrm{floor} = \min\left(\tfrac{1}{2}(h_s + h_r),\ 2h_r\right)`$

  The value $`2h_r`$ for a thin film in the receiver is the same as the limit
  of the harmonic mean.
- **Edge running down (`f_hcap_upwind = 3`)**: let u be the upstream cell, d
  the downstream cell, $`h`$ the depth, $`z`$ the bed level,
  $`\eta = z + h`$ the water level and $`u_e`$ the velocity of the edge. A
  margin is added to the cap at the upstream depth.

  $`h_e \le h_u + \varphi\,w\,x`$

  - $`x = \min\left(\tfrac{1}{2}\max(h_d - h_u - \lvert\eta_u - \eta_d\rvert,\ 0),\ h_u\right)`$:
    half the difference of the depths when the surface is level, which makes
    the limit the mean of the two sides. It is 0 once the drop of the surface
    exceeds half the drop of the ground.
  - $`w = \min(\max((\eta_d - z_u)/h_u,\ 0),\ 1)`$: how far the
    downstream surface is above the upstream bed. It is 0 at a free overfall
    and in thin flow on a steep slope.
  - $`\varphi = \max(1 - u_e^2/(g h_u),\ 0)`$: 0 in supercritical flow,
    because the depth downstream does not act on a supercritical flow upstream
    of it.

For water running down along a slope (the surface parallel to the ground), at
a free overfall and in supercritical flow, the margin is 0 and the value is
the same as the default. When the flow turns around at a level surface, the
edge depth does not jump (Figure 3(c)). The two formulas are ENCflow's own
(developer.md §221).

![The same edge depth in both directions on a submerged slope](../../figs/dry_head_cap_slope_en.svg)

**Figure 3:** Edge depth on a submerged slope. (a) Section of a river bank under a level surface. The thickness of the water flowing between the shallow side u (1.3 m) and the deep side d (2.3 m) is 1.30 m running down and 1.66 m climbing with the default. With 5 and `f_hcap_upwind = 3` both are the mean, 1.80 m. (b) Water running down along a slope (the surface parallel to the ground). The value is the upstream depth with the default and with the new setting. (c) Tilt of the water surface and the edge depth (shallow side 1.3 m deep, drop of the ground 1 m, velocity head not counted). The horizontal axis is the drop of the surface divided by the drop of the ground: 0 is level, 1 is parallel to the ground, and negative values are climbing flow. The default jumps where the surface is level; the new setting is continuous.

**How to use.** Use it when a river or canal with sloping banks is represented
by a few cells across.

```
&list_enc
  f_hcap_upwind = 3
  f_dry_head_cap = 5
/
```

- Set both. With only one of them, the difference between the two directions
  remains (the run says so at start-up). Keep the three values of the advection
  term at their defaults.
- Calibrate the roughness after choosing this setting. A roughness fitted to
  observed levels with the default setting is too small by the amount of the
  extra resistance, so using it unchanged gives water levels that are too low.
- `f_hcap_upwind = 3` cannot be used with the kinematic wave without a pressure
  term (`f_govequation = 2` or `3`); the run stops at start-up.
- Example of use: the example [spill_intake](../../../examples/spill_intake/en/README.md)
  (a river 64 m wide with bends and pools upstream of a weir, cells of 4 m).
  With the default setting, the velocity within 4 m of the banks was 9 % lower
  than with this one, and a substance carried along the bank took about 10 %
  longer to pass.
- Example with a tide: the example [delaware_tide](../../../examples/delaware_tide/en/README.md)
  (a tide travelling 150 km up a river that is only a few cells of 200 m wide
  upstream). Averaged over nine stations, the amplitude of the semidiurnal tide
  was 0.86 times the observed one with the default setting and 0.94 times with
  this one. The error of the parts with periods of 6 and 4 hours, which grow in
  shallow water, increased with this setting, however (amplitude and lag
  together, from 4.1 to 5.4 cm and from 2.1 to 3.7 cm).

**Limits.**

- **The shortfall that remains**: in a river oblique to the grid, 10 to 30 %
  of the discharge is still missing. In a river whose bank cells are much
  shallower than the middle (a trapezoid with shallow banks) and that runs
  along the grid, the setting has almost no effect.
- **Oscillations of the water surface take longer to settle.** The cap at the
  upstream depth also damps waves, and this setting removes it where the
  surface is nearly level. When you need a steady result, run longer and check
  that the values no longer change. Small oscillations may also never settle:
  in a trial with a right-angled confluence of channels one cell wide (the
  terrain and discharges of
  [test/tjunction](../../../test/tjunction/en/README.md)), a range of up to
  5 cm in a depth of 6 m was still there after 8 hours (the mean depth just
  upstream of the confluence was the same as with the defaults within 1 cm).
- **Over a submerged steep step, the drop in head departs from the theory in
  the direction opposite to the defaults.** In a trial with channels one cell
  wide and steps 3 to 6 m high (the submerged flow of
  [test/breachflow](../../../test/breachflow/en/README.md), with 1.5 and 3 m
  of water over the step), the difference in head across the step was up to
  15 % larger than the theoretical value where the flow climbs the step and up
  to 30 % smaller where it descends (by 5.1 cm at most). With the defaults it
  is up to 15 % smaller and up to 14 % larger (by 2.6 cm at most).
- **With the discharge that carries substances left as it is
  (`f_scalar_flux = 0`), a substance in a bank cell mixes faster into the next
  cell.** More water moves back and forth between the two. In a trial with a channel of constant
  cross-section (24 m wide, 1.7 m deep in the middle and 1.1 m in the bank
  cells; no mixing coefficient; a substance kept entering the bank cell, and
  the strength of the mixing was found from the amount that crossed into the
  next cell), the mixing by numerical diffusion of the grid rose from 0.63 to
  0.92 $`h\,u_*`$ on cells of 4 m × 2 m and from 1.0 to 1.6 $`h\,u_*`$ on
  square cells of 2 m ($`h\,u_*`$ is the depth times the friction velocity).
  With the default the water that moves back and forth mixes nothing
  ([Section 3.5 of the explanation of numerical diffusion through the diagonal
  edges](diagonal_diffusion.md#scalar-flux)), and in the same channel the bank
  cell and the next cell do not mix, with or without this setting.
- **Do not combine it with the values of the advection term of earlier
  versions.** In trials on a steep stepped channel (the terrain and discharge
  of [test/cascade](../../../test/cascade/en/README.md)), the largest excess of
  the head of the flow over the water level at the upstream end became 88 to
  112 m when the values of the advection term were set back to the earlier 3,
  1, 0 or 3, 1, 1. Even with `f_dry_head_cap` left at the default 4, setting
  back only the advection term gives an excess of 40 m or stops the run on the
  way. With the default values of the advection term (4, 2, 2) the excess is
  4.5 m, the same as without this setting.

## 5. 1 and 2 (the earlier defaults)

### 5.1 1: caps only while the receiver is dry

1 caps only while the receiving cell is dry. Once the cells of a bank or of
the land behind it are thinly wet (rain, the film left after the water has
receded), the cap is lifted, and channel water whose level is below the bank
can climb onto the wet bank (in a flowing incised channel, the bank row with a
2 cm film rises to 7–15 cm;
[test/bankcap](../../../test/bankcap/en/README.md)).

### 5.2 2: also applied to a wet receiver

2 applies the same cap also when the receiver is wet, as long as its bed is
above the water level of the sender, and stops this (it is not applied to a
submerged step, that is, where the bed of the receiver is below the water
level of the sender; in runs with the debris-flow model `f_debris`, the
surface of the flow = bed + water depth + solid thickness is used in place of
the water level of the sender).

**The transition at the threshold.** While the water level of the sender is
just below the bed of the receiver, the cap is joined to "no cap" by a
transition (with a slope such that the water level does not overshoot the
threshold in one step; without it, when the water level sits at the height of
the bed of the receiver, the cap flips on and off every few steps. The width
of the transition is proportional to the normal velocity and to the time step,
and within it a small amount flows while the water level is still below the
bed of the receiver. The formula is in
[test/bankcap](../../../test/bankcap/en/README.md)).

**The width of the transition and the step at the onset of spilling.** In a
deep, fast channel solved with a large time step the transition becomes wide
(on the 200 m grid of Chichibu with a time step of 6 s and a channel 7 m deep,
0.2 m per 1 m/s of normal velocity; with a 50 m wide sub-grid channel on the
same grid and a time step of 4 s, 0.7 m). Once the inflow onto a higher cell
starts, the normal velocity rises and the transition widens, so the water
levels at which the inflow starts and stops differ, and the discharge can
change like a step within one or two minutes when it starts or stops. Examples
(both computed on the 200 m grid of the catchment of the
[chichibu tutorial](../../../tutorials/chichibu/en/README.md), with the
depression-filled elevation (`Chichibu_200m_filled`) and a channel roughness
of 0.02, with the earlier defaults 2 and `f_advection_lateral = 0`):

1. The inflow onto the high cell on the outer side of a channel bend starts
   with the channel level 0.2 m below the bed of the receiver and continues
   for 18 minutes until it is 0.5 m below, and the discharge at a transect
   600 m upstream rises by 4 % in two minutes (time step 6 s; with a time step
   of 3 s it does not start, and the peak at that transect is 4 % lower).
2. With a 50 m wide sub-grid channel, water starts to enter a bank cell while
   the channel level is still 1.1 m below the bed of the bank, and the step in
   which the downstream discharge drops by a fifth in one minute comes
   17 minutes earlier than in a run with a time step of 1 s (time step 4 s;
   the peaks agree within 1 %).

These steps do not appear with 3 (for 4 as well,
[test/bankspill](../../../test/bankspill/en/README.md) checks that the onset
of spilling does not depend on the time step).

### 5.3 A limit of 2 (steep stepped channels)

Where a supercritical flow runs up onto a low bank directly ahead or on the
inside of a bend (a cell 10–15 m above the bed) and returns to the channel,
the head of the flow can exceed the water level upstream (the velocity becomes
too large). In a run on a reach cut out of the 50 m grid of Chichibu, where
the bed descends from 354 m to 268 m, with a discharge of up to 8,000 m³/s
given at the upstream end, with 2 and dry banks the bed elevation plus the
velocity head exceeds the water level at the upstream end by 45 m (maximum
velocity 49 m/s). When the banks are wet from rain, the brake of the water
film under `f_advection_lateral = 0` acts and there is no excess (24 m/s), but
`f_advection_lateral = 1` does not count the water film, so the head exceeds
it by 22 m even with rain (44 m/s; §4.4 of
[Advection schemes](advection.md)). With 3 the excess is within 5 m whether
the banks are dry or wet and whatever `f_advection_lateral` is, about the same
as on a terrain where the bank cells are turned into walls (6 m). With the
default four values the excess is also within 5 m (4.5 m; 8.8 m on the terrain
with walled banks; [test/cascade](../../../test/cascade/en/README.md)). It appears when the
run-up onto banks is counted by the edge's own velocity alone (a strong
restriction), but why it does so has not been identified
(developer.md §110.29).

2 cannot be used with `f_front_velocity = 1`, the switch for the velocity of
fronts advancing onto a dry bed ([ENC grid §5.3](encgrid.md#53-flux-and-wetdry-rules));
the run stops at start-up. In a run on the same reach combining 2 with the
earlier defaults of the advection term (configuration c2 of test/cascade),
while a constant discharge was given at the upstream end, the discharge
downstream pulsed between 0.4 and 2.2 times the given discharge with
`f_front_velocity = 1` (it does not pulse with `f_front_velocity = 0`; the
mechanism has not been investigated; developer.md §194.9).

## 6. Verification cases

- **[test/bankcap](../../../test/bankcap/en/README.md)** -- a flowing incised
  channel and a thinly wet bank. Channel water below the bank does not climb
  onto it (2, 3 and 4), and the discharge does not flip at the threshold of the
  cap. The formula of the transition of 2.
- **[test/bankspill](../../../test/bankspill/en/README.md)** -- what happens
  when the channel level rises slowly and water starts to spill into a bank
  pocket. The onset of spilling does not depend on the time step (3 and 4); the
  limit of 2 is recorded.
- **[test/chutepool](../../../test/chutepool/en/README.md)** -- a supercritical
  flow that has fallen over a drop turns and plunges into a deep pool. The
  discharge in the pool does not oscillate (the reason for counting the
  entering flow by the specific energy of the critical flow; §4).
- **[test/cascade](../../../test/cascade/en/README.md)** -- a steep channel
  where drops and flat reaches alternate. The head of the flow does not exceed
  the water level at the upstream end (3 and 4); the limit of 2 is recorded (§5.3).
- **[test/stairbank](../../../test/stairbank/en/README.md)** -- a
  one-cell-wide channel oblique to the grid and higher cells beside it. Water
  does not get onto a bank ahead of a diagonal link before the water level
  reaches it (4; §4.1).
- **[test/rivsect](../../../test/rivsect/en/README.md)** -- the discharge of
  uniform flow in a river with sloping banks represented by a few cells. The
  error of the default, and the effect of the setting that makes the edge depth
  the same in both directions (5; §4.2).
- **[test/sedfeed](../../../test/sedfeed/en/README.md)** -- a run where a
  movable bed reaches a free-outflow boundary (§4).
- **[test/chichibu](../../../test/chichibu/en/README.md)** -- the regression
  case on real terrain. The difference between 1 and the later options.

## 7. Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. As a guide when comparing with
results run earlier, the changes to the default and the rules of `f_dry_head_cap` are listed (newest first). "Settings that
reproduce earlier results" state the defaults before that date explicitly (an empty cell is a change that no setting
reverts). Also return the three switches of the advection term
(`f_advection_donor`, `f_advection_bend`, `f_advection_lateral`) to the defaults before that date (returning only one
gives a combination that is not meant to be used; §8.2 and §9 of [Advection schemes](advection.md)). The development
record (developer.md) is in Japanese.

| Date | What changed | Effect on the results | Settings that reproduce earlier results | Development record |
|---|---|---|---|---|
| 2026-12-25 | with 3 or more, the speed of the flow that enters the donor cell (§3) is taken from the edge upstream on the line also at the boundary faces of a lateral Neumann edge (type 3 of the edge boundaries), reading the mirror outside the grid | the flow near a type 3 edge that a shoreline or a step reaches. Before, this speed was taken as 0, so the cap was stronger only in the row at the edge, and on a beach uniform alongshore the rows differed by 1 mm in depth and 1 cm/s in velocity | | §240 |
| 2026-11-21 | the default 3 → 4 (together with the change of the three defaults of the advection term) | in a one-cell-wide channel oblique to the grid, water no longer gets too early onto a bank ahead of a diagonal link (§4.1; [test/stairbank](../../../test/stairbank/en/README.md)) | `f_dry_head_cap = 3` (together with `f_advection_donor = 3`, `f_advection_bend = 1` and `f_advection_lateral = 1`) | §112.11, §113, §114 |
| 2026-11-16 | the default 2 → 3 (together with `f_advection_lateral` 0 → 1) | the time and amount at which channel water starts to spill onto a bank no longer depend on the time step, and the downstream peak falls by the amount that the step at the onset of spilling had added (§5.2). In steep stepped channels, the head of the flow no longer far exceeds the upstream water level (§5.3) | `f_dry_head_cap = 2` (together with `f_advection_donor = 3`, `f_advection_bend = 1` and `f_advection_lateral = 0`) | §110.24, §110.30, §110.32 |
| 2026-11-13 | the default 1 → 2 | channel water below a thinly wet bank no longer climbs onto it (§5.1). In rain-wetted steep valleys (rainfall runoff on a real DEM) and at run-up fronts the results change (the differences in the Chichibu regression case are in [test/chichibu](../../../test/chichibu/en/README.md)) | `f_dry_head_cap = 1` (together with `f_advection_donor = 3`, `f_advection_bend = 0` and `f_advection_lateral = 0`) | §108 |
| 2026-10-03 | the default 0 → 1 (together with `f_advection_scheme` 1 → 3 and `f_opening_dynamic` 0 → 1) | the leaks and the blow-up at bore fronts and in incised channels disappear; ordinary wet/dry fronts do not change (§2) | `f_dry_head_cap = 0` (together with `f_advection_scheme = 1` and `f_opening_dynamic = 0`) | §68.16, §68.19 |

The § numbers of the development record are sections of docs/developer.md.

## Related pages

- [Advection schemes](advection.md) -- the neighbouring switches that interact
  with the advection term (§5), the treatment of side faces
  `f_advection_lateral` (§4.4)
- [ENC grid and time integration](encgrid.md) -- the edge depth and the
  continuity equation
- [Overflow and free overfall](overflow.md) -- `f_overfall`, which caps the
  discharge of climbing edges with critical flow. The rule of this page only
  limits the edge depth and cannot limit the discharge over a one-cell crest
- [Shallow water flow computation](swflow.md) -- the list of the parameters of
  `&list_enc` and their defaults
- docs/developer.md §68.16, §108, §110.24, §110.30, §110.32, §112.11, §113,
  §114 and §221 (records of the design, prototypes and verification; in
  Japanese)

## References

[^bates10]: Bates, P. D., Horritt, M. S. and Fewtrell, T. J. (2010): A simple inertial formulation of the shallow water equations for efficient two-dimensional flood inundation modelling. *J. Hydrol.*, 387, 33–45. (the flow depth between cells taken as the higher water level minus the higher bed level; the original has not been checked)
