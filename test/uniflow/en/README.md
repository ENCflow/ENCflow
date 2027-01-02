# test/uniflow — Uniform flow in a straight channel and along virtual walls

> English mirror of test/uniflow/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A constant discharge runs down a straight channel between dry high ground, and the uniform-flow depth and velocity
are compared with the Manning formula. The channel is simply cut into the ground, with neither a channel mask
(`fn_rw`) nor a channel width, and the test checks the conveyance of the rows next to the banks. The conveyance of
the rows next to virtual walls (river levees, paddy ridges and seawalls) is checked too, with a uniform flow down a
slope divided by walls.

With the default reassignment (`f_opening_dynamic = 3`) and with reassignment on all edges (2), the depth and
velocity of every row match Manning within 0.1 %, for channels 1 and 5 cells wide. Without reassignment (0), the
depth of the 1-cell channel is 1.30 times too deep, and in the 5-cell channel the bank rows flow at 0.80 times the
velocity of the inner rows. The flow along virtual walls matches the uniform-flow solution within 0.011 % in every
row on both sides of the three kinds of wall, and does not change by a single digit whether or not there is water
beyond the wall. The mechanism is explained in the chapter
[Passage-width adjustment](../../../docs/en/users_guide/passage_width.md).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, cross-section and the 8 edges of a cell](figs/setup.webp)

**Figure 1** Setup. (a) Plan. A channel 1000 m long runs between dry ground 2 m above its bed. The
discharge enters at the west end and leaves freely at the east end. (b) Cross-section. The water depth is the
Manning uniform-flow depth $`h_n`$. (c) The 8 edges of one cell. Edges toward dry high ground carry no flow.

| Item | Value |
|---|---|
| Domain | 1000 m × 20 m (1000 × 20 cells, Δx = Δy = 1 m) |
| Channel | W = 1 and 5 cells wide, in the middle rows of the domain |
| Bed slope S | 0.002 (higher in the west); 0.05 in the supercritical configuration |
| Roughness n | 0.03 |
| Banks | dry ground 2 m above the channel bed |
| Discharge | segment inflow Q = qW at the west end; unit discharge q = 0.4695 m²/s |
| Downstream end | free outflow on the east edge |
| Initial depth | Manning uniform-flow depth along the whole channel |
| Run time | 3600 s (1200 s in the supercritical configuration); judged on the last output |
| Measurement window | x = 400–700 m (avoids most of the drawdown near the outlet) |

There are 7 channel configurations. `f_opening_dynamic` selects how blocked passage widths are reassigned. The six with
the slope 0.002 use the four-stage recomputation, `f_adaptive_runge = 1`, to keep the bore at the start of the flow
stable with the time step of 0.2 s.

| Configuration | Width W | Slope S | `f_opening_dynamic` | Items judged |
|---|---|---|---|---|
| w1_off, w5_off | 1, 5 | 0.002 | 0 (no reassignment) | 1, 2, 4 |
| w1_on, w5_on | 1, 5 | 0.002 | 2 (all edges) | 1, 2, 3 |
| w1_on3, w5_on3 | 1, 5 | 0.002 | 3 (default) | 1, 2, 6 |
| w1_sc | 1 | 0.05 (supercritical) | 2 | 1, 2, 5 |

![Setup: plan and cross-section of 7 strips divided by virtual walls](figs/setup_wall.svg)

**Figure 2** The configurations with virtual walls. (a) Plan. Walls stand on the borders of 7 strips that run from
west to east. (b) Cross-section. Ground, depth and roughness differ from strip to strip. The river strip has river
levees on both sides, the paddy plot has ridges along its border, and the sea-side strip has seawalls on both sides.
All of them are too high to be overtopped.

| Item | Value |
|---|---|
| Domain | 1200 m × 310 m (120 × 31 cells, Δx = Δy = 10 m) |
| Slope | 0.01 (higher in the west), the same in every strip |
| Strips (from the north) | land 3 rows, river 5, land 5, paddy plot 5, land 5, sea side 5, land 3; depth 0.5–2.0 m, roughness 0.05–0.08 |
| Initial state | constant depth in each strip, at rest |
| Edges | east: free outflow; the others are closed |
| Run time | 100 s (Δt = 0.5 s); judged on the last output |
| Measurement window | x = 700–850 m (out of reach of the upstream and downstream ends up to 100 s) |

There are 4 wall configurations, all with the default `f_opening_dynamic` = 3.

