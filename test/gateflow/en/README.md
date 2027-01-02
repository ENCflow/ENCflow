# test/gateflow — Discharge through an opening in a wall

> English mirror of test/gateflow/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test compares the steady discharge through a narrow opening (a gate, a levee breach, a gap between buildings) in a
wall with the solution of a separately written finite-volume method on a fine grid. It judges `f_opening_dynamic = 4`
(`&list_enc`; the "corner rule", which closes the diagonal edges cutting the corner of a wall; [passage-width adjustment
§5.4](../../../docs/en/users_guide/passage_width.md#corner-rule)) and shows the same quantities for the default 3 for
reference. It also varies the direction of the opening, its position on the grid, and the height of the wall and the way it is
represented, and checks that the rule does nothing extra in straight channels, valleys and on a uniform slope.

With `f_opening_dynamic = 4`, the discharge coefficient is 0.96 to 1.06 times the fine-grid solution in twelve
combinations of openings of 1 to 8 cells and walls 1 to 8 cells thick. With the default 3, it is 1.07 to 1.75 times,
and the excess is larger for narrower openings and thinner walls. For openings in oblique walls, the value with 4 depends
on where the same shape falls on the grid: it scatters from 0.93 to 1.16 times, with means over five positions of 1.00
to 1.06 times (1.13 times with 3). For walls at 45° to the grid, 4 has no effect either, and the ratio
stays at 1.17 to 1.23.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: a channel with an opening, the cells around a corner of the opening, an oblique opening, and shapes the corner rule must not touch](figs/setup.webp)

**Figure 1** Setup. (a) One channel of gate. The yellow band is where the upstream total head E is measured. (b)(c) The
cells around a corner of the opening. With 3, the water of cell A in front of the wall takes a short cut across the corner
through the diagonal edge A–B. 4 closes A–B and moves its width to A–Q and Q–B. (d) One channel of oblique. (e) The cells
around its opening. (f) The same shape shifted by 0.9 cells along the axis. × marks the diagonal edges closed by 4 (none
in (e)). (g)(h) Two shapes of plain: a straight channel, and walls sticking out from both banks by one cell.

The grid spacing is Δx = 0.1 m. Five geometries are run with `f_opening_dynamic` = 4 and 3. Within one geometry, the channels
are stacked from north to south, separated by rows outside the domain.

| Geometry | Content | Grid | Compared with |
|---|---|---|---|
| gate | 15 channels with walls along the grid: 12 combinations of the width of the opening and the thickness of the wall, and 3 channels flowing in other directions | 72 × 278 | discharge coefficient |
| oblique | 17 channels turned as a whole with respect to the grid | 56 × 637 | same as above |
| height | 8 channels with a 2-cell opening in a wall 2 cells thick, with different heights of the wall | 20 × 87 | upstream total head |
| vwall | 3 channels of the same shape, with walls enclosed by virtual walls | 20 × 32 | upstream total head |
| plain | 8 shapes the corner rule must not touch | 42 × 173 | depth, velocity and discharge of `f_opening_dynamic = 3` |

In units of the width b of the opening, all channels except those of plain have the same shape: a channel 5b wide,
divided by a wall with an opening of width b in the middle, with 5b in front of the opening and at least 3b behind it (8
cells for narrow openings). The bed is horizontal and frictionless. A constant discharge enters through the column at the
upstream end, flows out of the opening onto a dry bed, and the cells at the downstream end are kept empty. The discharge is
0.9 times the critical-flow discharge ($`q_c b`$ below) for a total head of 0.4 m.

- **gate**: openings of 1, 2, 3, 5 and 8 cells in walls that are one cell thick or as thick as the width of the opening; the
  one-cell opening also in walls 2, 3 and 5 cells thick. The flow is to the east; the remaining three channels are the same
  shapes flowing to the west, south and north. The walls are cells outside the domain.
- **oblique**: angles of 18.4°, 26.6° and 36.9° between the axis of the channel and the rows of the grid (openings of 3.2, 4.5
  and 5.0 cells), and 45° (2.8 and 5.7 cells). The walls are as thick as the opening is wide. Except at 45°, the same shape is
  placed at five positions, shifted little by little on the grid. The dimensions stay the same; only the pattern of cells at
  the corners of the wall changes. The directions of the axes are ratios of integers (3:1, 2:1, 4:3, 1:1), so that the widths
  of the walls, openings and channels with their stepped edges, counted in cells, equal the intended dimensions.
- **height**: the wall is made of high cells, 0.2, 0.4, 0.6, 0.8, 0.95, 1.1 and 1.5 times 0.4 m high (the total head that sets
  the discharge). In the last channel, the wall is made of cells outside the domain.
- **vwall**: the wall is made of dry cells enclosed by virtual walls 5 m high ([channel models](../../../docs/en/users_guide/channel_models.md)
  §1). The ground of these cells is level with the bed of the channel. The virtual walls are the levees around channel cells in the first
  channel, the ridges of paddy plots in the second, and seawalls facing seaside cells in the third.
- **plain**: five straight channels (axes at 0°, 18.4°, 26.6°, 36.9° and 45°; the banks are cells outside the domain or cells 1 m
  higher), a V-shaped valley (axis at 26.6°), a uniform slope oblique to the grid, and walls one cell thick sticking out from
  both banks by one cell. The Manning coefficient is 0.01. The first six have beds with slopes of 0.01 to 0.05 and are fed with
  the discharge of uniform flow 0.1 m deep. On the uniform slope (0.03), water 0.1 m deep at the start runs off. The walls
  sticking out stand on a horizontal bed, and their discharge is set in the same way as in gate.

The time step is 0.02 s (0.0125 s for oblique and plain), and gate runs for 36 s, oblique for 28 s, height and vwall for
32 s and plain for 16 s. height and vwall use the four-stage recomputation, `f_adaptive_runge = 1`, to keep the bore at
the start of the flow stable with this time step. All other settings are defaults. `make_gateflow.py` makes the input
(`data_<geometry>/`).

## Theory

**Discharge coefficient.** Shallow water flow with a total head E above the bed cannot carry more than the following discharge
per unit width, whatever its depth (critical flow)[^chow59].

```math
q_c(E) = \sqrt{\tfrac{8}{27}}\,\sqrt{g}\,E^{3/2}
```

The discharge coefficient C is the discharge Q through the opening divided by the critical-flow discharge for the total head
in front of the opening (3b to 4b upstream of the wall). h is the mean depth of the cross-section.

```math
C = \frac{Q}{b\,q_c(E)},
\qquad
E = h + \frac{V^2}{2g},
\qquad
V = \frac{Q}{5b\,h}
```

C = 1 if nothing is lost and the water fills the whole width of the opening. In reality, water that came along the wall
cannot turn sharply at the corner of the opening and flows away from the corner. The flow in the opening contracts to less
than the width of the opening, so C is smaller than 1.

**What the results are compared with.** There is no closed formula for this contraction, so the results are compared with the
shallow water solution of the same shape on a fine grid. `fv2d.f90` is a finite-volume program written separately from
ENCflow (HLLC fluxes at the faces[^toro01], limited linear distributions in the cells[^vanleer79], two-stage Runge–Kutta time
integration). Its depths of a one-dimensional dam break on a wet bed agree with the exact solution[^stoker57] to 0.09 % of the
upstream depth on average. On a horizontal frictionless bed, C depends only on the ratio of the thickness of the wall to b,
not on the actual width. `fv_ref.csv` holds the values solved with 8, 16 and 32 cells across the opening; the 32-cell values,
interpolated in the ratio, are used for the comparison.

| Wall thickness ÷ b | 8 cells | 16 cells | 32 cells |
|---:|---:|---:|---:|
| 0.125 | 0.863 | 0.853 | 0.846 |
| 0.25 | 0.865 | 0.853 | 0.846 |
| 0.5 | 0.859 | 0.860 | 0.846 |
| 1 | 0.853 | 0.849 | 0.833 |
| 5 | 0.853 | 0.849 | 0.833 |

C falls slightly as the grid is refined (by 1.5 to 2.3 % from 8 to 32 cells).
The shape with a ratio of 1 was also solved with 64 cells: 0.824, 1.1 % below the value with 32 cells.

**The edge that cuts the corner.** On the ENC grid, cell A in front of the wall and cell B in the opening are joined by a
diagonal edge (Figure 1(b)). Water that came along the wall to A takes a short cut through this edge and enters the opening
without the loss of turning. The width of this edge is about 0.4 cells whatever the width of the opening, so the excess of the
discharge is larger for narrower openings. `f_opening_dynamic = 4` closes this edge, moves its width to A–Q and Q–B, and counts
the water turning the corner as water without momentum along the opening. The steps of a straight bank drawn on the grid have
diagonal edges of the same form, but those are the true flow path along the bank and must not be closed. plain checks this
distinction.

## Pass criteria

`Check_gateflow.py` judges the results of `f_opening_dynamic = 4` on the following items and prints the same quantities for
`= 3` beside them. E is the mean of the last four outputs, 4 s apart.

**1. Steadiness.** Variation of E over the last four outputs in the channels of gate, oblique, height and vwall.

```math
\frac{\max E - \min E}{\overline{E}} \le 0.02
```

**2. Openings along the grid.** C of the twelve combinations of gate.

```math
\left\lvert C/C_{\mathrm{ref}} - 1 \right\rvert \le 0.08
```

**3. Direction of the flow.** C of the channels flowing to the west, south and north agrees with C of the channel of the same
shape flowing to the east.

```math
\left\lvert C/C_{\mathrm{east}} - 1 \right\rvert \le 10^{-4}
```

**4. Oblique openings.** At each of 18.4°, 26.6° and 36.9°, the mean of C over the five positions is close to C_ref; at no
position is C too small, or larger than C with `f_opening_dynamic = 3` ($`C_3`$).

```math
\left\lvert \overline{C/C_{\mathrm{ref}}} - 1 \right\rvert \le 0.08,
\qquad
0.88 \le C/C_{\mathrm{ref}} \le C_3/C_{\mathrm{ref}} + 0.02
```

**5. Height of the wall.** For walls low enough to be overtopped (0.2 to 0.95 times), E is larger with the next higher wall. For
walls that are not overtopped (1.1 and 1.5 times), E is close to that of the wall of cells outside the domain.

```math
\left\lvert E/E_{\mathrm{mask}} - 1 \right\rvert \le 0.03
```

**6. Shapes the rule must not touch.** The depth, velocity and discharge of the eight shapes of plain are identical to those of
`f_opening_dynamic = 3` in all outputs (the same float32). The check would mean nothing without a flow, so the largest velocity
must also be at least 1 m/s in every shape.

**7. Virtual walls.** E of the three channels of vwall agrees with E of the same shape with a wall of high ground (1.5 times in
height). The same is judged for `= 3`.

```math
\left\lvert E/E_{\mathrm{high}} - 1 \right\rvert \le 10^{-6}
```

**8. Record of the default 3.** To confirm that the test can tell the difference, $`C/C_{\mathrm{ref}} \ge 1.4`$ with `= 3` for
the openings of 1 and 2 cells in a one-cell wall.

The exit code is 0 = all passed, 1 = something failed, 2 = the results to judge cannot be read.

## Results

![Results: discharge coefficient against the width of the opening, coefficients of oblique openings, upstream total head against the height of the wall](figs/result.svg)

**Figure 2** (a) Discharge coefficient of the openings along the grid. The dark band is the fine-grid solution (its range over the
thickness of the wall), the light band the range of item 2. (b) Discharge coefficient of the oblique openings divided by the
fine-grid solution. The dots are the positions on the grid, the bars the means of the five positions. (c) Height of the wall and
upstream total head (2-cell opening, wall 2 cells thick).

C of the openings along the grid, with its ratio to C_ref:

| Width of the opening (cells) | Wall thickness (cells) | C_ref | `f_opening_dynamic = 4` | `= 3` (reference) |
|---:|---:|---:|---|---|
| 1 | 1 | 0.833 | 0.802 (0.96 times) | 1.457 (1.75 times) |
| 1 | 2 | 0.833 | 0.803 (0.96 times) | 0.985 (1.18 times) |
| 1 | 3 | 0.833 | 0.816 (0.98 times) | 0.893 (1.07 times) |
| 1 | 5 | 0.833 | 0.822 (0.99 times) | 0.918 (1.10 times) |
| 2 | 1 | 0.846 | 0.875 (1.03 times) | 1.249 (1.48 times) |
| 2 | 2 | 0.833 | 0.861 (1.03 times) | 1.011 (1.21 times) |
| 3 | 1 | 0.846 | 0.884 (1.05 times) | 1.171 (1.38 times) |
| 3 | 3 | 0.833 | 0.883 (1.06 times) | 0.986 (1.18 times) |
| 5 | 1 | 0.846 | 0.883 (1.04 times) | 1.057 (1.25 times) |
| 5 | 5 | 0.833 | 0.877 (1.05 times) | 0.959 (1.15 times) |
| 8 | 1 | 0.846 | 0.890 (1.05 times) | 0.983 (1.16 times) |
| 8 | 8 | 0.833 | 0.883 (1.06 times) | 0.950 (1.14 times) |

C/C_ref of the oblique openings (five positions except at 45°):

| Angle | Width of the opening (cells) | `f_opening_dynamic = 4` | Mean | `= 3` (reference) | Mean |
|---:|---:|---|---:|---|---:|
| 18.4° | 3.2 | 0.93, 1.08, 1.03, 0.93, 1.04 | 1.00 | 1.13, 1.13, 1.14, 1.15, 1.13 | 1.13 |
| 26.6° | 4.5 | 1.13, 1.05, 1.03, 1.02, 0.98 | 1.04 | 1.13, 1.14, 1.12, 1.13, 1.13 | 1.13 |
| 36.9° | 5.0 | 0.99, 1.13, 1.03, 1.16, 1.00 | 1.06 | 1.11, 1.13, 1.11, 1.16, 1.11 | 1.13 |
| 45.0° | 2.8 | 1.23 | 1.23 | 1.23 | 1.23 |
| 45.0° | 5.7 | 1.17 | 1.17 | 1.17 | 1.17 |

| Item | `f_opening_dynamic = 4` | `f_opening_dynamic = 3` (reference) |
|---|---|---|
| 1. Steadiness: variation of E (at most 0.02) | 0.017 | 0.017 |
| 2. Openings along the grid: C/C_ref (0.92 to 1.08) | 0.963 to 1.060 | 1.072 to 1.750 |
| 3. Direction: difference of C (at most 10<sup>−4</sup>) | 6.1 × 10<sup>−9</sup> | 0 |
| 4. Oblique openings: mean C/C_ref (18.4°, 26.6°, 36.9°; 0.92 to 1.08) | 1.002, 1.042, 1.065 | 1.135, 1.131, 1.125 |
| 4. The same at each position (at least 0.88) | 0.927 to 1.165 | 1.108 to 1.165 |
| 5. Height of the wall: E (m) of the five overtopped walls (larger for higher walls) | 0.190, 0.260, 0.324, 0.378, 0.408 | 0.188, 0.254, 0.314, 0.365, 0.371 |
| 5. The same: E of the two walls not overtopped, difference from the wall outside the domain (±3 %) | +1.2 %, +1.2 % | +0.1 %, +0.3 % |
| 6. Shapes the rule must not touch: output of the eight shapes (largest velocity at least 1 m/s) | identical to 3 (largest velocities 1.2 to 5.5 m/s) | — |
| 7. Virtual walls: difference of E from the wall of high ground (levees, ridges, seawalls; at most 10<sup>−6</sup>) | 0, 0, 0 | at most 7 × 10<sup>−16</sup> |
| 8. Record of the default 3: C/C_ref of 1- and 2-cell openings in a one-cell wall (at least 1.4) | — | 1.75, 1.48 |

- **3 passes too much water where the opening is narrow and the wall is thin.** For a one-cell opening, C changes from 1.46 to
  0.99 between walls one and two cells thick. In the fine-grid solution, the thickness of the wall changes C by only 1.6 %.
- **With 4, C hardly depends on the width of the opening or the thickness of the wall** (0.80 to 0.89). For openings of 2 cells or
  more, it is 3 to 6 % above the fine-grid solution.
- **The scatter of the oblique openings comes from how the corners of the wall fall on the grid.** Where a corner becomes a step of
  one cell (Figure 1(e)), it has the same form as one step of a straight bank drawn on the grid, so the corner rule does not act and
  the result is the same as with 3. Where it becomes a step of two cells or more (Figure 1(f)), the rule acts. At the first position
  at 26.6°, all four corners of the opening are of the former kind.
- **For the openings at 45°, 4 gives the same as 3.** Both the flow towards the opening and the flow along the wall pass through
  diagonal edges, and it is the axis edges that cut the corner.
- **The upstream total head changes continuously with the height of the wall.** The less water goes over the wall, the more is
  concentrated in the opening, and the further 3 and 4 are apart. The total head for walls that are not overtopped is higher than for
  the wall of cells outside the domain, by 1.2 % with 4 and 0.1 to 0.3 % with 3.
- **Walls enclosed by virtual walls and walls of high cells give the same results.** The cells beyond a virtual wall count as blocked,
  whatever their water level and ground level ([passage-width adjustment §4.3](../../../docs/en/users_guide/passage_width.md#43-blockage-ratio)).

## Limitations

- **C of an oblique opening from a computation at a single position cannot be relied on.** For the same shape, C differs by up to
  18 % between positions. If the discharge through the opening matters, lay the grid so that the wall runs along its axes, or
  compare with computations at shifted positions.
- **The corner rule does not act on openings at 45° or on walls that stick out from the bank by only one cell.** The walls sticking out
  in plain (2-cell opening) pass the same discharge as with 3.
- The solution compared with is the hydrostatic two-dimensional shallow water solution. In real gates, rounded corners, the curvature
  of the water surface and three-dimensional eddies change the coefficient. A comparison with an experiment is in
  [examples/ea_2d_benchmark/test6](../../../examples/ea_2d_benchmark/test6/en/README.md) (measured C: 0.80).
- C of the solution compared with is itself uncertain by about 2 % because of its grid (table in Theory).
- Only openings with free outflow are tested. For openings submerged by a high downstream water level, the fine-grid solution keeps
  changing with the grid and gives nothing definite to compare with, so they are not included.
- The flow approaches the wall at a right angle in all channels. At a breach of a levee along a river, the fast flow separates at the
  upstream corner, and some excess of the discharge remains with 4
  ([passage-width adjustment §7](../../../docs/en/users_guide/passage_width.md#limits)).
- The corners of virtual walls on which the corner rule acts are only those seen from the sides on which the cells beyond the wall count
  as blocked (the landside of levees, both sides of seawalls and paddy ridges). It does not act on corners seen from the river side of
  levees, or on openings in virtual walls (breaches, gaps in seawalls).
- Combinations with a movable bed, debris flows and waves are not tested.

## How to run

```
make
./Run.sh            # serial (10 configurations; about 4 minutes on one thread)
./Run_MPI.sh 2      # MPI (N ranks, default 2); judged by the same Check_gateflow.py and compared byte by byte with the serial state.dat
python3 Fig.py      # draws Figures 1 and 2 in figs/ (python3 Fig.py en for the English version in en/figs/)
```

There is no comparison with a reference. `Check_gateflow.py` judges against the fine-grid solution (`fv_ref.csv`) and the results of
`f_opening_dynamic = 3`. If `Run.sh` was run first in the same place, `Run_MPI.sh` also compares `save_<configuration>/state.dat` of
the 10 configurations byte by byte with the serial results (`save_<configuration>_serial/`).

| File | Content |
|---|---|
| `make_gateflow.py` | makes the input; holds the constants of the geometry and conditions, shared with `Check_gateflow.py` and `Fig.py` |
| `param_<geometry>_v<value>.txt` | parameters of each configuration (`f_opening_dynamic` = 4 and 3) |
| `Run.sh`, `Run_MPI.sh` | make the input, run the 10 configurations and judge |
| `Check_gateflow.py` | judgement (items 1 to 8) |
| `fv_ref.csv` | C of the fine-grid solution |
| `fv2d.f90`, `make_ref.py` | programs that recompute this solution (not usually needed; about 30 minutes on 4 threads) |
| `Fig.py` | Figures 1 and 2 |

## Related documents

- [Passage-width adjustment](../../../docs/en/users_guide/passage_width.md#corner-rule) — the equations of the corner rule, how to choose the setting, remaining differences
- [Schemes for the advection term](../../../docs/en/users_guide/advection.md) — how the momentum of water turning a corner is counted
- [Shallow water flow computation](../../../docs/en/users_guide/swflow.md#tuning-the-enc-computation-list_enc) — the settings of `&list_enc`
- developer.md §231 (search for the cause and prototypes) and §232 (implementation and this test) (Japanese)
- [test/overfall](../../overfall/en/README.md) (discharge over crests), [test/tjunction](../../tjunction/en/README.md) (right-angle confluence), [examples/ea_2d_benchmark/test6](../../../examples/ea_2d_benchmark/test6/en/README.md) (dam-break experiment with a gate and a building), [examples/levee_breach](../../../examples/levee_breach/en/README.md) (levee breach)

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (specific energy and critical flow)
[^toro01]: Toro, E. F. (2001): *Shock-Capturing Methods for Free-Surface Shallow Flows*. John Wiley & Sons, Chichester. (HLLC fluxes)
[^vanleer79]: van Leer, B. (1979): Towards the ultimate conservative difference scheme V. A second-order sequel to Godunov's method. *J. Comput. Phys.*, 32, 101–136. (MUSCL and the limiter)
[^stoker57]: Stoker, J. J. (1957): *Water Waves*. Interscience, New York. (analytical solution of a dam break on a wet bed)
