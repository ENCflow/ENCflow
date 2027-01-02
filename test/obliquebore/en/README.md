# test/obliquebore — bores oblique to the grid, and an oblique hydraulic jump

> English mirror of test/obliquebore/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test computes bores travelling at 0 to 45° to a grid axis, and a standing hydraulic jump that the flow crosses
obliquely, and compares them with the solution. It judges the results of the advection option `f_advection_diagonal = 1`, and
lists the errors of the default (0) in the same tables.

**With `f_advection_diagonal = 1`, both the speed of the bore and the flow behind it are close to the solution in every
direction.** The speed differs from the solution by −0.8 to +1.4 %, and within one kind of flow it varies with the direction by
0.3 to 1.5 %. With the default the difference is −5.7 to +1.6 %, and it varies by 2.0 to 7.1 %. The spurious flow along the
front that the default produces behind the bore (up to 17 % of the velocity behind it, for a bore moving into still water) is
0.3 % or less.

With either setting, an error remains in the bore that has a flow along its front. With `f_advection_diagonal = 1` the
velocity along the front is off by up to 3.0 % ([Limitations](#limitations)).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [Running](#running)
- [Related documents](#related-documents)

## Setup

![Setup: plan, depth along the measuring line, and the directions of the three flows](figs/setup.svg)

**Figure 1** Setup. (a) Plan (θ = 30° as an example). The water west of the initial step (blue line) is deep, and the bore
advances to the black line. The yellow band is where the values are read. (b) Depth along the measuring line: the initial
values and the solution after 10 s. (c) Water velocity (blue) and speed of the front (black) in the three flows, with the
front drawn vertically.

| Item | Value |
|---|---|
| Domain | 340 m × 340 m; flat bed, no friction; walls on all four sides |
| Initial depth | 10 m on one side of a straight line through the centre of the domain and 1 m on the other; the cells that the line crosses take the mean weighted by the areas on the two sides |
| Direction θ | angle of the normal of the line from east: 0, 15, 30 and 45° |
| Cells | squares of 2 m; rectangles of 4 m × 2 m and 2 m × 4 m (east-west × north-south) |
| Simulated time and time step | 10 s; 0.025 (s) times the short side of the cell (m) |
| Advection term | default except for `f_advection_diagonal` |

There are three kinds of flow, which differ only in the uniform velocity given at the start.

| Name | Initial uniform velocity | Motion of the front |
|---|---|---|
| `still` | none | the bore moves into still water at 9.8 m/s |
| `along` | 5 m/s along the front | the bore moves at the same speed, and the water keeps flowing along the front |
| `jump` | 9.8 m/s towards the front and 4.9 m/s along it | the front stands still (an oblique hydraulic jump); the Froude number upstream is 3.1 for the component normal to the front |

There are 15 configurations with `f_advection_diagonal = 1` (three flows × four directions on square cells, and three of
`still` on rectangular cells) and 14 with the default 0. The direction of the flow along the front is the one that gives the
larger errors.

## Theory

**A bore moving into still water.** On a flat bed without friction, the dam break of a straight step has an exact solution
(Stoker 1957[^stoker]). For initial depths of 10 m and 1 m, the speed of the bore is 9.814 m/s, and behind it the depth is
3.962 m and the velocity is 7.337 m/s. The solution does not depend on the direction of the step, so any change of the computed
values with the direction is an error made by the grid.

**The same bore with a uniform flow added.** On a flat bed without friction, when the same velocity is added everywhere, the
solution moves with that velocity without changing its shape. The added velocity gives two more flows.

- **A velocity along the front** (`along`): the depth and the velocity normal to the front do not change. The velocity along the
  front is only carried with the water, so it does not change across the bore and keeps its initial value everywhere.
- **In addition, a velocity opposite to the speed of the bore** (`jump`): the bore stands still and becomes a hydraulic jump,
  which the water crosses obliquely. The velocity along the front is the same upstream and downstream of the jump.

In all three flows **the velocity along the front never changes from its uniform initial value**. Any change in the computation is
a spurious flow made by the grid.

**The lateral faces of diagonal edges.** The advection term on the ENC grid counts the momentum that passes through the faces of a
control volume around each edge. `f_advection_diagonal = 1` splits the water passing the lateral faces of a diagonal edge over the
control volumes of the parallel edges it is exchanged with. The split satisfies both the water balance of every control volume and
the cancellation between neighbouring control volumes. The default 0 satisfies them only where the flow is uniform, and this
becomes an error across a bore ([Advection schemes](../../../docs/en/users_guide/advection.md#42-control-volume-and-faces) §4.2).

## Pass criteria

`Check_obliquebore.py` reads averages over 10 m on either side of the normal of the front through the centre of the domain, and
checks the following four items for the configurations with `f_advection_diagonal = 1`. The front is where the depth equals the mean of
1 m and the depth of the solution behind the front.

1. The speed of the front $`s`$, the depth behind the front $`h`$ and the velocity normal to the front $`u_n`$ agree with the solution:
   $`\lvert s - s_0 \rvert \le 0.02\, S`$, $`\lvert h / h_m - 1 \rvert \le 0.02`$, $`\lvert u_n - u_{n0} \rvert \le 0.02\, u_m`$.
2. The velocity along the front $`u_t`$ keeps its initial value: $`\lvert u_t - u_{t0} \rvert \le \varepsilon\, u_m`$, with
   $`\varepsilon`$ = 0.01 for `still` and `jump` and 0.04 for `along`.
3. In the four directions on square cells, the largest and the smallest difference of the speed of the front are within $`0.02\, S`$ of
   each other (for each flow).
4. The run at 30° on 4 m × 2 m cells and the run at 60° on 2 m × 4 m cells, with east-west and north-south swapped, differ in depth by
   $`10^{-4}`$ m or less in every cell.

$`s_0`$, $`u_{n0}`$ and $`u_{t0}`$ are the values of the solution, and $`S`$, $`h_m`$ and $`u_m`$ are the speed of the bore moving into
still water and the depth and the velocity behind it. The speed is the slope of a straight line fitted to the positions at every second
from 4 to 10 s. The values behind the front are averages from 8 to 16 m behind it after 10 s.

The tolerances are the largest errors with `f_advection_diagonal = 1` (1.4 % for the speed and the values behind the front; 0.8 %, 3.0 % and
0.5 % for the velocity along the front; 1.5 % for the variation with the direction) plus a margin. For the configurations with
the default 0 the same values are printed but not judged. If they were, all three flows would fail.

## Results

### Variation with the direction

![Differences of the speed of the front and of the velocity along the front, for the three flows and the four directions](figs/result_angle.svg)

**Figure 2** Differences from the solution in each direction. Top: speed of the front. Bottom: velocity along the front. The grey bands are
the tolerances.

The values on square cells are as follows (directions 0, 15, 30 and 45° in this order).

| Flow | `f_advection_diagonal` | Speed of the front (%) | Depth behind the front (%) | Velocity along the front (% of the velocity behind the bore) |
|---|---:|---|---|---|
| `still` | 1 | +1.4, +1.2, +1.0, +1.0 | −1.2, −1.0, −0.8, −0.9 | 0.0, 0.0, −0.3, 0.0 |
| `still` | 0 (default) | +1.6, +0.5, −1.6, −0.3 | −1.3, −0.3, +1.4, +0.1 | 0.0, −13.4, −17.5, 0.0 |
| `along` | 1 | +0.7, 0.0, −0.8, +0.1 | −0.5, −0.2, +0.4, −0.2 | −1.2, −1.3, −3.0, −1.2 |
| `along` | 0 (default) | +1.3, −1.2, −4.8, −5.7 | −1.1, +0.8, +4.0, +5.1 | +1.0, −8.5, −15.7, −3.8 |
| `jump` | 1 | −0.2, −0.2, 0.0, −0.3 | −0.3, −0.2, −0.5, −0.2 | 0.0, +0.2, −0.5, +0.2 |
| `jump` | 0 (default) | −0.3, −0.8, −1.5, −2.2 | −0.3, +0.1, +0.9, +1.7 | +0.6, −2.3, −4.7, −0.1 |

Along a grid axis (0°) the two settings differ little; they part in the oblique directions. With the default the bore lags, the depth
behind it becomes larger accordingly, and a spurious flow along the front appears.

### The spurious flow behind the bore

![Plan of the velocity along the front after 10 s; the default leaves a band behind the bore](figs/result_map.webp)

**Figure 3** Velocity along the front after 10 s, for the bore moving at 30° into still water. In the solution it is 0 everywhere. The
flows at the top left and the bottom right come from the walls.

![Depth and velocity along the front on the measuring line, for the bore and the standing jump](figs/result_profile.svg)

**Figure 4** Depth and velocity along the front on the measuring line (direction 30°, after 10 s). The broken line is the position of the
water that was at the initial step. The water that has passed through the bore is ahead of this line.

With the default, all of the water that has passed through the bore acquires a flow along the front. Behind the bore it is 1.3 m/s (17 % of the
velocity there), which turns the flow by 10°. With `f_advection_diagonal = 1`, only about 0.1 m/s remains in the one or two cells of the front
itself.

### Rectangular cells

| Configuration | `f_advection_diagonal` | Speed of the front (%) | Depth behind the front (%) | Velocity along the front (% of the velocity behind the bore) |
|---|---:|---:|---:|---:|
| 4 m × 2 m, 30° | 1 | −0.2 | 0.0 | +0.1 |
| 4 m × 2 m, 30° | 0 (default) | −0.6 | +0.2 | −3.6 |
| 4 m × 2 m, 60° | 1 | +0.9 | −0.9 | +0.8 |
| 4 m × 2 m, 60° | 0 (default) | −0.4 | +0.2 | +3.0 |

The run at 60° on 2 m × 4 m cells gives the same value in every cell as the run at 30° on 4 m × 2 m cells (east-west and north-south
swapped).

## Limitations

- **In the bore that has a flow along its front, an error of 1 to 3 % remains in the velocity along the front** (`along`). The largest is
  3.0 %, at 30°. About 1 % of it arises because the rules of the advection term that leave out values which do not represent the entering
  water ([Advection schemes](../../../docs/en/users_guide/advection.md#44-when-the-upwind-value-does-not-represent-the-entering-water-walls-dry-cells-boundaries)
  §4.4) act a little at the front. With all of these rules switched off, 1.8 % remains (a run that is not part of `Run.sh`).
- **The errors that remain do not shrink on a finer grid.** On cells of 1 m, the speed of the bore at 30° differs by +1.1 % for `still` and
  −0.7 % for `along`, and the velocity along the front for `along` by 3.2 %, almost the same as on cells of 2 m (runs that are not part of
  `Run.sh`). The errors of the default 0 remain in the same way (−1.5 %, −4.7 % and 16 % in the same order).
- **A bore along a grid axis, too, travels 1.4 % too fast into still water.** This error does not depend on `f_advection_diagonal`, and it is
  about as large as that of the bore in [test/dambreak](../../dambreak/en/README.md). It arises because the recomputation of the adaptive
  Runge-Kutta scheme adds momentum to the bore; with `f_adaptive_runge = 0` in `&list_enc` the difference is within 0.1 % (a run that is not
  part of `Run.sh`). The reason, and the viscosity to use together with that setting, are in the
  [ENC grid](../../../docs/en/users_guide/encgrid.md#65-the-spike-at-the-front-of-a-bore-and-a-viscosity-that-acts-only-there) §6.5; the test
  is [test/borefront](../../borefront/en/README.md).
- **Only one strength of the bore is tested**: a strong bore, whose depth behind is 4.0 times the depth ahead. The errors of the default become
  smaller for weaker bores (their size at each strength is in
  [Advection schemes](../../../docs/en/users_guide/advection.md#445-limits-of-the-default-rules) §4.4.5).
- **A small spurious flow remains in the water that was at the initial step** (around the broken line in Figure 4; 0.15 m/s for `jump`). It
  is an error of the few steps in which the step begins to collapse. It moves away from the bore, so it is outside the range that is judged.
- **Only bores on a flat, frictionless, wet bed are tested.** For fronts advancing over a dry bed see [test/dryfront](../../dryfront/en/README.md);
  the flow near openings in walls, steps and corner cells is covered by other tests.

## Running

```bash
cd test/obliquebore
make
./Run.sh          # serial: 29 configurations and the checks (about 5 minutes with one thread)
./Run_MPI.sh 2    # MPI: the 15 judged configurations, the same checks, and byte comparison with the serial and the 1-rank results
python3 Fig.py    # figures (needs matplotlib and numpy); python3 Fig.py en for the English version
```

`make_obliquebore.py` makes the input and the settings of each configuration (`data_*/`, `p_*.txt`) from `param.txt`. The test has no
reference.

## Related documents

- [Momentum advection schemes](../../../docs/en/users_guide/advection.md): the lateral faces of diagonal edges (§4.2), limits of the default
  (§4.4.5), when to choose the option (§8.1)
- [test/dambreak](../../dambreak/en/README.md): bores along a grid axis (comparison of the advection schemes)
- [test/rectcell](../../rectcell/en/README.md): the circular dam break, and cells that are not square
- [test/dryfront](../../dryfront/en/README.md): fronts advancing over a dry bed
- [developer.md §251](../../../docs/developer/251.md), [§252](../../../docs/developer/252.md) and [§259](../../../docs/developer/259.md): cause of
  the errors, derivation of the formulas, what the option contains, and the weights for water that only passes through

[^stoker]: Stoker, J. J. (1957) *Water Waves: The Mathematical Theory with Applications*. Interscience Publishers, New York.