| Configuration | Strips that hold water | `f_wall_length` | Items judged |
|---|---|---|---|
| wall | all | 1 (default) | 7, 8 |
| wall_land | land only | 1 | 8 |
| wall_in | river, paddy plot and sea side only | 1 | 8 |
| wall_off | all | 0 (former treatment) | 9 |

## Theory

**Uniform-flow balance.** When the flow is steady and uniform in x, only the downslope component of gravity and the
bed friction remain in the momentum equation. The balance per unit area gives the Manning uniform-flow velocity and
discharge[^chow59].

```math
g\,h\,S = \frac{g\,n^2\,V^2}{h^{1/3}}
\quad\Longrightarrow\quad
V_n = \frac{1}{n}\,h_n^{2/3}\,S^{1/2},
\qquad
q = V_n\,h_n = \frac{1}{n}\,h_n^{5/3}\,S^{1/2}
```

In this test $`h_n = 0.500`$ m and $`V_n = 0.939`$ m/s. The depth takes the place of the hydraulic radius because
friction in the two-dimensional shallow water equations acts on the bed only; there is no side-wall friction.
The horizontal diffusion term (`f_diffusion_term`) is off by default, so rows exchange no momentum either.
A correct discretisation therefore gives the same $`h_n`$ and $`V_n`$ in the bank rows and in the inner rows.

If a row conveys only $`c`$ times the Manning value, the depth needed to pass the same discharge grows as follows.

```math
q = c\,\frac{1}{n}\,h^{5/3}\,S^{1/2}
\quad\Longrightarrow\quad
\frac{h}{h_n} = c^{-3/5}
```

**Passage widths of the ENC grid.** The ENC grid splits each side shared with a neighbour into three parts. The
middle $`(1-p_d)`$ goes to the axis edge, and the two ends, $`p_d/2`$ each, go to the diagonal edges that turn
around the corners[^tada26].

```math
L_{\mathrm{axis}} = (1 - p_d)\,\Delta,
\qquad
L_{\mathrm{diag}} = \frac{p_d}{2}\sqrt{2}\,\Delta
```

With the default $`p_d = 2/(2+\sqrt2) \approx 0.586`$, all 8 edges are $`0.414\Delta`$ wide. In the 1-cell channel
the diagonal neighbours are dry banks, so the diagonal edges carry no flow and only $`0.414\Delta`$ of the side is
used (Figure 1 (c), left). In the 5-cell channel the rows next to the banks lose the diagonal share on one side
(Figure 1 (c), right). The deviations that remain without reassignment (1.30 and 0.80) come from the balance of this
discretisation and have no analytic solution. The test records them as known properties.

**Reassignment.** The blocked diagonal share is returned to the axis edge of the same side. $`n_b`$ is the blocked
fraction of the diagonal shares at the two ends of the side (0 to 2).

```math
L_{\mathrm{axis}}' = L_{\mathrm{axis}} + n_b\,\frac{p_d}{2}\,\Delta
```

In the 1-cell channel $`n_b = 2`$ and the axis edge regains the whole side $`\Delta`$. In a bank row of the 5-cell
channel $`n_b = 1`$, and together with the open diagonal on the other side it again spans the whole side. Settings
2 and 3 measure blocking differently (2: how much higher the neighbour's ground is than the cell's own; 3: the rise
above the local plane). The banks here stand 1.5 m above the water surface, so both count them as fully blocked.
This rule is ENCflow's own ([Passage-width adjustment](../../../docs/en/users_guide/passage_width.md) §4).

**Supercritical segment inflow.** The same $`q`$ on a slope of 0.05 gives a supercritical uniform flow with
$`h_n = 0.190`$ m and $`V_n = 2.47`$ m/s[^chow59].

```math
\mathrm{Fr} = \frac{V_n}{\sqrt{g\,h_n}} = 1.80 > 1
```

In supercritical flow no influence travels upstream, so the flow should be uniform from the inflow cell on. A
segment inflow prescribes the discharge through a face, and the face velocity is that discharge divided by the face
depth. To keep the velocity finite when water enters a dry bed, the face depth has a floor: the smaller of the
critical depth and the uniform-flow depth, which here is the uniform-flow depth. If the floor exceeded the flow depth,
the inflow cell would flow slower than the uniform flow (formula in
[Hydraulics of structures and boundaries](../../../docs/en/users_guide/hydraulics.md) §5; the floor is ENCflow's own
simplification).

