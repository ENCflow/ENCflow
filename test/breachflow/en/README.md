# test/breachflow — water and sediment through a fully breached levee

> English mirror of test/breachflow/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This verification checks how water and sediment pass where a levee represented as a virtual wall has been breached completely
(edges of a breach site whose crest ratio is 0). It judges `f_br_flow = 1` of `&list_channel_breach` (the default: the wall is
removed, the edge is solved by the shallow-water equations, the discharge is limited to that of a free overflow, and bed load
passes) and lists the same quantities for `= 0` (a weir formula over the initial ground on the land side, no sediment). Falling
and submerged flows are compared with theory, a channel with a moving bed with a run without a levee, and a breach along a river
with a run in which the levee is given as terrain. It also confirms that water and sediment pass in the same way at an edge of type 3
of the domain when the breach reaches it.

With `f_br_flow = 1`, the discharge coefficient of the falling flow is 0.350, the theoretical value, in all 18 channels, and the
head difference of the submerged flow is within 0.026 m of the theory. The coefficient of the falling flow is also 0.350 when it is
solved with the kinematic wave (`f_govequation = 2`). Once a levee that crosses a channel obliquely is fully
breached, the bed level agrees within 0.2 mm with the run without a levee. For the breach along a river, the volume of water that
leaves for the land is 0.94 times that of the run with the levee as terrain: 6 % too little on a 10 m grid. For a breach that
reaches edges of type 3, all rows along the levee have the same depth and bed level (in single-precision output). With
`f_br_flow = 0`, the head difference of the submerged flow is up to 7.7 times the theory, and the volume of the breach with a
moving bed is 0.46 times the reference.

**Contents**

