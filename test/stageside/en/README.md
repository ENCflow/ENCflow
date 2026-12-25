# test/stageside — water crossing a column of cells given as a boundary, and lateral Neumann sides

> English mirror of test/stageside/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A test of a channel in which a column of stage-prescribed cells (cells forced to a prescribed water level;
`&list_bound_stage`), a column of cells where the discharge is given as a source (`&list_bound_source`), or a column of
sea cells (cells whose level is given by the tide; sea mask `fn_sw` and tide `fn_tide`) touches lateral Neumann sides. It
checks that the water flowing from the column into a channel of still water, and the water flowing from the channel into
the sea cells, is computed to the end and becomes steady, is uniform along the banks, and gives the same result with the
two combinations of the advection rules (the old values 3, 1, 1, 3 and the four values 4, 2, 2, 4). In addition, a mound of
water collapsing in a domain with lateral Neumann edges on all four sides is computed twice, with the rows and columns of
the grid exchanged, to check that the result does not depend on the direction of the side even where the flow is not
uniform along it ([Boundary conditions](../../../docs/en/users_guide/boundary.md),
[Tide](../../../docs/en/users_guide/tide.md), [Advection schemes](../../../docs/en/users_guide/advection.md) §4.4).

All eight configurations of the channel are computed to the end, the differences between rows are at most 2.4 × 10⁻⁷, and the
differences between the two combinations of the rules are also at most 2.4 × 10⁻⁷ (both at the digits of the
single-precision output). The six configurations that flow from east to west are steady (difference in velocity between
40 and 60 minutes at most 8.3 × 10⁻⁷ m/s). In the two configurations that flow into the sea in the east, an oscillation
of the channel of 1.8 × 10⁻⁴ m/s remains. The energy head of the water that has flowed out of the column of
stage-prescribed cells is 0.0207 m higher than the prescribed level (velocity head 0.0210 m). The same holds for water
flowing in from sea cells. For water flowing out of a still pond the difference would be almost 0; this is the limit of
using stage-prescribed cells or sea cells in place of a pond. The two configurations of the mound of water agree in every
digit of the output when the rows and columns are exchanged.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: two plans, longitudinal profile and close-up of the northeast corner](figs/setup.webp)

**Figure 1** Setup. (a) Plan of the configurations that flow from east to west (s, q, t). The single column at the east
end (yellow) is stage-prescribed cells (s), a source (q) or sea cells (t). The east side is a wall, the west side a
long-wave radiation boundary, and the north and south sides lateral Neumann: outside a side, the cells are treated as
having the same topography and the same flow as the cells moved into the frame along the normal of the side (mirror
cells). (b) Plan of the configurations that flow from west to the sea in the east (r). The single column at the west end
is a source, the single column at the east end (blue) sea cells, and the east and west sides are walls. (c) Longitudinal
profile. The bed rises uniformly from west to east, and the run starts from still water (level 0). (d) Close-up of the
northeast corner. The boundary faces of the lateral Neumann sides are computed with the same equations as the interior
faces, and positions outside the side read the mirror cells. The level of the east column and the mark that it consists
of "cells given as a boundary" are also read from the mirror. The dashed line is a diagonal boundary face, between the
cell itself and the mirror of its neighbour along the side.

| Item (channel) | Value |
|---|---|
| Domain | 600 m long, 40 m wide (120 × 8 cells, Δx = Δy = 5 m) |
| Bed | rises uniformly from −3 m at the west end to −1.5 m at the east end ($`z_b = -3 + 1.5\,x/600`$ at the cell centres; the same channel as [test/wfdoppler](../../wfdoppler/en/README.md)). Uniform from north to south |
| Roughness | n = 0.02 |
| East column (column 120) | s: stage-prescribed cells (prescribed level +0.2 m). q: a source of 48 m³/s (split equally among the 8 cells; 1.2 m²/s per unit width; raised from 0 over 10 minutes, then constant). t: sea cells (level raised from 0 to +0.2 m over 10 minutes, then constant). r: sea cells (level kept at 0 m). The apparent water column `hsea0` of the sea cells is 1.5 m |
| West column (column 1) | r only: a source of 48 m³/s (given in the same way as the east column of q) |
| Sides | east: wall. West: long-wave radiation (reference level 0); a wall in r only. North and south: lateral Neumann |
| Initial state | still water (level 0) |
| Time step, duration | Δt = 0.5 s, 60 minutes |
| Output | depth H and velocities u, v every 20 minutes (text and single-precision binary). The checks read the binary output at 60 minutes (9998) and 40 minutes (0002) |