**Uniform flow along a virtual wall.** A wall passes no water and has no friction on its face, so the flow along it
should be the same in the rows next to the wall as in the inner rows. When water of constant depth starts from rest on
a slope and stays uniform along the flow, the depth does not change, and the velocity approaches the Manning
uniform-flow velocity $`V_n`$ as follows (the integral of the balance between gravity and bed friction).

```math
\frac{du}{dt} = g\,S\left(1 - \frac{u^2}{V_n^2}\right)
\quad\Longrightarrow\quad
u(t) = V_n\tanh\frac{g\,S\,t}{V_n}
```

At 100 s, when the flow is judged, $`u/V_n`$ is at least 0.9997, so the flow is almost uniform. The diagonal edges
toward the other side of a wall carry no flow, just like the edges toward dry banks. For the rows next to a wall to
receive this diagonal share on their axis edges, blocking has to be judged from the wall itself, not from the water or
the ground beyond it.

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$, $`V`$ | depth, and velocity along the flow | m, m/s |
| $`h_n`$, $`V_n`$ | Manning uniform-flow depth and velocity | m, m/s |
| $`q`$ | unit discharge (0.4695) | m²/s |
| $`S`$ | bed slope | — |
| $`n`$ | Manning roughness coefficient (0.03) | s/m^(1/3) |
| $`g`$ | gravitational acceleration (9.8) | m/s² |
| $`c`$ | conveyance relative to Manning | — |
| $`\Delta`$ | grid spacing (1) | m |
| $`p_d`$ | share of a side given to the diagonal edges (`p_diagratio`) | — |
| $`L_{\mathrm{axis}}`$, $`L_{\mathrm{diag}}`$ | passage widths of the axis and diagonal edges | m |
| $`n_b`$ | blocked fraction of the diagonal shares at the two ends of a side (0 to 2) | — |
| Fr | Froude number | — |
| $`u`$, $`t`$ | velocity of the uniform flow that starts from rest, and time since the start | m/s, s |

## Pass criteria

`Check_uniflow.py` averages the depth $`h_{i,j}`$ and velocity $`V_{i,j}`$ of the last output over the 300 columns
of the measurement window, giving $`\bar h_j`$ and $`\bar V_j`$ for each channel row $`j`$. Each item is judged by
the inequalities below.

**1. The water-surface slope matches the bed slope** (all configurations). $`\bar\eta`$ is the row-averaged water
level of the first and last columns of the window. Backwater inside the window would pull the surface slope away
from the bed slope, so this confirms that the flow is uniform.

```math
\left|\frac{S_w}{S} - 1\right| < 0.02,
\qquad
S_w = \frac{\bar\eta_{\mathrm{first}} - \bar\eta_{\mathrm{last}}}{299\,\Delta x}
```

**2. The discharge through the section matches the inflow** (all configurations). In steady flow every section
carries the inflow.

```math
\left|\frac{\sum_j \bar V_j\,\bar h_j\,\Delta y}{q\,W\,\Delta y} - 1\right| < 10^{-3}
```

**3. Reassignment 2 matches Manning** (w1_on, w5_on). The 0.5 % tolerance is an order of magnitude below the
deviations without reassignment (4–30 %).

```math
\max_j \left|\frac{\bar h_j}{h_n} - 1\right| < 0.005,
\qquad
\max_j \left|\frac{\bar V_j}{V_n} - 1\right| < 0.005
```

**4. The known properties without reassignment are still there** (w1_off, w5_off). For W = 1 the row-mean depth is
checked; for W = 5 the velocity ratio of the bank row to the middle row. These are loose bounds that notice when the
deviations shrink without reassignment.

```math
\frac{\bar h}{h_n} > 1.2 \quad (W = 1),
\qquad
\frac{\bar V_{\mathrm{bank}}}{\bar V_{\mathrm{mid}}} < 0.9 \quad (W = 5)
```

**5. The supercritical inflow cell is already uniform** (w1_sc; items 1 and 2 are judged too).
$`h_{\mathrm{in}}`$ and $`V_{\mathrm{in}}`$ are the values in the inflow cell (the westernmost column).

```math
\left|\frac{h_{\mathrm{in}}}{\bar h} - 1\right| < 0.01,
\qquad
\left|\frac{V_{\mathrm{in}}}{\bar V} - 1\right| < 0.01
```

**6. The default reassignment 3 also matches Manning** (w1_on3, w5_on3; items 1 and 2 are judged too). The
inequalities are those of item 3.

