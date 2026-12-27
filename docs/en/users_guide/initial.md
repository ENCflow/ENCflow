# Initial conditions (&list_initial)

> English mirror of docs/users_guide/initial.md. The Japanese file is the master copy.

[Back to the user's guide index](../users_guide.md)

Gives the water depth, water level, and velocity at the start of the
computation (t = t0). Enabled via `fn_initial`. If not specified, the
whole domain starts dry (h = 0) -- for computations where water enters
through rainfall runoff or river inflow, that is often sufficient.

**Contents**

- [How depth / water level is given (f_htype)](#how-depth--water-level-is-given-f_htype)
- [Depression filling and initial channel depth](#depression-filling-and-initial-channel-depth)
- [How to give it by pattern](#how-to-give-it-by-pattern)
- [Using a warmed-up field as the initial condition](#using-a-warmed-up-field-as-the-initial-condition)
- [Output and monitoring](#output-and-monitoring)
- [Tests and examples](#tests-and-examples)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)
- [Changes that altered results (for comparing with earlier versions)](#changes-that-altered-results-for-comparing-with-earlier-versions)

```
&list_initial
  h0 = 1.0                       ! uniform initial depth of 1 m
/
```

## How depth / water level is given (f_htype)

| f_htype | How it is given | Parameters used |
|---|---|---|
| 0 (default) | fixed water depth | h0 |
| 1 | water depth distribution file | fn_hinit |
| 2 | fixed water level (h = max(e0 - z, 0)) | e0 |
| 3 | water level distribution file | fn_hinit |

| Parameter | Default | Meaning |
|---|---|---|
| h0 | 0 | initial water depth (m) |
| e0 | 0 | initial water level (m; same elevation datum as z) |
| fn_hinit | "" | distribution file of the initial depth/water level (f_htype=1, 3) |
| h0_rw | 0 | additional initial depth on channel mask cells (m); positive values are added after depth initialization and depression filling |
| u0 / v0 | 0 | initial velocity (m/s) (f_uvtype=0: uniform value only) |
| f_fill_depres | 0 | depression filling. 0: none, 1: water filling on land excluding sea, 2: water filling on channel cells only, 3: convert the fill water of 2 into bed elevation |
| f_user_routine | "" | user routine that modifies the initial field (for idealized experiments; see [Writing user routines](user_routines.md)) |

`f_htype=0` assigns the uniform depth `h0` to valid cells. On uneven
terrain the surface follows the ground, so this does not define a
horizontal still-water surface. `f_htype=1` reads each cell's value H
from `fn_hinit` as a depth and sets `h = max(H, 0)`. The distribution
need not be uniform.

The water-level options use the same elevation datum as ground z.
`f_htype=2` computes `h = max(e0 − z, 0)` from the constant level `e0`,
which can define a horizontal surface in a lake or reservoir.
`f_htype=3` reads each cell's level E from `fn_hinit` and computes
`h = max(E − z, 0)`. E may vary spatially and need not describe a
horizontal surface. Both options give zero depth where ground is at
or above the specified level. Types 1 and 3 require `fn_hinit`.
For a long-wave radiation edge boundary (type 2), if the reference level
is not explicitly set, `f_htype=2` uses `e0` as that reference
([boundary conditions](boundary.md)).

The initial depth or level is also assigned to sea-mask (fn_sw) cells.
When the tide (fn_tide) is active, its initial application overwrites
that value; without fn_tide the sea cells stay fixed at the initial
condition (they are never updated afterwards, and since their elevation
is forced to 0, the sea surface is h0 for `f_htype=0` and e0 for
`f_htype=2`; [tide chapter](tide.md)).

## Depression filling and initial channel depth

`f_fill_depres` fills hollows that retain water below the surrounding
terrain before the run. Type 1 computes fill depths on valid land cells,
excluding sea; type 2 restricts this to channel cells (`fn_rw`). Type 2
can fill spurious pits in a channel long-profile derived from coarse
terrain data. Type 3 performs the same filling as type 2, then converts
the retained depth h to bed elevation: `z ← z + h`, `h ← 0`. This raises
the channel bed without retaining the fill water as initial water volume.
Types 2 and 3 require the channel mask `fn_rw`.

Filling sets the water level of each target cell to its spill height. Among the paths from the cell to an outlet
that follow the eight neighbours, the one whose highest ground is lowest is taken, and that height is the water
level. The depth is the water level minus the ground elevation, and cells whose ground is above the spill height
stay dry. An outlet is a target cell that has, among its eight neighbours, a cell outside the grid, a cell outside
the computational area (0 in the domain mask) or a sea cell; its depth is 0. Water of an inland river without a sea
also drains from the cells that touch the grid edge or the outside of the computational area. A hollow that touches
the grid edge or the outside of the computational area is filled only up to the ground of the cell that touches
it ([What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)). For types 2
and 3 the paths follow channel cells only, so the connected channel must touch an outlet. If some channel cells
cannot reach an outlet, the run stops at start-up and reports their number and the first such cell. Panel (c) is a
schematic cross-section of a hollow with a spill point.

The water levels are found by priority-flood depression filling ([References](#references)), which fixes the
level of each cell once, in order from the lowest water level, starting from the outlets. There is no limit on the
number of iterations, and the result does not depend on the scan direction or on the number of parallel ranks. At
start-up the screen shows the number of filled cells and the largest depth.

The order is **depth initialization by `f_htype` → filling by
`f_fill_depres` → addition of `h0_rw` on channel cells**. When filling
is enabled, it replaces the existing initial depths on target cells.
A positive `h0_rw` is added for every `f_htype`, including after
`f_fill_depres=3` has raised the bed. Thus channel cells can be wetted with `h0_rw` even
after bed filling. The addition is intended to pre-wet incised channels
whose bed is already lower in the input terrain; `h0_rw` itself does not
excavate the bed. This order describes normal parameter initialization;
a subsequent saved-state restore or user routine can supersede the field.

![Cross-sections of f_htype and f_fill_depres](../../figs/initial_htype_en.svg)

(a) Example of uniform depth with `f_htype=0` and `h0_rw` added in an
incised channel. The bed is low enough that the final channel water level
remains slightly below the adjacent non-channel water levels. The dashed
line marks the surface before addition; darker blue marks the added depth.
The bed steps represent the incision in the input terrain.
(b) Example of constant level with `f_htype=2`. The surface is drawn only
over wet ground, with zero depth at the shoreline contacts. The formulas
below cover the distributed inputs of types 1 and 3, which are not limited
to uniform depth or a horizontal surface. (c) The same channel hollow
filled with water (1 or 2) or with bed material (3). Hatching marks the
converted fill and the dashed curve the original bed. Type 1 applies
throughout land; types 2 and 3 apply only to channel cells. Panels (a) and
(b) omit depression filling, while (c) shows the state before adding
`h0_rw`. These are schematics, not simulation results.

## How to give it by pattern

| Type | Setting | Notes |
|---|---|---|
| Catchment rainfall runoff | nothing (dry); with coarse terrain, f_fill_depres=2-3 to fill channel pits | h0_rw 0.1-0.5 wets the channel at base flow for a natural rise |
| River flood inundation | h0_rw 0.3-1 m, or a warmed-up field run at base flow (below) | Inflow via segment inflow of [boundary conditions](boundary.md) |
| Lake, reservoir, tidal reach | f_htype=2, e0 = water level | Ground above the water surface stays dry |
| Tsunami (sea solved as ordinary cells) | f_htype=2, e0 = mean sea level | Incidence via prescribed levels on the seaward edge or an initial waveform in fn_hinit |
| Dam break, bore | fn_hinit (f_htype=1) or f_user_routine | The wave tutorial's user routine is the model for idealized experiments |

## Using a warmed-up field as the initial condition

When you want to start from a realistic "flowing field" beyond what the
parameters can express, a saved state from a warm-up run can be read as
the initial condition (`f_state_restore = 2`). A typical use is to run
normal flow through the channel first and then start the flood
scenario. See the [suspending and restarting chapter](restart.md).

**Length of the warm-up**: continue it until the effect of the discharge given upstream has reached the downstream end of the domain and the flow has
settled. The effect travels down a river at about 5/3 of the flow velocity
([kinematic wave](shallow_water.md#61-kinematic-wave----gravity-balances-friction)), which is about 115 km per day for a velocity of 0.8 m/s. It takes
longer where the water has to fill a dry valley floor or depressions on its way. Two things show that the flow has settled: the discharge at every
section equals the sum of the discharges given upstream of it, and the levels at the points no longer change. If the flood starts before that, results
such as arrival times judged by the rise of the level are shifted. The example
[teton_dam](../../../examples/teton_dam/en/README.md#stages-of-a-computation) uses a warm-up of 72 hours for rivers whose longest path is about 145 km.
With 24 hours, the water of a tributary that carries about 30 % of the flow at a gauging station has only just arrived there, and the level at
the station rises by 0.26 m before the flood comes.

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section.

**Fields** (rasters in `result/`)

| File | How | Contents |
|---|---|---|
| H0000 / E0000 | f_out_h (default on) / f_out_e | depth and level of the starting state; the given initial condition and the depression filling as applied |
| Z0000 | always | ground elevation of the starting state; the filling water converted to ground by `f_fill_depres = 3` appears here |
| X0000 | always | domain mask (0: outside, 1: land, 2: sea) |

**Ledgers and log**

- The S of the first line (time 0) of Log.txt is the initial water
  (domain-mean storage depth in m, excluding sea cells); with an initial
  level e0, S × number of valid cells × cell area is the stored volume on
  the land side.

**Measurements** (probe and transect columns)

- The first row of a probe is the initial state (time 0).

**Restart**

- Using a warmed-up field as the initial condition is f_state_restore = 2
  of [Suspend and restart](restart.md) (then `0000` is the restored state).

**How to read and check**

- Check the depression filling (f_fill_depres) in H0000. The initial
  channel depth h0_rw is added on channel-mask cells only, so overlay
  H0000 with fn_rw.

## Tests and examples

- Annotated list of all parameters: [examples/List_samples/list_initial.txt](../../../examples/List_samples/en/list_initial.txt)
- Still water + a water-level mound from a user routine: [tutorials/wave](../../../tutorials/wave/en/README.md)
- Regression case with an initial water hump over still water: [test/wave](../../../test/wave/en/README.md)
- Real-terrain case starting from dry ground with rainfall: [test/chichibu](../../../test/chichibu/en/README.md)
- Example treating the sea as normal cells with an initial water level specified by `f_htype=2`: [examples/tsunami_fault](../../../examples/tsunami_fault/en/README.md)
- Example giving a map of the initial water level with `f_htype=3` and `fn_hinit` (initial level of a tsunami): [examples/okushiri_tsunami](../../../examples/okushiri_tsunami/en/README.md)
- Example that starts a flood from the state after a warm-up with the rivers only: [examples/teton_dam](../../../examples/teton_dam/en/README.md#stages-of-a-computation)
- The spill levels and the outlet rule of depression filling (a pond with a notch, hollows touching the outside of
  the computational area and the grid edge, a long channel to the outlet, a river without a sea, filling of channel
  cells only with 2 and 3, and the stop for a channel that reaches no outlet): [test/filldep](../../../test/filldep/en/README.md)

## What it cannot do, and the limits of accuracy

- **The initial conditions are used as given.** Whether the distributions of depth, level and velocity are in
  balance is not checked. A uniform depth `h0` on uneven terrain gives a sloping water surface, which starts to flow
  right after the start. The initial velocity can only be uniform over the domain. At a lateral Neumann (type 3) edge the run
  starts as if the same flow continued outside; at a wall (type 0) the initial flow stops at the wall and moves the water level.
- **Depression filling is decided by eight-neighbour paths on the grid.** It does not look at the terrain inside a
  cell or the cross-section of a channel, and decides the spill points from the cell ground elevations only. A
  ridge whose cells are offset diagonally by one cell lets water pass diagonally.
- **The grid edge and the outside of the computational area are taken as low outlets.** This is a rule separate
  from the edge boundary condition (wall by default): a hollow that touches a wall edge or the outside of the
  computational area is filled only up to the ground of the cell that touches it. To fill a hollow that touches the
  edge, enlarge the domain or give the water level directly (`f_htype = 2, 3`).
- **Types 2 and 3 follow only the connections of the channel mask.** If the channel mask is broken even by one cell,
  the channel upstream of the gap cannot reach the outlet downstream. If it reaches no outlet at all, the run stops,
  but if it touches the grid edge (for example, where a river enters at the upstream edge), it is filled up to the
  ground of that edge cell. Check the number of filled cells and the largest depth on the screen at start-up, and
  fix gaps in the channel mask in the preprocessing that makes the mask
  ([Channel mask](geoinfo.md#sea-mask-and-channel-mask)).
- **The filling is done once, at the start.** Hollows formed by terrain change during the run are not filled.
- **Range checked.** The spill levels and the outlet rule are checked on idealized terrain (a pond with a notch,
  hollows touching the edges, a long channel, a river without a sea) in [test/filldep](../../../test/filldep/en/README.md).
  The results on real terrain have not been compared with the filling of other tools.

## Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. As a guide when comparing with
results run earlier, the main changes to the initial conditions are listed (newest first). The development record
(developer.md) is in Japanese.

| Date | What changed | Effect on the results | Development record |
|---|---|---|---|
| 2026-12-27 | At the start of a parallel (MPI) run, the values on both sides of the borders between the bands (depth, bed, velocity) are exchanged before the initial discharges are computed | Parallel runs with an initial velocity (`u0`, `v0` and so on) in which a river with a width (`fn_width`) leaves through a western or eastern free-outflow edge, or sea cells (`fn_sw`) lie across a border between bands. Before, the results changed slightly with the number of ranks (by up to 0.2 mm in depth in small runs; checked with `outlet` of [test/scalarflux](../../../test/scalarflux/en/README.md) and `sea` of [test/openside](../../../test/openside/en/README.md)). Results of serial runs do not change | §257 |
| 2026-12-21 | The water levels of depression filling (`f_fill_depres`) are found by priority-flood filling, and cells that touch the grid edge or the outside of the computational area are also outlets. With 2 and 3, the run stops if some channel cells cannot reach an outlet ([Depression filling and initial channel depth](#depression-filling-and-initial-channel-depth)) | The initial depths (for 3, the ground elevations) of runs that use `f_fill_depres`. Before, the iteration that lowers the water levels stopped silently at its limit of 3000 sweeps, and water remained in hollows with a long path to the outlet (about 6000 cells or more against the sweep direction). Hollows touching the outside of the computational area were filled, and the grid edge was handled by reading outside the arrays, with no defined result (water remained at the east edge and drained at the south edge). Filling a channel without a sea with 2 or 3 put water up to the lowest channel ground + 1000 m | §199 |

The § numbers of the development record are sections of docs/developer.md.

## References

The water levels of depression filling (`f_fill_depres`) are found by the priority-flood filling of Barnes et al.
(2014)[^blm14]. The outlet cells are put in a priority queue, the cell with the lowest water level is taken out
first, and each neighbour whose level is not yet fixed gets the larger of its own ground elevation and the water
level of the cell taken out. The depression filling of Planchon and Darboux (2001)[^pd01], which first fills with
water and then removes the excess, belongs to the same family of ideas. The outlet rule (cells touching the outside
of the grid, the outside of the computational area or the sea), the filling of channel cells only with 2 and 3, the
initial depth increment of the channel `h0_rw` and `f_fill_depres = 3`, which turns the filling water into raising
the bed, are ENCflow's own settings.

[^blm14]: Barnes, R., Lehman, C. and Mulla, D. (2014): Priority-flood: An optimal depression-filling and watershed-labeling algorithm for digital elevation models. *Computers & Geosciences*, 62, 117–127. https://doi.org/10.1016/j.cageo.2013.04.024 (checked against the abstract)
[^pd01]: Planchon, O. and Darboux, F. (2001): A fast, simple and versatile algorithm to fill the depressions of digital elevation models. *Catena*, 46(2–3), 159–176. (checked against the abstract)