There are eight configurations of the channel and two of the mound of water (`mx4`, `my4`). Each states the four switches
of `&list_enc` (none depends on the defaults).

| Configuration | East column and direction of flow | `f_advection_donor`, `f_advection_bend`, `f_advection_lateral`, `f_dry_head_cap` | Checks |
|---|---|---|---|
| `s3` | from stage-prescribed cells to the west | 3, 1, 1, 3 (combination of the old values) | 1, 2, 3, and 4 (with `s4`) |
| `s4` | from stage-prescribed cells to the west | 4, 2, 2, 4 (combination of the four values) | 1, 2, 3, and 4 (with `s3`) |
| `q3` | from a source to the west | 3, 1, 1, 3 | 1, 2, 3, and 4 (with `q4`) |
| `q4` | from a source to the west | 4, 2, 2, 4 | 1, 2, 3, and 4 (with `q3`) |
| `t3` | from sea cells to the west | 3, 1, 1, 3 | 1, 2, 3, and 4 (with `t4`) |
| `t4` | from sea cells to the west | 4, 2, 2, 4 | 1, 2, 3, and 4 (with `t3`) |
| `r3` | from a source at the west end to the sea cells in the east | 3, 1, 1, 3 | 1, 2, 3, and 4 (with `r4`) |
| `r4` | from a source at the west end to the sea cells in the east | 4, 2, 2, 4 | 1, 2, 3, and 4 (with `r3`) |
| `mx4` | mound of water (40 columns × 30 rows) | 4, 2, 2, 4 | 5 (with `my4`) |
| `my4` | mound of water (`mx4` with rows and columns exchanged: 30 columns × 40 rows) | 4, 2, 2, 4 | 5 (with `mx4`) |

![The two configurations of the mound of water: bed and initial level, and level and velocity at 60 s](figs/turn.webp)

**Figure 2** The two configurations of the mound of water. (a), (b) Bed elevation and initial water level (blue lines). (b) is (a) with
the rows and columns exchanged. (c), (d) Water level (colour) and velocity (arrows) at 60 s. All four sides, drawn dashed, are lateral
Neumann.

| Item (mound of water) | Value (`mx4`; x and y are measured in m to the east and south from the north-west corner) |
|---|---|
| Domain | 200 m × 150 m (40 × 30 cells, Δx = Δy = 5 m) |
| Bed | $`z_b = -1.5 + 0.4 \sin(2\pi x/110 + 0.7) \cos(2\pi y/85 + 0.3) + 0.002\,x - 0.001\,y`$ (m). n = 0.02 |
| Initial state | still water (level 0) with a mound 0.6 m high centred on (80, 82.5), $`0.6 \exp[-((x-80)/45)^2 - ((y-82.5)/35)^2]`$ (m). Velocity 0 |
| Sides | lateral Neumann on all four sides |
| Time step, duration, output | Δt = 0.25 s, 180 s. H, u and v every 30 s (the check reads the single-precision binary output at the six times) |

## Theory

**A solution uniform along the banks.** When the topography, the initial state and the boundary conditions are all
independent of the north–south direction and the north and south sides are lateral Neumann (mirror cells outside the
side), the exact solution is also independent of it ($`v = 0`$, $`\partial/\partial y = 0`$). The steady flow follows the
one-dimensional continuity equation and the energy-head equation (in the two-dimensional shallow water equations,
friction acts only at the bed[^chow59]).