- [Configurations](#configurations)
- [Theory](#theory)
- [Criteria](#criteria)
- [Results](#results)
- [Limits](#limits)
- [Running](#running)
- [Related documents](#related-documents)

## Configurations

![Layout: longitudinal sections of the falling and submerged flow, the levee across a channel with a moving bed, and the plan of a breach along a river](figs/setup.svg)

**Figure 1** Layout. (a)(b) Longitudinal sections of the channels one cell wide (five cells on each side of the breach). E is the
total head of the river, t the water level on the land side and ΔE their difference, all measured from the breach floor. (c) The
channel with a moving bed and the fully breached levee across it. (d) The breach of a levee along a river.

The grid spacing is 10 m. Six geometries are run in twelve configurations.

| Geometry | Contents | Grid | Compared with |
|---|---|---|---|
| free | 18 channels, one cell wide. The western 12 cells are the river, the eastern 12 the land, and the levee between them is fully breached from the start. The discharge is given, and the water falls into a cell kept empty at the eastern end | 24 × 35 | free-overflow formula |
| sub | 20 channels in the same arrangement; the water level at the eastern end of the land is given | 24 × 39 | energy equation of the flow over a step |
| kin | 7 channels, one cell wide. The river and the land both descend eastward at 1/200, and the two cells on either side of the levee have the same ground level. The discharge is given, and the water falls into a cell kept empty at the eastern end. Solved with the kinematic wave | 24 × 13 | free-overflow formula |
| pass | four channels, 6 cells wide and 40 cells long, with a moving bed. A fully breached levee crosses them at right angles or obliquely (26.6°) | 40 × 27 | the same channels without a levee |
| edge | three pairs of a river 3 cells wide and land 7 cells wide. The levee between them is fully breached from one end of the domain to the other from the start, so that both ends of the breach touch edges of type 3. The sand bed moves. Solved with the diffusion wave | 32 × 8 and 8 × 32 | the middle row along the levee |
| plan | 400 m square. 50 m of a 3 m high levee along a 50 m wide river (3 m below the land) breaches between 10 and 15 min. The river bed and the land are sand that the flow can erode | 40 × 40 | a run in which the levee is terrain (20 m thick) |

The channels of free, sub and kin occupy every other row, and the rows between them are outside the domain (walls). Each channel
has its own conditions.

- **free**: combinations of the land level minus the river bed, p = −3, −1, 0, 1, 3 and 6 m (negative: the river bed is higher),
  and the total head of the river, E = 0.5, 2 and 4 m. The given discharge is the one for which the theoretical coefficient 0.35
  yields that E.
- **sub**: combinations of p = −3, 0, 3 and 6 m and five pairs of the land water level t and the unit discharge q (1.5 m with 2
  and 4 m²/s, 3 m with 4, 8 and 12 m²/s).
- **kin**: the discharges for seven values of E from 0.5 to 4 m. The kinematic wave does not solve the gradient of the depth, so the river
  and the land are given a slope to make the water flow.

In pass, a uniform flow 2 m deep (slope 0.001, n = 0.03) starts from a bed with a sand hump (0.2 m high) and moves bed load of
2 mm grains, accelerated 20 times. There are channels in which the flow crosses the levee from the river to the land and the other
way round, for each of the two wall directions. No sand enters at the upstream end, so the bed degrades from there, and a pond 5 m
deep in the last 5 cells collects the sand that arrives.

In the three pairs of edge, the land level minus the river bed p is 2, 0 and −3 m. The river level starts 1 m above the breach floor,
and within 30 s the water leaves for the land over the whole length of the levee and scours the bed (2 mm grains, accelerated
20 times). Type 3 is a boundary condition which assumes that the same river and levee continue outside the edge
([boundary conditions](../../../docs/en/users_guide/boundary.md)). With the dynamic wave, the advection term at an edge of type 3 is an
approximation, and the rows next to the edge differ slightly from the inner ones even without a wall. The diffusion wave
(`f_govequation = 1`), which has no advection term, is used here to examine the wall alone.

In plan, the river carries 700 m³/s (uniform depth 4.7 m) and bed load of 1 mm grains moves in real time.

| Configuration | Contents |
|---|---|
| free_f1, free_f0 | `f_br_flow` = 1, 0 |
| sub_f1, sub_f0 | `f_br_flow` = 1, 0 |
| kin | kinematic wave (`f_govequation = 2`) with `f_br_flow = 1` |
| pass_wall, pass_none | fully breached levee (`f_br_flow = 1`), no levee |
| edge_ns, edge_we | levee running north–south, west–east (`f_br_flow = 1`) |
| plan_levee | the levee is terrain, and the ground of the breach is lowered to the land level over the same period (`fn_bedmotion`) |
| plan_f1, plan_f0 | levee as a virtual wall with `f_br_flow` = 1, 0 |

## Theory

**Falling flow.** Let E be the total head of the river measured from the breach floor (the higher ground of the two sides). By
Honma's formula for free overflow[^honma40], the unit discharge of a flow that falls freely to the land side is

```math
q = \mu\sqrt{2g}\,E^{3/2},
\qquad
E = h_r + \frac{u_r^2}{2g}
```

where $`h_r`$ is the river level measured from the breach floor, $`u_r`$ the velocity in the river and μ = 0.35. The largest
discharge that a hydrostatic shallow-water flow can carry over a step (critical flow) corresponds to μ = 0.385, so the formula is
10 % below the limit of the shallow-water equations. `f_br_flow = 1` limits the computed discharge to this value, so the
coefficient of the falling flow should be 0.35.

**Submerged flow.** When the land water level t is high, the flow over the breach does not become critical. If the depth over the
breach equals t, the velocity there is $`u_1 = q/t`$, and the velocity after entering the land is $`u_2 = q/t_2`$. The land depth
$`t_2`$ exceeds t by |p| when the river bed is higher (p < 0). The flow that descends the step and expands loses
$`(u_1 - u_2)^2/2g`$[^chow59], and the velocity head on the land does not count as water level, so the difference between the total
head of the river and the land level is the first value below. Where the discharge reaches the limit of the free overflow, the
second value, given by that limit, is larger.

```math
\Delta E = E - t = \max\left(
\frac{u_2^2 + (u_1 - u_2)^2}{2g},\;
\left(\frac{q}{\mu\sqrt{2g}}\right)^{2/3} - t
\right)
```

**As if there were no wall.** A fully breached levee leaves nothing in the way of water or sediment. The run with a fully breached
levee across the channel should give the same bed as the run without a levee.

**A breach that reaches an edge of type 3.** The river, the levee and the breach are uniform along the levee and continue unchanged
outside the edge of type 3, so all rows should give the same result. The diagonal neighbours of a cell next to the edge lie outside the
domain, and the diagonal faces towards them are solved with the values of the cell moved back into the domain. Unless the breach is
treated as reaching these faces, water and sediment pass differently in the row next to the edge.

**Breach along a river.** There is no exact solution. The volume of water that leaves for the land is compared with a run in which
the same levee is terrain and the ground of the breach is lowered. Runs with the levee as terrain have been compared with
laboratory measurements ([example breach_flume](../../../examples/breach_flume/en/README.md)).

## Criteria

`Check_breachflow.py` judges the results of `f_br_flow = 1` by the following items and lists the same quantities for `= 0`.

**1. Falling flow.** Discharge coefficient of the 18 channels. E is obtained from the depth of the channel cell next to the breach
and the given discharge.

```math
0.32 \le \frac{q}{\sqrt{2g}\,E^{3/2}} \le 0.352
```

**2. Submerged flow.** Deviation of the head difference from the theory in the 20 channels.

```math
\left\lvert \Delta E - \Delta E_{\mathrm{theory}} \right\rvert \le 0.03\ \mathrm{m}
```

**3. Steadiness.** In the 38 channels of items 1 and 2, the river depth changes by at most 0.01 m between the middle and the end of
the run.

**4. As if there were no wall.** In the four channels of pass, the difference in bed level Z between the runs with and without the
levee, over the reach without the first 8 cells and the last 9 cells, stays within the following range. The bed in that reach must
also have moved by at least 0.2 m.

```math
\max \left\lvert Z_{\mathrm{wall}} - Z_{\mathrm{none}} \right\rvert \le 0.01\ \mathrm{m}
```

**5. Breach along a river.** The ratios of the volume V of water that left for the land and of the discharge Q after 50 min to those
of the run with the levee as terrain (subscript levee) are in the following range, and the lowest bed around the breach is at least
1 m below the initial land.

```math
0.85 \le V/V_{\mathrm{levee}} \le 1.10,
\qquad
0.85 \le Q/Q_{\mathrm{levee}} \le 1.10
```

**6. Record of `f_br_flow = 0`.** To confirm that the test can tell the difference: with `= 0`, at least one channel has a head
difference of twice the theory or more, and the volume of the breach along the river is at most 0.6 times the reference.

**7. Falling flow with the kinematic wave.** The discharge coefficients of the seven channels of kin are in the range of item 1, and
the river depth is steady in the sense of item 3. The kinematic wave has no force (gradient of the depth) that drives water through a
breach with the same ground level on both sides. Unless the edges of the breach are driven by the difference in water level, water
keeps piling up in front of the levee. This item confirms that this treatment is at work.

**8. Breach that reaches edges of type 3.** In the three pairs of edge_ns and edge_we, the differences in depth h and bed level Z
between a row a along the levee and the middle row m are in the following range in every row and cell. The bed of each pair must also
have moved by at least 0.05 m.

```math
\max \left\lvert h_a - h_m \right\rvert \le 0.005\ \mathrm{m},
\qquad
\max \left\lvert Z_a - Z_m \right\rvert \le 0.001\ \mathrm{m}
```

The exit code is 0 when everything passes, 1 when an item fails and 2 when the results cannot be read.

## Results

![Results: discharge coefficient of the falling flow, head difference of the submerged flow, bed of the channel with the oblique levee, and discharge of the breach along a river](figs/result.svg)

**Figure 2** (a) Discharge coefficient of the falling flow (grey band: range of item 1; broken line: 0.35). Marks of the same p are
shifted sideways so that they do not overlap. (b) Head difference between the river and the land level in the submerged flow
(log-log; grey band: range of item 2). (c) Bed of the middle row of the channel with the oblique levee, without the channel slope.
(d) Discharge to the land of the breach along a river.

Discharge coefficient of the falling flow (each entry: E = 0.5, 2 and 4 m).

| Land level minus river bed p | `f_br_flow = 1` | `f_br_flow = 0` (for reference) |
|---:|---|---|
| −3, −1, 0 m | 0.350, 0.350, 0.350 | 0.294, 0.294, 0.294 |
| 1 m | 0.350, 0.350, 0.350 | 0.343, 0.323, 0.312 |
| 3 m | 0.350, 0.350, 0.350 | 0.349, 0.340, 0.330 |
| 6 m | 0.350, 0.350, 0.350 | 0.350, 0.346, 0.340 |

Difference between the total head of the river and the land level in the submerged flow (m). For p ≥ 0 the theory does not depend
on p.

| t (m) | q (m²/s) | theory (p ≥ 0) | `f_br_flow = 1` | `f_br_flow = 0` (for reference) | theory (p = −3 m) | `f_br_flow = 1` | `f_br_flow = 0` (for reference) |
|---:|---:|---:|---|---|---:|---:|---:|
| 1.5 | 2 | 0.091 | 0.077–0.091 | 0.164–0.234 | 0.050 | 0.054 | 0.196 |
| 1.5 | 4 | 0.382 | 0.382 | 0.451–0.656 | 0.382 | 0.382 | 0.613 |
| 3 | 4 | 0.091 | 0.086–0.091 | 0.329–0.394 | 0.045 | 0.047 | 0.349 |
| 3 | 8 | 0.363 | 0.346–0.363 | 0.675–0.887 | 0.181 | 0.207 | 0.705 |
| 3 | 12 | 0.914 | 0.914 | 1.060–1.448 | 0.914 | 0.914 | 1.394 |

| Item | `f_br_flow = 1` | `f_br_flow = 0` (for reference) |
|---|---|---|
| 1. Coefficient of the falling flow | 0.350 (pass) | 0.294–0.350 |
| 2. Head difference of the submerged flow | at most 0.026 m from the theory (pass) | 1.2–7.7 times the theory |
| 3. Steadiness | at most 0.004 m (pass) | — |
| 4. Bed compared with the channel without a levee | at most 0.05 mm with the levee at right angles, 0.19 mm with the oblique one; the bed moves by up to 0.82 m (pass) | — |
| 5. Breach along a river: volume | 535,000 m³, 0.94 times the terrain levee (571,000 m³) (pass) | 261,000 m³, 0.46 times |
| 5. Discharge after 50 min | 308 m³/s, 0.92 times the terrain levee (334 m³/s) (pass) | 122 m³/s, 0.36 times |
| 5. Lowest bed | 7.9 m below the initial land (terrain levee: 7.4 m) (pass) | 4.0 m below |
| 7. Coefficient of the falling flow with the kinematic wave | 0.350, depth changing by at most 0.004 m (pass) | — |
| 8. Difference between rows for the breach that reaches edges of type 3 | 0 in depth and in bed level for both levee directions; the bed of the pairs moves by up to 0.12–0.15 m (pass) | — |

![Results: bed 50 min into the run with a breach along a river, for the levee as terrain, f_br_flow = 1 and f_br_flow = 0](figs/bed.webp)

**Figure 3** Bed around the breach along a river after 50 min. Levels are measured from the initial land; the initial river bed is at
−3 m. Thick lines are the remaining virtual wall, brown cells the remaining levee (terrain).

- **The coefficient of `f_br_flow = 0` is small in the falling flow because it does not count the velocity head of the river.** The
  weir formula uses only the river level as its head, so the coefficient related to the total head is 0.294 where the river bed is
  as high as the land or higher. The deeper the river, the smaller its velocity head, and the coefficient approaches 0.35.
- **`f_br_flow = 0` holds back too much of the submerged flow.** The formula for a submerged weir assumes that the water is
  contracted over the crest (the land surface) and loses its whole velocity head. A breach with a flat floor has no such
  contraction, and the head difference needed to pass the same discharge becomes 2–8 times that of a flow without a wall.
- **With a moving bed, the discharge of `f_br_flow = 0` does not grow because its floor does not go down and sediment does not
  pass.** The weir floor remains the initial ground, and the discharge does not change even when the bed on both sides of the breach
  is scoured by 1 m. With `f_br_flow = 1`, the breach is scoured down to the level of the river bed and the discharge keeps growing
  (Figures 2(d) and 3).
- **The breach along a river passes a little less than 10 % too little compared with the terrain levee, and the gap narrows on a finer
  grid.** In trials without a mobile layer in the row with the given water level at the downstream end of the river (not part of this
  test), the volume is 0.94 times and the discharge after 50 min 0.93 times those of the terrain levee on the 10 m grid, and 0.95 and
  0.96 times on a 5 m grid. With the mobile layer kept, on a 5 m grid the bed of this row is scoured down to the bottom of the layer
  (20 m), the river level falls, and the ratios are 0.90 and 0.92 (see Limits).
- **Water and sediment pass in the same way at an edge of type 3 because the breach is taken to continue outside it.** If no sediment
  passed the boundary faces and the lower limit of the driving force were missing there, the bed of the rows next to the edge would
  differ from the middle row by up to 63 mm (not part of this test; bed load on the geometric pass widths, `fluv_route = 0`).

## Limits

- Only channels with a horizontal floor and flow at right angles to the levee are compared with theory. The discharge of a river that
  flows past the breach (side overflow) is only compared with another computation in item 5.
- The free-overflow coefficient 0.35 does not depend on the shape of the breach or on the lateral contraction. The coefficient of a
  real breach can differ from this value.
- Item 4 is one condition: the dynamic wave with bed load and the bed-slope correction (`fluv_slope = 1`). With `fluv_slope = 0`, bed
  undulations of ±0.3 m from one cell to the next along the flow grow with or without the levee (the difference due to the levee is
  within 1.1 mm; not part of this test).
- In the last 9 cells, which item 4 leaves out, the runs with and without the levee differ by up to 6 mm. The water falls
  there into the deep pond, the bed moves by up to 5.6 m, and tiny initial differences grow large. A run without a levee in which a
  single cell in the middle of the channel starts 2 mm higher shows a difference of up to 9 mm in the same place (not part of this
  test).
- When item 8 is solved with the dynamic wave, the default, the bed of the rows next to the edge differs from the middle row by up to
  0.4 mm because the advection term at an edge of type 3 is an approximation. In the same run without a levee, the difference is up to
  10 mm in the pair whose river bed is 3 m higher than the land (the bed moves by up to 1.7 m) and within 0.3 mm in the other two
  pairs (neither run is part of this test).
- At the downstream end of the river in item 5, the row with the given water level borders the free-outflow edge. The water added to
  keep the level leaves across the edge and takes sediment with it, so the bed of this row is scoured by up to 6.8 m in 50 min. On the
  10 m grid this changes the ratios of item 5 by less than 0.01 (difference from the trials without a mobile layer in this row).
- Edges that are not fully breached (crest ratio above 0) use the weir formula and stop sediment whatever `f_br_flow` is. The soil of
  the levee that is breaching is counted neither as fill of the breach nor as sediment carried downstream.
- The widening of the breach is not computed. The width and the time are input.

## Running

```
make
./Run.sh            # serial (twelve configurations; about 1 min on one thread)
./Run_MPI.sh 2      # MPI (N ranks, default 2); judged by the same Check_breachflow.py, state.dat compared with the serial run
python3 Fig.py      # draw Figures 1-3 in figs/ (python3 Fig.py en for the English version in en/figs/)
```

There is no comparison with a reference. `Check_breachflow.py` judges by the theory above and by the runs without a levee and with
the terrain levee. If `Run.sh` has been run in the same place before, `Run_MPI.sh` compares `save_<configuration>/state.dat` of the
twelve configurations byte by byte with the serial results (`save_<configuration>_serial/`).

| File | Contents |
|---|---|
| `make_breachflow.py` | input and the constants of the geometry and conditions, shared with `Check_breachflow.py` and `Fig.py` |
| `param_<configuration>.txt` | parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | create the input, run the twelve configurations and judge them |
| `Check_breachflow.py` | criteria (items 1–8) |
| `Fig.py` | Figures 1–3 |

## Related documents

- [Channel settings](../../../docs/en/users_guide/channel.md) — levees and breaches
- [Channel models](../../../docs/en/users_guide/channel_models.md) — formulas of the breach and how fully breached edges are treated
- [Overflow and free fall](../../../docs/en/users_guide/overflow.md) — where the overflow formulas are used
- [Boundary conditions](../../../docs/en/users_guide/boundary.md) — edges of type 3
- [Example breach_flume](../../../examples/breach_flume/en/README.md) — a flume experiment on a levee breach reproduced with a virtual
  wall and with a levee given as terrain
- developer.md §226 (design of `f_br_flow` and of this test; Japanese)
- [test/wallflow](../../wallflow/en/README.md) (discharge over levees and wall length), [test/overfall](../../overfall/en/README.md)
  (flow over steps of the grid)

## References

[^honma40]: Honma, M. (1940): Coefficient of discharge of low overflow weirs. *J. Jpn. Soc. Civil Eng.*, 26(6), 635–645; 26(9), 849–862 (in Japanese). (Honma formula; coefficients 0.35 and 0.91)

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Specific energy, critical flow and the loss of a sudden expansion)