**7. The flow along virtual walls matches the uniform-flow solution** (wall). The depth $`\bar h_j`$ and the unit
discharge $`\bar q_j`$, averaged over the 15 columns of the window, are compared with the initial depth $`h_0`$ of
the strip and with $`u(t)\,h_0`$, using $`u(t)`$ of the Theory section. The north–south unit discharge $`q_y`$ is the
maximum over all cells of the window. All 31 rows of the 7 strips must satisfy the inequalities.

```math
\max_j\left|\frac{\bar h_j}{h_0} - 1\right| < 10^{-3},
\qquad
\max_j\left|\frac{\bar q_j}{u(t)\,h_0} - 1\right| < 10^{-3},
\qquad
\max\frac{\left|q_y\right|}{u(t)\,h_0} < 10^{-3}
```

**8. The flow is the same with and without water beyond the wall** (wall against wall_land and wall_in). The depth and
both components of the unit discharge must agree in every cell and every digit (single-precision output): land cells
between wall and wall_land, and river, paddy and sea-side cells between wall and wall_in. The number of cells that
differ must be 0.

**9. The known property of the former treatment is still there** (wall_off). With `f_wall_length = 0`, the diagonal
share is not returned to the rows next to a wall (except on the river side of a levee and on both sides of a seawall).
This is a loose bound on the 2 land rows next to the levees and the 2 land rows next to the ridges.

```math
\max_j\frac{\bar q_j}{u(t)\,h_0} < 0.9
```

## Results

![Results: long profile, cross-section and deviation from Manning](figs/result.webp)

**Figure 3** The last output. (a) Long profile of the depth in the 1-cell channel, divided by the
Manning depth. (b) Velocity of each row of the 5-cell channel divided by the Manning velocity (mean over the
window). The grey band is the tolerance. (c) The largest deviation over the rows for each configuration (log scale).
The dashed line is the tolerance of items 3 and 6. The points of setting 0 lie outside it and are judged by the
separate condition of item 4.

| Configuration | Surface slope / S | Section discharge / Q | Depth / h_n | Velocity / V_n | Result |
|---|---:|---:|---|---|---|
| w1_off | 1.003 | 1.00000 | 1.302 | 0.768 | pass (item 4) |
| w1_on | 1.001 | 1.00001 | 1.000 | 1.000 | pass |
| w1_on3 | 1.001 | 1.00001 | 1.000 | 1.000 | pass |
| w5_off | 1.001 | 1.00002 | 1.041 (all rows) | bank 0.836, inner 1.043 | pass (item 4) |
| w5_on | 1.001 | 1.00000 | 0.999 | 1.000–1.001 | pass |
| w5_on3 | 1.001 | 1.00001 | 1.000 | 1.000 | pass |
| w1_sc | 1.000 | 1.00011 | 1.002 | 0.998 | pass |

- With reassignment 2 or 3, the depth and velocity of every row match Manning within 0.07 % (the largest is the
  velocity of w5_on, 0.0007).
- Without reassignment, the 1-cell channel is 1.30 times too deep. By the formula above, its conveyance is 64 % of
  Manning.
  - In the 5-cell channel the bank rows slow to 0.80 times the inner rows, and the inner rows speed up to 1.04
    times to make up the discharge.
  - In every configuration the section discharge matches the inflow within 0.02 %. The slow flow without
    reassignment is a real shortfall of conveyance, not an artefact of the output velocity.
- In the supercritical configuration, the depth and velocity of the inflow cell match the window means within 1e-4
  (Froude number 1.80).
- In the subcritical configurations the surface drops toward the free outflow at the downstream end
  (Figure 3 (a)). The drop just reaches the downstream end of the window.
  - Inside the window the depth falls by 0.4 mm (0.08 %) with reassignment 2 or 3, and by 2 mm (0.3 %) in the
    deeper w1_off.
  - This is why the surface slope is slightly steeper than the bed slope (1.001 and 1.003 times). It is well within
    the tolerance of 2 %.
  - In the supercritical configuration the outlet has no influence upstream, and the surface stays level with the
    uniform flow down to the outlet.

![Results: unit discharge of each row of the flow along the walls](figs/result_wall.svg)

**Figure 4** Unit discharge of each row in the wall configurations, divided by the uniform-flow solution (mean over the
window).