```math
\frac{d}{dx}\left(h\,u\right) = 0,
\qquad
\frac{d}{dx}\left(z_b + h + \frac{u^2}{2g}\right) = -\,\frac{n^2\,u\,\lvert u\rvert}{h^{4/3}}
```

The flow of s, q and t is westward ($`u < 0`$), so the energy head is higher toward the east (r flows eastward, and its
head is higher toward the west). In the source configurations the magnitude of the unit-width discharge is fixed at
$`Q/B = 1.2`$ m²/s ($`h\,u = -1.2`$ for q and $`h\,u = +1.2`$ for r). Every row follows the same equations, so differences
between rows arise only from inconsistencies of the discretization. The boundary faces of the lateral Neumann sides are
solved with the same equations as the interior faces, with the positions outside the side taken as mirror cells
([Boundary conditions](../../../docs/en/users_guide/boundary.md); developer.md §90.19). If a rule were treated
differently at boundary faces and interior faces, an alongshore flow would form in the corner rows.

**A solution that does not depend on the direction.** The shallow water equations keep their form when x and y (and u
and v) are exchanged. If the bed, the initial level and the conditions at the sides are given with the rows and columns
of the grid exchanged, the exact solution is only exchanged as well. The scheme of ENCflow, too, returns the same values
down to the rounding if the treatment outside the sides does not depend on their direction.

```math
h^{\mathrm{my4}}(y, x) = h^{\mathrm{mx4}}(x, y),\qquad
u^{\mathrm{my4}}(y, x) = v^{\mathrm{mx4}}(x, y),\qquad
v^{\mathrm{my4}}(y, x) = u^{\mathrm{mx4}}(x, y)
```

Near a side, the advection term also reads diagonal faces whose two ends are both outside it. Outside a lateral Neumann
side the flow is taken not to vary along the normal of the side, so such a face has the value of the boundary face onto
which it is shifted along the normal. If the flow is uniform along the side, the face one cell further inside has the same
value, but otherwise it does not. If different faces were read at the east and west sides and at the north and south sides,
the two configurations would give different results (developer.md §232).

**Sea cells.** A sea cell has its level given by the tide, and the continuity equation is not solved there. The edges
between a sea cell and a land cell have no advection term, and use the apparent water column `hsea0` as the depth on the
side of the sea ([Tide](../../../docs/en/users_guide/tide.md)). At a lateral Neumann side, the diagonal boundary face of
the cell next to the sea column (the dashed line in Figure 1 (d)) faces the mirror of a sea cell. This face, too, is
computed with the same equations as an interior diagonal edge between land and sea, reading the level of the tide. If the
level of the cell itself were used in place of the tide (zero gradient), only the diagonal face of the side would lose the
slope of the water surface in the column next to the sea, and an alongshore flow would form. With that treatment, the
alongshore velocity reaches 0.16 m/s in `r3` and `r4`, `t3` does not become steady within 60 minutes, and `t4` diverges
before 20 minutes (developer.md §231).

**Oscillation between the wall in the west and the sea in the east (r).** The channel of r has a wall at its west end and
a fixed level at its east end, so the long wave caused by raising the source is reflected at both ends. The longest
oscillation is the one in which the length of the channel is a quarter of the wavelength; its period is four times the
time a long wave takes to pass the channel, about 9 minutes (from the speed of a long wave at depths of 3 to 1.5 m). Only
the friction of the bed damps this oscillation, so it still remains at 60 minutes. In s, q and t the west side lets the
long waves out, and the flow becomes steady soon.

**Water leaving cells given as a boundary.** `f_advection_bend = 2` of the combination of the four values charges water
leaving a cell without inflow with the acceleration from rest, in a form that conserves the energy head. It does not
charge water leaving stage-prescribed cells, source cells or sea cells, because the water entering from these cells is
treated as water that has flowed in from outside the domain (the same as the faces of an inflow section).
`f_advection_lateral = 2` likewise does not reduce the velocity of a parallel link by the similarity of discharge when
the inflow comes through a link from one of these cells. This mark of "cells given as a boundary" is also read at
positions outside a lateral Neumann side (from the mirror cells). If it were not, the faces inside the frame and the
boundary faces would be treated differently at the corner where the column of given cells touches the lateral Neumann
side, and `s4` would diverge at 13 minutes (developer.md §113.9 (7)). The other two values (`f_advection_donor = 4`,
`f_dry_head_cap = 4`) act only at faces whose donor on the upstream side of the line is thin or slow and at edges
climbing to higher ground, which this channel (no bend, no dry cells, gradually varied subcritical flow) does not have.
The configurations with the four values should therefore give the same values as those with the old values to within
rounding. These treatments are rules of ENCflow's own ([Advection schemes](../../../docs/en/users_guide/advection.md)
§4.4; developer.md §113.9).

