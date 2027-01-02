# test/inflowdist — distribution of the segment inflow (by depth and by conveyance)

> English mirror of test/inflowdist/README.md. The Japanese file is the master copy.

[日本語](../README.md)

The segment inflow (`&list_bound_inflow`), which puts a discharge into a section of a river, gives more water to deeper places with
`inflow_dist = 1` and `2`. This test checks that the distribution has three properties.

- **It does not make the surface sway.** Even when the surface at the inflow is tilted across the river, the same amount of water
  enters on both sides, and a sway dies away.
- **It is not drawn to water at other levels.** Hardly any of the river water enters a puddle on high land, or the shallow water on
  low land behind a levee, when these lie in the same segment.
- **It suits the section of a compound river.** At the inflow of a river with a main channel and a flood plain, the main channel takes
  the share of the water that follows from the depths.

In this run all of checks 1–3 pass. A surface tilted by 10 mm at the start settles to 0.01 mm or less in rivers 4 and 8 cells wide,
and to 0.55 mm in a river 16 cells wide. The shares agree within 0.001 with the formula of the distribution evaluated separately. In a
compound river with a slope of 1/10000, the level differs by 5 mm across the inflow section (118 mm with a uniform distribution). In a
fast river with a slope of 1/1000, a little of the uniform distribution blends in and a difference of 57 mm remains (373 mm with a
uniform distribution; [Limitations](#limitations)).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of the river and five cross-sections of the inflow segment](figs/setup.svg)

**Figure 1** Setup. (a) Plan of the rivers `sw` and `cs` (sketch). (b)–(f) Cross-sections of the inflow segment. The dashed line is
the mean level of the segment, and the orange lines are the depths used for the weights ([Theory](#theory)).

| Item | `sw` (sway) | `sh` (shares) | `cs` (compound river) |
|---|---|---|---|
| River | Straight rivers: 4, 8 and 16 cells × 4 m (depth 3 m, 0.55 m/s) and 2 cells × 60 m (4 m, 0.52 m/s) | Only the inflow segment (table below) | Main channel of 4 cells (3 m) and flood plain of 8 cells (0.5 m), Δx = 10 m |
| Slope | That of uniform flow (flat for the river of 2 cells) | Flat | s: 1/10000, f: 1/1000 |
| Length | 60 cells (24 for the river of 2 cells) | 2 cells | 40 cells |
| Downstream end | Sea at a given level | Wall | Sea at a given level |
| Start | Surface tilted by 10 mm across the river | The levels of each layout, at rest | Depth of uniform flow, at rest |
| Time | 30 min, Δt = 0.25 s (12 hours, 6 s for the river of 2 cells) | 0.05 s, Δt = 0.01 s (0.005 s, 0.001 s for f) | 50 min, Δt = 0.5 s |

`sh` has six layouts.

| Layout | First group | Second group | What it shows |
|---|---|---|---|
| a | Main channel, 4 cells, 3 m deep | Flood plain, 8 cells, 0.5 m (connected) | With a level surface, the water is shared by a power of the depth |
| b | River, 10 cells, 5 m | Low land, 10 cells, 0.3 m (level 2.7 m below the river) | Not too much enters the low land |
| c | River, 10 cells, 3 m | High land, 90 cells, 5 cm (level 5 m above the river) | Nothing enters the puddle |
| d | Left half of the river, 4 cells | Right half, 4 cells (surface tilted by ±5 cm across the river) | Same on both sides in spite of the tilt |
| e | River, 5 cells, 3 m | Another river, 5 cells, 3 m (level 1 m lower) | Record of a use that is not recommended |
| f | Main channel, 4 cells, 3 m deep | Flood plain, 8 cells, 0.5 m (the same section as a) | 6.4 times the discharge of a. In fast flow, the uniform distribution blends in |

The last digit of the case name is `inflow_dist` (2: by conveyance, 1: by depth, 0: uniform). The inflow segment runs north to south,
so in parallel runs the band boundaries cut the segment.

## Theory

**The weighting formula.** The total discharge $`Q`$ is shared among the cells of the segment by a power of the depth $`d_m`$. The
exponent $`p`$ is 1 for the distribution by depth and 5/3 for that by conveyance (in the Manning formula, the discharge per unit width
of a section with the same slope and roughness is proportional to the depth to the power 5/3).

```math
q_m = \alpha\,\frac{Q\,d_m^{\,p}}{\sum_k b_k\,d_k^{\,p}} + (1 - \alpha)\,\frac{Q}{\sum_k b_k}
```

$`q_m`$ is the discharge per unit width that enters cell $`m`$, $`b_m`$ the passage width of its inflow face, and $`\alpha`$ the share
of the weighted distribution in the blend with the uniform one (below). The depth $`d_m`$ of the weight is not the water depth
$`h_m`$ of the cell itself but is measured from the mean level of the segment, $`\eta_s`$, down to the bed level $`z_m`$ of the cell
(original to ENCflow).

```math
\eta_s = \frac{\sum_m b_m h_m^{\,p}\,(z_m + h_m)}{\sum_m b_m h_m^{\,p}},
\qquad
d_m = \min\!\bigl(\max(\eta_s - z_m,\ 0),\ 1.5\,h_m\bigr)
```

With a level surface, $`d_m = h_m`$. The mean is weighted by the conveyance, so it is not drawn to the level of a wide and shallow
puddle. The cap $`1.5\,h_m`$ keeps the river water from entering low land, whose depth measured from the river level would be large.

**How a sway grows.** If the weights were set by the water depth $`h_m`$ of the cell, a cell whose surface is higher by $`\eta`$ would
receive $`\delta q = p\,q\,\eta/h`$ more water than the average. The excess always enters on the side where the surface is higher, so
it pushes a wave that travels back and forth across the river on both ways. The period of the sway in a river of width $`B`$ and depth
$`h`$ is $`2B/\sqrt{gh}`$, and in slow rivers, where friction is weak, the push wins and the sway grows. When the depth is measured
from the mean level, $`\eta`$ does not enter the distribution and there is no push.

**The blend with the uniform distribution.** To keep the discharge from concentrating in thin water and disturbing the computation,
the share is set by the Froude number $`F`$ of the flow that would enter the deepest cell with the weights alone (original to
ENCflow).

```math
\alpha = \min\bigl(1,\ \max(0,\ 2\,(1 - F))\bigr),
\qquad
F = \frac{q_c}{h_{\max}\sqrt{g\,h_{\max}}}
```

$`q_c`$ is the discharge into that cell divided by the width of the cell, and $`h_{\max}`$ is the largest water depth in the segment.
For $`F \le 0.5`$ the water is shared by the weights alone; above that the uniform distribution blends in, and in supercritical flow
($`F \ge 1`$) the distribution is uniform. On the ENC grid, three edges share one side of a cell, and in a square cell the passage
width of the inflow face is 0.41 times the width of the cell, so the discharge per unit width of the face $`q_m`$ is 2.4 times
$`q_c`$.

**Closed faces.** The cell at each end of the segment touches a row outside the computed area on one side, so its inflow face is
closed. The share of layout a is therefore the ratio of the powers of the depth for 3 cells of the main channel and 7 of the flood
plain.

## Pass criteria

`Run.sh` passes when all of the following hold.

**1. Sway** (`sw`). The standard deviation of the level difference $`\eta_L - \eta_R`$ between the cells at the left and right ends of
the inflow, over the last quarter of the run, satisfies

```math
\sigma(\eta_L - \eta_R) \le 1\ \mathrm{mm}
```

**2. Shares** (`sh`). For each group of cells $`g`$, the share $`S_g`$ measured from the increase of the water volume agrees with the
value $`S_g^{\mathrm{f}}`$ of the formula above, evaluated separately ($`\alpha`$ is between 0.1 and 0.9 in f and 1 in the others).

```math
\max_g \lvert S_g - S_g^{\mathrm{f}}\rvert \le 0.002
```

In addition, the low land of b takes 0.02 or less (by conveyance), the puddle of c 0.001 or less, and each half of d 0.5 ± 0.001.

**3. Compound river** (`cs_s_2`, `cs_f_2`). In the column of the inflow, the share $`S_{\mathrm{main}}`$ of the flow in the main channel
agrees with that of the formula, evaluated from the depths and bed levels at the end of the run. In the slow river `cs_s_2`, the level
difference across the section is small as well.

```math
\lvert S_{\mathrm{main}} - S_{\mathrm{main}}^{\mathrm{f}}\rvert \le 0.01,
\qquad
\max_m \eta_m - \min_m \eta_m \le 10\ \mathrm{mm}
```

The values of the other four `cs` cases (modes 1 and 0) are only listed.

`Run_MPI.sh N` makes the same checks on N ranks (2 by default, up to 4; up to 3 for the river of 2 cells), and confirms that the fields of `sw_4_2`, `sh_f_2` and
`cs_f_2` are byte-identical between N ranks and 1 rank of the same executable.

## Results

![Results: decay of the sway, shares of the inflow and surface of the compound river](figs/result.svg)

**Figure 2** (a) Largest level difference between the banks at the inflow in each minute. (b) Share that entered the second group.
(c) Surface in the inflow column of the slow river `cs_s` (difference from the level of uniform flow). (d) Level difference between
the main channel and the flood plain against the distance from the inflow.

### Sway

| River | `inflow_dist` | Standard deviation at the inflow (last quarter) | Half way down the river |
|---|---:|---:|---:|
| 4 cells × 4 m | 2, 1 | 0.00 mm | 0.00 mm |
| 8 cells × 4 m | 2 | 0.01 mm | 0.01 mm |
| 16 cells × 4 m | 2 | 0.55 mm | 0.44 mm |
| 2 cells × 60 m | 2, 1 | 0.00 mm | 0.00 mm |

The wider the river, the more slowly the sway dies away (Figure 2a).

### Shares of the inflow

Share that entered the second group (%).

| Layout | By conveyance: run | Formula | By depth: run | Formula |
|---|---:|---:|---:|---:|
| a flood plain | 10.62 | 10.54 | 28.07 | 28.00 |
| b low land behind the levee | 1.79 | 1.79 | 8.50 | 8.50 |
| c puddle on high land | 0.00 | 0.00 | 0.00 | 0.00 |
| d right half | 49.97 | 50.00 | 49.97 | 50.00 |
| e another river | 63.65 | 63.66 | 58.32 | 58.33 |
| f flood plain (fast flow) | 34.71 | 34.80 | 33.56 | 33.59 |

The section of f is that of a, but the flow is fast, so the uniform distribution blends in ($`F`$ = 0.70 and $`\alpha`$ = 0.59; 0.57 and
0.87 in the distribution by depth), and the share of the flood plain is larger.

### Compound river

| River | `inflow_dist` | Share of the main channel (inflow) | Level difference across the section (inflow) | Level of main channel − flood plain: inflow, 20 m, 100 m, 300 m |
|---|---:|---:|---:|---|
| Slow (1/10000) | 2 | 89.8 % (formula 89.5 %) | 5 mm | −4, −4, −4, −4 mm |
| | 1 | 72.6 % | 25 mm | −21, −14, −6, −4 mm |
| | 0 | 36.0 % | 118 mm | −99, −65, −15, −4 mm |
| Fast (1/1000) | 2 | 85.9 % (formula 85.9 %) | 57 mm | −47, −41, −33, −35 mm |
| | 1 | 73.4 % | 131 mm | −110, −76, −43, −35 mm |
| | 0 | 39.8 % | 373 mm | −326, −228, −86, −38 mm |

When the distribution does not suit the section, too much water enters the flood plain and its level is high until the water has
moved to the main channel. In the slow river, the effect of the uniform distribution falls to 15 mm after 100 m (about the width of
the river) and is gone after 300 m. In the fast river, the effect of the uniform distribution is nearly gone after 300 m, but in every
mode the level of the flood plain stays about 35 mm above that of the main channel all the way down. At the end of the run
$`\alpha`$ = 0.945, so 5.5 % of the uniform distribution is blended in at the inflow even in mode 2.

## Limitations

- **In fast rivers, the uniform distribution blends into `inflow_dist = 1` and `2`.** It starts when the Froude number of the inflow
  $`F`$ exceeds 0.5, and in supercritical flow the distribution is uniform. The Froude number of the main channel in `cs_f` is 0.40, but
  the flow at the inflow is faster because the end cells are closed, and $`F`$ is 0.53. Keep the inflow segment several river widths
  away from the area of interest.
- **Do not put two rivers with different levels into one segment.** In e, two rivers of the same shape take 36 % and 64 %, not half
  each. Use one segment per river.
- Place the segment along a line of equal level (nearly at right angles to the flow). In a segment that is long in the direction of
  the river, the level difference between its upstream and downstream ends shows up in the distribution.
- The distribution by conveyance assumes that the roughness and the slope are the same over the section. When the flood plain is
  rougher than the main channel, too much water enters the flood plain.
- The share of the main channel in `cs_s_2` is 1 % smaller than that of uniform flow over the whole section (90.8 %), because the
  faces of the end cells are closed.

## How to run

```sh
./Run.sh              # serial: 24 runs and the checks (about 1 minute)
./Run_MPI.sh 4        # 4 ranks
python3 Fig.py        # figures (after Run.sh; python3 Fig.py en for the English ones)
```

There is no reference.

## Related documents

- [Boundary conditions](../../../docs/en/users_guide/boundary.md) — the segment inflow and `inflow_dist`
- [Hydraulic formulas of structures and boundaries](../../../docs/en/users_guide/hydraulics.md) §5 — boundary faces and the segment
  inflow
- [test/inflowadv](../../inflowadv/en/README.md) and [test/fluvroute](../../fluvroute/en/README.md) — tests that use the distribution
  by conveyance
- developer.md [§283](../../../docs/developer/283.md) (Japanese)
