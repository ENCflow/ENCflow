# test/wallflow — Discharge and velocity over virtual walls and the length of the wall

> English mirror of test/wallflow/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This verification checks that the discharge over the walls that ENCflow places on cell boundaries (levees `bank0`, `fn_bank`;
seawalls `seawall0`, `fn_seawall`; paddy ridges `fn_pd_plot`) equals the weir formula per unit length of the wall. The direction of
the wall, the width of the river, the width of breaches and the way a wall ends at the edge of the domain are varied. The results with
`f_wall_length = 1` of `&list_enc` (the default) are judged, and the same quantities with `= 0` (every edge uses its full passage width)
are listed beside them. The leak across a one-cell-wide oblique river, the oscillation of the water-level difference across a deeply
submerged seawall, and whether the velocity in the cells beside a wall agrees with the discharge are also checked. Where a wall crosses a
lateral Neumann edge (type 3 of `&list_bound_edge`) and continues outside the domain, the check looks for leaks and for an overflow that
differs from that further inside. A further check is that runs in which the ground of a river with a breach or with a section shape moves
can be saved and restarted, with the same result as an uninterrupted run.

With `f_wall_length = 1` the discharge over straight walls agrees within 0.5 % with the theoretical value cosθ + 0.414 sinθ (1 at 0° and
45°, 1.08 at most), which depends only on the angle θ between the wall and the grid axis, and not on the kind of wall, the width of the
river or the direction in which the wall runs. With `= 0` it is 0.88 to 1.31 times the formula for levees, 1.79 to 2.14 times for seawalls
and 1.76 to 2.22 times for one-site breaches, and water leaks across the levees of a river whose cells join at corners. The factor of 1.08
is an error that remains: over oblique walls the discharge is up to 8 % too large. The velocity in the land cells beside a wall agrees
within 0.6 % with the discharge divided by the head over the crest, also at the ends of walls and at rivers joined at corners. A wall
that crosses a type 3 edge passes no water as long as the water level is below its crest, and when it overflows, the depth, velocity and
discharge in the row at the edge are those of the rows further inside.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Criteria](#criteria)
- [Results](#results)
- [Limitations](#limitations)
- [Running](#running)
- [Related documents](#related-documents)

## Setup

![Setup: plans of the levee of an oblique river, a river joined at corners and a breach, and sections of the overflow, the leak and the submerged seawall](figs/setup.svg)

**Figure 1** Setup. (a) The levee of a wide river and the edges that cross it. (b) A one-cell-wide river whose cells join at corners. The
crosses mark the edges that are closed because they would connect land cells across the river. (c) A breach of two sites. (d) Section of
the over cases (levee and seawall). (e) Section of the river of the leak case. (f) Section of the deeply submerged seawall.

The grid spacing is Δx = 10 m. One grid holds a row of panels separated by columns outside the domain. The wall of a panel runs at an angle
θ from the grid columns. Because tanθ = 0, 1/3, 1/2 and 1 (θ = 0°, 18.4°, 26.6° and 45°), the staircase pattern repeats every one to
three rows. The discharge is counted over 18 rows, leaving out 6 rows at each end, so that no fraction of the pattern remains.

| Geometry | Panels | Grid | Run |
|---|---|---|---|
| over | Levee of a wide river, levees on both banks of a one-cell-wide river (joined at corners or at sides), seawall, paddy ridge, breaches (1, 2 and 4 sites), levees of only 1 to 3 rows | 649 × 30 | 10 steps (0.02 s) |
| hold | Water 1 m deep ponded on one side of a river whose crest is 9 m above the water (leak); a seawall under water 4 m deeper than its crest | 134 × 41 | 400 steps (100 s) |
| drain | The water level on land is 0.5 m above the river or sea and below the crest: levee, seawall and the same terrain without a wall | 263 × 30 | 2 s for the one-way wall, 0.02 s for the forced drainage |
| edge | Levee of a wide river, levees on both banks of a one-cell-wide river, and seawall, all of which cross two opposite type 3 edges. Panels with the water level 0.5 m above the crest (θ = 0°) and 0.5 m below it (four angles) | 196 × 12, and the same with rows and columns exchanged | 10 steps (0.02 s) |
| flow | Canals with walls on both sides (1 and 3 cells wide with levees, 3 cells wide with seawalls) and open water without walls. Both ends of the canals are type 3 edges, and the flow starts at 1 m/s along the canal | 49 × 12, and the same with rows and columns exchanged | 20 steps (2 s) |
| restart | One river of one cell in width (θ = 26.6°, joined at corners) with levees on both banks | 23 × 30 | 240 steps (60 s) |

In the over cases the level of the river or sea is 0.5 m above the crest (0.05 m above the paddy ridge), and the other side is dry. Only
in the breach panels is the level below the crest, so that water leaves only through the openings, which reach down to the ground level of
the land. Some panels have rows and columns exchanged, so that the wall runs along the rows.

There are 17 configurations.

| Configuration | What changes |
|---|---|
| over_wl1, over_wl0 | `f_wall_length` = 1, 0 |
| over_r0 | 1, with `p_diagratio = 0` (4-neighbour: the diagonal edges have no width) |
| over_rect | 1, with cells 15 m long in the row direction |
| over_flap | 1, with one-way levees and seawalls (`f_bank_mode = 1`, `f_seawall_mode = 1`). The level of the river or sea is the higher one, so the walls are closed and only overflow occurs |
| hold_wl1, hold_wl0 | `f_wall_length` = 1, 0 |
| drain_flap_wl1, drain_flap_wl0 | One-way walls (`f_bank_mode = 1`, `f_seawall_mode = 1`) with `f_wall_length` = 1, 0 |
| drain_pump_wl1 | Forced drainage (`f_bank_mode = 2`, `f_seawall_mode = 2`) with 1 |
| edge_ns, edge_we | 1, with walls that cross the north and south edges, or the west and east edges |
| edge_wl0 | 0 on the grid of edge_ns |
| flow_ns, flow_we | 1, with canals that pass through the north and south edges, or the west and east edges |
| restart_breach | The levee collapses to the ground at three places within 36 s. Both ends of the river are cells of prescribed water level (1.6 m, 1.0 m). Bed load moves the ground, and water infiltrates |
| restart_sect | A river with a section shape (`p_sect_m = 0.5`). Prescribed bed motion raises the bed by 3 m within 20 s, to 0.5 m above the crest of the levee, and returns it by 55 s |

`make_wallflow.py` writes the input (`data_<geometry>/`). All other settings are the defaults.

## Theory

**Weir formula.** Free overflow of a virtual wall uses the formula of Honma[^honma40]. h₁ is the water level measured from the crest, and
μ = 0.35.

```math
q = \mu\,h_1\sqrt{2 g h_1}
```

If the volume V crosses a wall of length L in the time T, the discharge ratio R is as follows. A value of 1 is the discharge of the
formula.

```math
R = \frac{V}{T\,L\,q}
```

During the 10 steps the level of the river or sea falls by less than 1 % of the head over the crest (which lowers R by up to 0.4 %).

**Length of the wall that an edge carries.** On the eight-direction grid, a wall is crossed by edges along the grid axes and by diagonal
edges. One row (Δ) of a straight wall along a grid axis is crossed by one axis edge and two diagonal edges. The passage width of the axis
edge is (1 − r)Δ, and the part of the wall that the end of a diagonal edge covers is rΔ/2 (r is `p_diagratio`; the default is
2 − √2 = 0.586). Their sum is exactly Δ.

```math
(1 - r)\,\Delta + 2 \cdot \tfrac{r}{2}\,\Delta = \Delta
```

`f_wall_length = 1` distributes the discharge by these lengths. `= 0` uses the full passage width of 0.414Δ for the diagonal edges as
well, so that the sum becomes 3 × 0.414Δ = 1.243Δ.

**Oblique walls.** A staircase wall inclined by θ is crossed, per unit length of the wall, by (cosθ + sinθ)/Δ axis edges and 2cosθ/Δ
diagonal edges (0° ≤ θ ≤ 45°). Multiplying by the lengths and adding gives the theoretical value of the discharge ratio.

```math
R_0 = (1 - r)(\cos\theta + \sin\theta) + r\cos\theta = \cos\theta + (1 - r)\sin\theta
```

With the default r it is 1 at 0° and 45° and at most 1.082, at θ = 22.5°. With r = 0 (4-neighbour) it is the length of the staircase
itself, cosθ + sinθ, or 1.414 at 45°.

**Rivers joined at corners.** Where channel cells join only at a corner, the land cells of the two banks also face each other at that
corner, and the diagonal edge between them crosses the river (the crosses in Figure 1(b)). No wall stands on this edge, so with
`f_wall_length = 0` water passes whatever the height of the levees. `= 1` takes the river as connected and therefore the land as
separated, closes the edge, and gives the length of the wall that belongs to the corner (rΔ/2 on each bank) in equal parts to the four axis
edges that touch it. The theoretical value of R is then the same as for a wide river.

**Breaches.** One axis edge of the staircase wall (one breach site) carries Δ/(cosθ + sinθ) of the wall on average. The length of an
opening of n sites is taken as n times this value. Only the half of a diagonal edge on the side of the site that it touches opens
(Figure 1(c)).
What is checked here is how the discharge of a formula is distributed over the length, so the breaches are computed with the weir formula
whose floor is the ground of the land (`f_br_flow = 0`). The default `f_br_flow = 1` accelerates the flow through a breach as shallow water,
and the discharge cannot be compared in a computation of 10 steps from water at rest (it is verified in
[test/breachflow](../../breachflow/en/README.md)).

**Submerged walls.** The weir formula sets the discharge from the present levels on the two sides alone. When the wall is deeply
submerged, the volume moved in one step overtakes the level difference, and the flow turns back in the next step: an oscillation.
`f_wall_length = 1` limits the discharge to the one that removes the level difference in one step. With `= 0`, seawalls have no such limit
(river levees and paddy ridges have one also with `= 0`).

**Velocity.** The velocity of the formula for free overflow is q/h₁. The cell averages of the unit discharge M = (m, n) and of the velocity
u = (u, v) are sums of the values on the edges of the cell with the same weights. When water begins to cross onto dry land, the edges of the
wall are the only ones that carry water in a land cell beside the wall. The ratio of the two is therefore the head h₁, whatever the direction
of the wall. At a straight wall along a grid axis only one side of the cell carries water, so the velocity normal to the wall, uₙ, is half the
value on that side.

```math
\frac{\lvert \mathbf{M} \rvert}{\lvert \mathbf{u} \rvert} = h_1, \qquad u_n = \frac{q}{2 h_1}
```

Where a wall ends at the edge of the domain, and at rivers joined at corners, an axis edge carries a wall longer than its passage width (2.41
times for a wall of one row, 1.35 times for an edge that touches such a corner). If only the discharge is counted with this length, the
velocity comes out too small by that factor. The two equations tell whether the velocity is counted with the same length.

**Walls that cross a type 3 edge.** A lateral Neumann edge (type 3) sets the flow as if mirror images of the cells at the edge lay outside
it. If a wall reaches the edge, the same wall stands between the mirror images, which is a wall that continues straight on outside the
edge (Figure 3(a)). The cells on the two sides of the wall are neighbours along the edge, so the diagonal faces from one of them to the
mirror image of the other cross the wall. If the discharge of these faces is also set by the formula of the wall, and they carry the
length rΔ/2 of the diagonal edges inside the domain, the sum is exactly Δ in the row at the edge as well. An overflow that is uniform
along the wall should then be the same in every row, including the row at the edge, and the flow in a canal between walls should be the
same as in open water of the same depth.

**Restart.** A run that is restarted from a saved state (`f_state_restore = 1`) should give the same result as an uninterrupted run. The
crest of the walls, the floor level of a breach and the crest from which the depth of the section shape is measured are set by the ground
at the start of the run and do not change when the ground moves. If the preparation of the restart sets them again from the ground at the
time of the save, the result deviates. The water depth of the cells of prescribed level is also changed after the flow step, by the
motion of the bed and by infiltration, so the restart continues from the saved depth instead of setting it again from the prescribed level.

## Criteria

`Check_wallflow.py` judges items 1 to 10 and 12, and `restart_check.sh` judges item 11. R₀ is the theoretical value above.

**1. Overflow.** 23 walls with square cells, and the same walls with the 4-neighbour setting (over_r0) and as one-way walls (over_flap).

```math
\left\lvert R/R_0 - 1 \right\rvert \le 0.01
```

**2. Ends.** |R − 1| ≤ 0.01 for levees of only 1, 2 and 3 rows whose two ends are at the edge of the domain (two directions of the wall).

**3. Rectangular cells.** |R − 1| ≤ 0.01 for walls along the axes (two directions), and 0.99 ≤ R ≤ 1.25 for oblique walls.

**4. Breaches (`f_br_flow = 0`).** |R − 1| ≤ 0.01 at 0° and 45°, and 0.98 ≤ R ≤ 1.16 at 26.6°. |R − 1| ≤ 0.01 at 0° with rectangular cells.

**5. Leak.** The volume that reaches the other side is exactly 0 (four angles).

**6. Submerged seawall.** The share of steps in which the change of the level difference reverses is at most 0.2 from step 80 on. The
largest level difference from step 2 on is at most 0.1 m.

**7. One-way walls.** The volume that leaves the land is 0.99 to 1.01 times the volume over the same terrain without a wall.

**8. Forced drainage.** R with respect to the critical flow of the water depth h on land, $`\sqrt{8g/27}\,h^{3/2}`$, is within 1 % of R₀.

**9. Velocity.** The first inequality in the land cells beside the walls of all panels except the breaches (over_wl1, over_rect and
over_flap), and the second one as well at the walls along the axes.

```math
\left\lvert \frac{\lvert \mathbf{M} \rvert}{h_1 \lvert \mathbf{u} \rvert} - 1 \right\rvert \le 0.01, \qquad
\left\lvert \frac{2 h_1 u_n}{q} - 1 \right\rvert \le 0.01
```

**10. Record of `f_wall_length = 0`.** To confirm that the check tells the two apart: R ≥ 1.15 for levees, R ≥ 1.7 for seawalls, R ≥ 1.7
for one-site breaches, a leak ≥ 0.2 at 26.6°, a share of reversing steps ≥ 0.9, and a ratio ≥ 1.4 for one-way seawalls.

**11. Restart.** For restart_breach and restart_sect, the state saved at the end (`state.dat`, `swflow_enc.dat`) of an uninterrupted run to
60 s and of a run saved at 30 s and restarted to 60 s is identical byte by byte.

**12. Walls that cross a type 3 edge.** In the edge panels whose water level is below the crest and in the canals of flow, the water behind
the walls is exactly 0. In the edge panels with overflow, |R − 1| ≤ 0.01 in every row, including the rows at the edges
(`f_wall_length = 1`), and the depth (m), velocity (m/s) and unit discharge (m²/s) of every cell are within 10⁻⁶ of the middle row (also
with `= 0`). The depth (m) and the velocity (m/s) along the canals of flow are also within 10⁻⁶ of the open water.

The exit code of `Check_wallflow.py` is 0 if all items pass, 1 if an item fails, and 2 if the results to be judged cannot be read. That of
`restart_check.sh` is 0 if the states agree and 1 if they do not.

## Results

![Results: discharge ratio per length of the wall, breaches, leak, and level difference across the submerged seawall](figs/result.svg)

**Figure 2** (a) Discharge ratio R per length of the wall. (b) R of the breaches. (c) Volume that leaked to the other side within 100 s.
(d) Level difference across the submerged seawall (the first 20 s).

R of the straight walls:

| Wall | θ | Theory | `f_wall_length = 1` | `= 0` (reference) | Theory, 4-neighbour | 1, 4-neighbour |
|---|---:|---:|---:|---:|---:|---:|
| Levee of a wide river | 0° | 1.000 | 0.999 | 1.240 | 1.000 | 0.999 |
| | 18.4° | 1.080 | 1.078 | 1.307 | 1.265 | 1.262 |
| | 26.6° | 1.080 | 1.078 | 1.294 | 1.342 | 1.338 |
| | 45° | 1.000 | 0.999 | 1.170 | 1.414 | 1.410 |
| One-cell-wide river (joined at corners) | 18.4° | 1.080 | 1.076 | 1.175 | 1.265 | 1.260 |
| | 26.6° | 1.080 | 1.076 | 1.107 | 1.342 | 1.336 |
| | 45° | 1.000 | 0.996 | 0.875 | 1.414 | 1.406 |
| One-cell-wide river (joined at sides) | 18.4° | 1.080 | 1.077 | 1.306 | 1.265 | 1.261 |
| | 45° | 1.000 | 0.998 | 1.169 | 1.414 | 1.410 |
| Seawall | 0° | 1.000 | 0.999 | 2.115 | 1.000 | 0.999 |
| | 18.4° | 1.080 | 1.078 | 2.137 | 1.265 | 1.262 |
| | 45° | 1.000 | 0.999 | 1.788 | 1.414 | 1.410 |
| Paddy ridge | 0° | 1.000 | 1.000 | 1.242 | 1.000 | 1.000 |
| | 45° | 1.000 | 1.000 | 1.171 | 1.414 | 1.413 |

R of the breaches (each entry: 1, 2 and 4 sites):

| θ | `f_wall_length = 1` | `= 0` (reference) |
|---:|---|---|
| 0° | 0.999, 0.999, 0.999 | 2.068, 1.654, 1.447 |
| 26.6° | 1.144, 1.144, 1.045 | 2.221, 1.665, 1.387 |
| 45° | 0.999, 0.999, 0.999 | 1.756, 1.463, 1.316 |

| Item | `f_wall_length = 1` | `f_wall_length = 0` (reference) |
|---|---|---|
| 1. Overflow | At most 0.42 % from the theory; 0.59 % with the 4-neighbour setting, 0.42 % with one-way walls (pass) | 0.88 to 2.12 times the theory (R₀) |
| 2. Ends (1, 2 and 3 rows) | 0.999 (pass) | 0.999, 1.119, 1.160 |
| 3. Rectangular cells | 0.997 to 1.000 along the axes, 1.084 to 1.204 oblique (pass) | — |
| 5. Leak (0°, 18.4°, 26.6°, 45°) | 0, 0, 0, 0 (pass) | 0, 23, 25, 25 % |
| 6. Submerged seawall | 5 % of the steps reverse, level difference at most 0.091 m (pass) | 100 % of the steps reverse, at most 1.16 m |
| 7. One-way walls | 1.002 to 1.004 for levees and seawalls (pass) | Levees 1.002 to 1.004, seawalls 1.47 to 1.65 |
| 8. Forced drainage | At most 0.25 % from the theory (pass) | — |
| 9. Velocity | Discharge / velocity 0.994 to 1.000 times h₁, velocity normal to the walls along the axes 0.998 to 1.000 times the theory (pass) | — |
| 11. Restart | Identical in both configurations (pass) | — |
| 12. Walls that cross a type 3 edge | No water behind the walls, R of 0.997 to 0.999 in all rows, differences between the rows within round-off (at most 1e-19), difference between the canals and the open water 0 (pass) | No water behind the walls, differences between the rows of at most 4e-8 (pass) |

- With `f_wall_length = 0`, a seawall passes about 1.7 times as much as a levee of the same shape. On the edges of seawalls the
  coefficient that reassigns the openings beside a wall (`f_opening_dynamic`) also multiplies the discharge of the weir formula. With 1 it
  is not applied to a discharge set by the formula.
- With `= 0`, R of the one-cell-wide river joined at corners falls below 1 at 45° (0.875). At the corners one diagonal edge between river
  and land is missing on each bank. Water also leaks through the edges between the land cells.
- R of the breaches at 26.6° is 1.05 to 1.14. The length that one site carries depends on its place in the staircase, and with more sites
  the ratio approaches the theoretical value of the straight wall, 1.08.
- Item 11 detects mistakes in the preparation of the restart. With a version changed so that it sets the floor of the breach from the
  ground at the time of the save, the water depth at 60 s differs by up to 0.036 m; with the crest of the section shape, by 0.035 m. With a
  version that sets the depth of the cells of prescribed level again, the difference is less than 0.000001 m, and the byte comparison of
  the saved state detects it.
- Every condition of item 12 fails with a program that does not see the walls on the faces of a type 3 edge. Water then passes behind the
  wall in the row at the edge although its level is below the crest (over the 10 steps, 1.3 % of the overflow with h₁ = 0.5 m; the flow is
  still growing), and the flow in the canals differs from the open water by up to 0.19 m in depth and 0.85 m/s in velocity (runs that are
  not part of Run.sh).

![Plan of a wall that crosses a type 3 edge, and velocity of the flow through canals between walls](figs/edge.svg)

**Figure 3** (a) A wall that crosses a type 3 edge, with the boundary faces and interior edges across it. (b) Velocity along the canals
(flow_ns after 2 s). The flow with an initial velocity of 1 m/s decays to 0.996 m/s by the friction of the bed alone, as if the same
walls and the same flow continued outside the edges. In every canal it is uniform up to the edges.

## Limitations

- **Over oblique walls the discharge is still up to 8 % too large.** The theoretical value R₀ is not 1, and a distribution that uses only
  the widths of the edges cannot remove the difference. With cells of 10 m × 15 m it is up to 1.20 times. The 4-neighbour setting
  (`p_diagratio = 0`) counts the length of the staircase itself, which is 1.41 times at 45°.
- The weir formula itself (the coefficient 0.35 of Honma, the shape of the crest, the direction of the flow) is not verified. What is
  verified is only how the discharge of the formula is distributed over the length of the wall.
- The discharge of submerged overflow is not compared with the formula. Over a submerged wall the limit can make the discharge smaller
  than the formula. The hold case only checks that the level difference does not oscillate.
- The leak, submerged-wall and one-way runs cover a short time and one condition each.
- The velocity is judged only in the land cells beside the walls, over 10 steps that start from dry land. If the dynamic reassignment of the
  openings is switched off (`f_opening_dynamic = 0`), the discharge stays the same, but the velocity in the cells at the ends of walls and at
  rivers joined at corners becomes too small (in a trial with the same panels, discharge / velocity was up to 2.41 times h₁).
- The restart is checked for one time of the save and for two processes that move the ground (bed load and prescribed bed motion). To give
  a difference within 60 s, the ground moves much faster than in nature (`morfac = 20` for the bed load).
- The edges between land cells across a river joined at corners are closed also where the land should be connected (the head of a river,
  above a culvert).
- The overflow of walls that cross a type 3 edge is compared only for walls normal to the edge (θ = 0°). The mirror images mean that the
  wall continues normal to the edge, so where a wall meets the edge obliquely, the overflow in the row at the edge is not that of the rows
  further inside (in a trial with a levee at 45°, 1.21 and 0.50 times that of the inner rows at the two opposite edges). There is no panel
  in which a paddy ridge crosses an edge, because plots cannot be placed in the outermost cells of the grid (the run stops at the start).
- Rivers with a subgrid width (`fn_width`), levees on one side only, and combinations with the non-hydrostatic correction or salt water are
  not part of this verification.

## Running

```
make
./Run.sh            # serial (17 configurations and the restarted runs, about 15 s with one thread)
./Run_MPI.sh 2      # MPI (N ranks, default 2); the same judgement, then a byte comparison of state.dat with the serial result
python3 Fig.py      # draws Figures 1 to 3 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

There is no comparison with a reference. `Check_wallflow.py` judges the results by the theory above, and `restart_check.sh` by the
agreement with the uninterrupted run. If `Run.sh` has been run before in the same place, `Run_MPI.sh` compares
`save_<configuration>/state.dat` of the 17 configurations with the serial results (`save_<configuration>_serial/`) byte by byte.

| File | Contents |
|---|---|
| `make_wallflow.py` | Writes the input and holds the constants of the geometry and the conditions, shared with `Check_wallflow.py` and `Fig.py` |
| `param_<configuration>.txt` | Parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | Write the input, run the 17 configurations and judge |
| `Check_wallflow.py` | Judgement (items 1 to 10 and 12) |
| `restart_check.sh` | Judgement (item 11): runs the computation saved at 30 s and the restarted one, and compares the final states |
| `Fig.py` | Figures 1 to 3 |

## Related documents

- [Channels explained](../../../docs/en/users_guide/channel_models.md) — formulas and settings of levees, breaches and seawalls
- [Overflow and free overfall](../../../docs/en/users_guide/overflow.md) — where the weir formula is used, and the discharge over oblique walls
- [Passage-width adjustment](../../../docs/en/users_guide/passage_width.md) — the passage widths of the eight-direction edges and `p_diagratio`
- [Eight and four neighbours](../../../docs/en/users_guide/connectivity.md) — how cells that join at corners are treated
- [Suspend and restart](../../../docs/en/users_guide/restart.md) — what is saved, and the agreement with uninterrupted runs
- [Boundary conditions](../../../docs/en/users_guide/boundary.md) — how type 3 edges are treated, and walls that cross them
- developer.md §203 (design of `f_wall_length` and this verification), §211 (velocity at the ends of walls), §220 (walls that cross a type 3
  edge) and §7.11 (the restart item), all in Japanese
- [test/overfall](../../overfall/en/README.md) (overflow of weirs and cliffs made of terrain cells),
  [test/wallpond](../../wallpond/en/README.md) (still water beside levees), [test/bankhalo](../../bankhalo/en/README.md) (agreement of MPI
  runs with levees)

## References

[^honma40]: Honma, M. (1940): Coefficient of discharge of low overflow weirs. *J. Jpn. Soc. Civil Eng.*, 26(6), 635–645; 26(9), 849–862 (in Japanese). (Honma formula; coefficients 0.35 and 0.91)