**The difference from outflow from a still pond.** If the east column were a still pond (level $`\eta_s`$), the energy
head of the water flowing out of the pond would equal the pond level, and the level of the column just inside would
drop by the velocity head. ENCflow's stage-prescribed cells do not charge the outflowing water with the acceleration
from rest, so the level of the column just inside stays almost at the prescribed level and the energy head becomes
higher by the velocity head. This difference $`\Delta H`$ is recorded (not judged). For a still pond,
$`\Delta H \approx 0`$. Water flowing in from sea cells (t) is treated in the same way, so the same difference is recorded
with the level of the sea as $`\eta_s`$.

```math
\Delta H = z_{b,119} + h_{119} + \frac{u_{119}^2}{2g} - \eta_s
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$, $`u`$, $`v`$ | depth, and eastward and southward velocities | m, m/s |
| $`z_b`$ | bed elevation | m |
| $`n`$ | Manning roughness coefficient (0.02) | s/m^(1/3) |
| $`g`$ | gravitational acceleration (9.8) | m/s² |
| $`Q`$, $`B`$ | source discharge (48 m³/s) and channel width (40 m) | m³/s, m |
| $`\eta_s`$ | prescribed level, level of the sea (+0.2 m) | m |
| $`\Delta H`$ | energy head of the column just inside the east end (column 119) minus the prescribed level or the level of the sea | m |
| $`i`$, $`j`$ | column (1–120 from the west) and row (1–8 from the north) | — |

## Pass criteria

`Check_stageside.py` reads the single-precision binary output (60 minutes = 9998, 40 minutes = 0002) and judges each item
with the following inequalities. The thresholds are regression bounds set with a margin over the present values, not
values derived from theory. There is no comparison with a reference.

**1. Computed to the end** (the 8 configurations of the channel). The output of H, u and v at 60 minutes and of u at 40 minutes is written
with the full size (the run does not stop by diverging).

**2. Steady** (the 8 configurations of the channel). Difference in velocity between 40 and 60 minutes over all cells. For the six
configurations of s, q and t:

```math
\max_{i,j} \left|u_{i,j}^{(60)} - u_{i,j}^{(40)}\right| < 10^{-5}\ \mathrm{m/s}
```

For `r3` and `r4` the bound is 10⁻³ m/s, because the oscillation of the channel still remains at 60 minutes (at most 1/200
of the steady velocity of 0.2 to 0.8 m/s).

**3. Uniform along the banks** (the 8 configurations of the channel). Over columns 6–120, the differences between rows (maximum − minimum
in each column) and the magnitude of the north–south velocity. The columns just inside the west side (columns 1–5) are
excluded, because the corner between the long-wave radiation side and the lateral Neumann sides causes an alongshore
velocity of about 10⁻⁵ m/s there.

```math
\max_{6 \le i \le 120}\left(\max_j u_{i,j} - \min_j u_{i,j}\right),\quad
\max_{6 \le i \le 120}\left(\max_j h_{i,j} - \min_j h_{i,j}\right),\quad
\max_{6 \le i \le 120,\ j}\left|v_{i,j}\right|
\ < 10^{-6}
```

(The units are m/s, m and m/s in that order.)

**4. The configurations with the four values agree with those with the old values** (`s4` with `s3`, `q4` with `q3`,
`t4` with `t3`, `r4` with `r3`).

```math
\max_{i,j}\left|h_{i,j}^{\mathrm{s4}} - h_{i,j}^{\mathrm{s3}}\right| < 10^{-5}\ \mathrm{m},
\qquad
\max_{i,j}\left|u_{i,j}^{\mathrm{s4}} - u_{i,j}^{\mathrm{s3}}\right| < 10^{-5}\ \mathrm{m/s}
```

(The same for the other three pairs.)

**5. The two configurations with rows and columns exchanged agree** (`mx4` with `my4`). Differences over all cells at the
six times, every 30 s.

```math
\max_{i,j}\left|h_{i,j}^{\mathrm{mx4}} - h_{j,i}^{\mathrm{my4}}\right| < 10^{-6}\ \mathrm{m},
\qquad
\max_{i,j}\left|u_{i,j}^{\mathrm{mx4}} - v_{j,i}^{\mathrm{my4}}\right|,\
\max_{i,j}\left|v_{i,j}^{\mathrm{mx4}} - u_{j,i}^{\mathrm{my4}}\right| < 10^{-6}\ \mathrm{m/s}
```

(The subscripts are the column and the row of the respective grid.)

Recorded values (not judged): for `s3`, `s4`, `t3` and `t4`, $`\Delta H`$ of the theory (the values of row 4); for `q3`
and `q4`, the difference in level between the source column (column 120) and the neighbouring column (column 119); for
`r3` and `r4`, the level and the velocity head of column 119; for `mx4`, the variation along each side (maximum − minimum)
of the velocity across it in the cells touching the side (the smallest of the four sides).

## Results

![Results: profiles of the water level and energy head, and the judged values](figs/result.webp)

**Figure 3** Results of the channel at 60 minutes. (a)–(c) show row 4 of the configurations with the four values (those with the old values are not
drawn, because the lines coincide). (a) Profiles of the water level for `s`, `q` and `t`, where water flows in from the column at the
east end. (b) Profile of the water level for `r`, where water flows out into the sea. (c) Water level (solid) and energy head (dashed
with dots) near the east end. The energy head of column 119 of `s` and `t` is higher than the given level by $`\Delta H`$. (d)–(f) The
quantities of items 2–4 for each column (logarithmic; the grey band is the tolerance, and zeros are drawn at the bottom). (d) and (e)
show the larger of the two configurations with different rules, and the yellow columns 1–5 in (e) are outside the checks.

| Configuration | Item 2: largest velocity change 40 → 60 min (m/s) | Item 3: row spread u (m/s), h (m), largest v (m/s) | Item 4: difference from the old-value configuration h (m), u (m/s) | Velocity (m/s; columns 1, 60, 119, 120; up to column 119 for `t` and `r`) | Records |
|---|---|---|---|---|---|
| `s3` | 8.3 × 10⁻⁷ | 1.2 × 10⁻⁷, 0, 6.1 × 10⁻⁸ | — | −0.345, −0.449, −0.642, −0.322 | energy head of column 119 0.2207 m ($`\Delta H`$ = +0.0207 m) |
| `s4` | 8.3 × 10⁻⁷ | 1.2 × 10⁻⁷, 0, 6.1 × 10⁻⁸ | 0, 6.0 × 10⁻⁸ | −0.345, −0.449, −0.642, −0.322 | same |
| `q3` | 1.2 × 10⁻⁷ | 8.9 × 10⁻⁸, 0, 6.7 × 10⁻⁸ | — | −0.375, −0.487, −0.694, −0.348 | level of column 120 +0.2179 m, column 119 +0.2176 m |
| `q4` | 1.8 × 10⁻⁷ | 1.2 × 10⁻⁷, 0, 7.2 × 10⁻⁸ | 2.4 × 10⁻⁷, 6.0 × 10⁻⁸ | −0.375, −0.487, −0.694, −0.348 | same |
| `t3` | 1.2 × 10⁻⁷ | 8.9 × 10⁻⁸, 2.4 × 10⁻⁷, 6.2 × 10⁻⁸ | — | −0.345, −0.449, −0.685 | energy head of column 119 0.2237 m ($`\Delta H`$ = +0.0237 m) |
| `t4` | 4.2 × 10⁻⁷ | 8.9 × 10⁻⁸, 2.4 × 10⁻⁷, 6.0 × 10⁻⁸ | 2.4 × 10⁻⁷, 1.8 × 10⁻⁷ | −0.345, −0.449, −0.685 | same |
| `r3` | 1.8 × 10⁻⁴ | 0, 0, 0 | — | 0.197, 0.523, 0.791 | level of column 119 +0.0004 m |
| `r4` | 1.8 × 10⁻⁴ | 0, 0, 0 | 0, 0 | 0.197, 0.523, 0.791 | same |

The judged values are at least an order of magnitude below the tolerance for item 2 (except for `r`) and item 4 (10⁻⁵) and at most
a quarter of it for item 3 (10⁻⁶), and are at the digits of the single-precision output (about 10⁻⁷ m for a depth of 2–3 m).

- **All eight configurations of the channel are computed to the end, become steady and are uniform along the banks** (items 1–3).
  Columns 1–5 of `s`, `q` and `t` are outside the checks and have row spreads of about 10⁻⁵ (Figure 3 (e)).
- **The configurations with the four values agree with those with the old values to the digits of the single-precision output**
  (item 4). The differences are at most 2.4 × 10⁻⁷ m in depth and 1.8 × 10⁻⁷ m/s in velocity.
- **The two configurations of the mound of water agree with the rows and columns exchanged** (item 5). The differences in depth and
  velocity are 0 at all six times. Meanwhile the velocity across the sides is not uniform along them: its variation (maximum −
  minimum) is 0.01–0.06 m/s on the side where it is smallest. If the advection term read the diagonal faces outside the sides from
  the boundary face or from the face one cell further inside depending on the direction, the difference between the two
  configurations would reach 1.2 mm in depth and 1.6 mm/s in velocity within 180 s (developer.md §232).
- **A small oscillation remains in `r`, which flows out into sea cells**, because the oscillation between the wall in the west and
  the sea in the east (Theory) decays slowly by the friction of the bed. The velocities at 40 and 60 minutes differ by
  1.8 × 10⁻⁴ m/s. In a trial continued to 120 minutes, the change per 20 minutes fell to 1.4 × 10⁻⁵, 5.4 × 10⁻⁷ and
  6.0 × 10⁻⁸ m/s (60 → 80, 80 → 100 and 100 → 120 minutes).
- In the stage-prescribed configurations, the energy head of column 119 is 0.0207 m higher than the prescribed level
  (velocity head 0.0210 m). For water flowing out of a still pond, the level of the column just inside should drop by the
  velocity head, but in this computation the level of column 119 (+0.1997 m) stays within 0.0003 m of the prescribed
  level. The same holds for `t`, with inflow from sea cells: its energy head is 0.0237 m higher than the sea level (velocity
  head 0.0240 m).
- The velocity of column 119, next to the sea cells, is 0.685 m/s in `t`, 7 % larger than the 0.642 m/s of `s`. The depth at the
  faces next to the sea cells is set by the apparent water column `hsea0` (1.5 m), which is smaller than the depth there (1.72 m).
  West of column 60 the velocity and the level are the same as in `s` to within 0.001 m/s and 0.0004 m.
- In the source configurations, the level of the source column (column 120) is +0.2179 m, only 0.0004 m higher than the
  neighbouring column (the velocity head of column 119 is 0.025 m). If the source cells were charged with the
  acceleration from rest, this column would be deeper by the velocity head of the outflow (0.015 m; developer.md §113.9
  (9)).
- In `s` and `q`, the velocity of column 120 is about half that of column 119 (table). Its east face is a wall (velocity 0), so the
  mean velocity of the cell is about half the velocity of its west face.

## Limitations

- The depth at the faces next to a sea cell is set by the apparent water column `hsea0` and does not depend on the bed
  elevation of the sea column. In `t3` and `t4`, `hsea0` (1.5 m) is smaller than the depth there (1.7 m), so the velocity of
  column 119 comes out 7 % larger ([Tide](../../../docs/en/users_guide/tide.md)).
- At the boundary faces of lateral Neumann sides, `f_advection_donor = 4` and `f_advection_lateral = 2` do not act (both
  are treated as 0). In this channel they do not act at the interior faces either, so no difference appears, but
  where the flow changes abruptly (a shoreline and the like) next to a lateral Neumann side, a very small alongshore
  difference spreads from the side ([Advection schemes](../../../docs/en/users_guide/advection.md) §4.4;
  [test/wfswash](../../wfswash/en/README.md)).
- When stage-prescribed cells, a source or sea cells are used in place of a still pond (a spring, an outlet, a lake), the acceleration from
  rest of the outflowing water is not counted (the same with the combination of the old values). To count the
  acceleration of water leaving a pond, include the pond in the domain as computed water.
- The check with the mound of water examines only that the result does not depend on the direction of the grid. It does not
  confirm that the flow and waves passing the sides are right (that nothing is reflected, for example). All four sides are lateral
  Neumann for the purpose of the check; in an actual computation, use this condition on sides along which the topography and the
  flow do not change alongshore ([Boundary conditions](../../../docs/en/users_guide/boundary.md)).
- The channel of the checks has only gradually varied subcritical flow (Froude number at most 0.21). The rules for bends,
  wetting and drying, supercritical flow and edges climbing to higher ground are not exercised by this test.
- The flow while the level of the sea is rising or falling is not judged (in both t and r, only the time after the level
  has become constant is examined).
- The effect of the corner between the long-wave radiation side and the lateral Neumann sides just inside the west side
  (columns 1–5) is outside the checks.
- The thresholds (10⁻⁵, 10⁻⁶) are regression bounds; the output is single precision, so smaller differences cannot be
  read.

## How to run

```
make
./Run.sh            # serial (about 2 minutes for the 10 configurations)
./Run_MPI.sh 2      # MPI (with np = 2, the north side (row 1) and the south side (row 8) belong to different ranks)
python3 Fig.py      # draws Figures 1 to 3 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