| Strip, and the wall next to it | Depth / h₀ | Unit discharge / solution (default) | Same, `f_wall_length = 0` |
|---|---|---|---|
| Land (2 rows next to the levees) | 1.0000 | 0.9999 | 0.816, 0.813 |
| Land (2 rows next to the ridges) | 1.0000 | 0.9999 | 0.769, 0.768 |
| Land (2 rows next to the seawalls) | 1.0000 | 0.9999 | 0.998, 1.000 |
| River (5 rows) | 1.0000 | 0.9999 | 1.000 |
| Paddy plot (5 rows) | 1.0000 | 0.9999 | 0.892–0.995 |
| Sea side (5 rows) | 1.0000 | 0.9999 | 1.000 |

- With the default, the unit discharge of every row is 0.99989 times the solution, on either side of the three kinds of
  wall. The remaining 1.1e-4 is the default gravity correction for steep slopes (`f_gravity_correction`; 1e-4 at a
  slope of 0.01); without the correction the difference is 2.1e-6. The north–south discharge is below 1e-3 of the
  solution.
- The water beyond the walls does not change a single digit, neither in the 1930 land cells nor in the 1790 river,
  paddy and sea-side cells.
- With `f_wall_length = 0` the rows next to a wall carry up to 23 % too little. The slow rows exchange water with their
  neighbours, so the shortfall reaches 2 or 3 rows further (Figure 4).

## Limitations

- Side-wall friction is not computed (the 2D shallow water equations have bed friction only). A real channel 1 m
  wide with 0.5 m of water has a hydraulic radius of 0.25 m and conveys about 60 % of the Manning value measured
  with the depth. This test checks the consistency of the discretisation; it does not predict the real conveyance
  of a narrow channel.
- The channel runs along the x axis only. Diagonal channels are covered by [test/bendloss](../../bendloss/en/README.md),
  and V-shaped cross-sections by [test/vchannel](../../vchannel/en/README.md).
- The banks stand well above the water, so the blocked fraction is either 0 or 1. Partial blocking with the water
  near the bank top is not exercised here.
- Only steady uniform flow. The effect of reassignment on unsteady flow such as a bore is checked by
  [test/dambreak](../../dambreak/en/README.md).
- Only the widths of 1 and 5 cells.
- The virtual walls, too, run along the x axis only, and they are not overtopped. The ground within a strip is a plane
  slope. What remains in the depth of the diagonal edges when the ground beyond a wall is uneven is not exercised here
  ([Passage-width adjustment](../../../docs/en/users_guide/passage_width.md) §7). Flow over walls and the ends of walls
  are covered by [test/wallflow](../../wallflow/en/README.md) and [test/stg](../../stg/en/README.md).

## How to run

```
make
./Run.sh            # serial (11 runs, about 6 minutes; the 4 wall runs take a few seconds in all)
./Run_MPI.sh 2      # MPI (N ranks; default 2)
python3 Fig.py      # draws Figures 1–4 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

There is no comparison with a reference. `Check_uniflow.py` judges pass or fail against the analytic solution.

| File | Contents |
|---|---|
| `make_init.py` | generates the ground, the initial depth and the maps of the wall configurations; shares the slope, roughness, discharge, strip and window constants with `Check_uniflow.py` and `Fig.py` |
| `param_w1_off.txt` and others, 7 in all | parameters of the channel configurations |
| `param_wall.txt` and others, 4 in all | parameters of the wall configurations |
| `Run.sh`, `Run_MPI.sh` | generate the inputs, run the 11 configurations, judge |
| `Check_uniflow.py` | the pass criteria (items 1–9) |
| `Fig.py` | Figures 1–4 |
| `result_<configuration>/` | results; the criteria use the third output of H and V for the channel and the last output (`*9998.bil`) for the walls |

## Related documents

- [Passage-width adjustment](../../../docs/en/users_guide/passage_width.md) — passage widths, reassignment and the
  blocked fraction
- [Hydraulics of structures and boundaries](../../../docs/en/users_guide/hydraulics.md) §5 — the face depth of a
  segment inflow
- [Channels explained](../../../docs/en/users_guide/channel_models.md) §1 — virtual walls and `f_wall_length`
- developer.md §84.7 (this test, and the values for widths of 2 and 10 cells), §68.14 and §68.41 (reassignment
  and setting 3), §89.25 (the supercritical segment inflow), §229 (the openings of rows next to virtual walls)
- [test/bendloss](../../bendloss/en/README.md), [test/dambreak](../../dambreak/en/README.md),
  [test/vchannel](../../vchannel/en/README.md), [test/wallflow](../../wallflow/en/README.md)

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Manning uniform flow, and subcritical and supercritical flow by the Froude number)
[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (the original paper of the ENC grid: the eight-neighborhood connected collocated grid and the split of passage widths)