There is no comparison with a reference. `Check_stageside.py` judges pass or fail (the exit code of `Run.sh`). Even if a
run stops (diverges), `Run.sh` goes on to the checks and shows which item failed.

| File | Contents |
|---|---|
| `make_stageside.py` | writes the topography of the channel `ss_z.txt`, the sea mask `ss_sw.txt` (argument `sw`), and the bed and initial depth of the mound of water `ss_mx_*.txt` and `ss_my_*.txt` (argument `mound`) |
| `param_<configuration>.txt` | parameters of each configuration (10 files) |
| `Run.sh`, `Run_MPI.sh` | generation of the input, runs of the 10 configurations, checks |
| `Check_stageside.py` | judged items (1–5) and records |
| `Fig.py` | Figures 1 to 3 |
| `result_<configuration>/` | results. The checks read H, u and v of the binary output (`.bil`) |

## Related documents

- [Boundary conditions](../../../docs/en/users_guide/boundary.md) — lateral Neumann sides (mirror), stage-prescribed cells, sources
- [Tide](../../../docs/en/users_guide/tide.md) — sea cells and the apparent water column
- [Advection schemes](../../../docs/en/users_guide/advection.md) §4.4 — the rules of the four values, and the treatment and limits of cells given as a boundary
- developer.md §113.9 (the treatment of cells given as a boundary, and reading the mark of boundary faces from the mirror cells), §90.19 (the advection term of the boundary faces of lateral Neumann sides from a mirrored control volume), §231 (sea cells touching a lateral Neumann side) and §232 (the advection term reads the faces outside a lateral Neumann side from the boundary face, whatever the direction)
- [test/wfdoppler](../../wfdoppler/en/README.md) (waves on an opposing current in the same channel), [test/nhcurrent](../../nhcurrent/en/README.md) (waves on a uniform current held by stage-prescribed cells at both ends), [test/inflowadv](../../inflowadv/en/README.md) (the rule for edges touching the outer cells of an inflow section)

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (the energy equation of gradually varied flow and the Manning formula)
