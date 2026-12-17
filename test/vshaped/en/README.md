# test/vshaped — Rainfall runoff of a V-shaped catchment compared with the kinematic-wave theoretical solution (20 m grid, orientations 0° and 45°)

> English mirror of test/vshaped/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Rain of 10.8 mm/h falls for 90 minutes on a V-shaped catchment in which hillslopes 800 m wide on both sides drain into
a channel 20 m wide, and the discharges at the outlet and at the foot of the hillslope are compared with the
kinematic-wave theoretical solution. Two configurations, with the catchment aligned with the grid axes (0°) and
rotated by 45°, are judged on the discharge error, the peak, the rising time and the water balance. This is the
standard rainfall-runoff problem since Overton & Brakensiek[^ob73] and Di Giammarco et al.[^dg96], and a verification
problem of the original paper of the ENC grid[^tada26] (the two 20 m cases of
[examples/benchmark/v-shaped](../../../examples/benchmark/v-shaped/en/README.md)). The difference between the kinematic
wave and the shallow water equations is explained in
[The shallow water equations and the dynamic, diffusion and kinematic waves](../../../docs/en/users_guide/shallow_water.md).

Both configurations satisfy the five criteria. The NRMSE of the outlet discharge is 0.019 (0°) and 0.020 (45°), and
the time to half the peak is 40 and 37 minutes against the theoretical 39 minutes: the rise lags at one orientation
and leads at the other.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plans at 0° and 45°, cross-section, the outlet at 45°, long profile](figs/setup.webp)

**Figure 1** Setup. (a) Plan at 0°. (b) Plan at 45°. The solid black line is the outlet measuring face (the line of
cells at the downstream end of the catchment, from ridge to ridge), the dashed black line the measuring line at the
foot of the hillslope (the line of left-bank hillslope cells next to the channel), and the dots are the probes P1 (the
channel cell at the outlet) and P2 (on the left-bank hillslope). (c) Cross-section in the middle of the catchment
(s = 500 m). (d) Near the outlet at 45°. The channel is one diagonal line of cells, neighbours touching at corners.
(e) Long profile along the channel. Downstream of the outlet, a reach of the same cross-section 200 m long is followed
by an extension of the channel and sea cells.

| Item | Value |
|---|---|
| Terrain | Hillslopes 2 × 800 m (slope 0.05 toward the channel, no slope along the channel; foot at 29 m, ridge at 69 m), channel 1000 m × 20 m (slope 0.02; 1 m below the hillslope foot at the upstream end, 21 m below at the outlet). Downstream of the catchment (1000 m × 1620 m), a reach of the same cross-section (hillslopes and channel; rain falls on it too) continues for 200 m, followed by an extension of the channel and sea cells |
| Roughness | Hillslope n = 0.015, channel n = 0.15 (`rn.txt`) |
| Boundaries | Outside the catchment and the downstream reach is outside the domain (walls). The sea cells (3 at 0°, 2 at 45°; elevation 0 m, depth fixed at 1 m) absorb the water |
| Initial | Dry (only the sea cells have a depth of 1 m) |
| Rain and time | 10.8 mm/h over the whole domain (the downstream reach too) for 90 minutes. Computation 3 hours, Δt = 2 s. All shallow water settings are defaults |
| Measurement | Discharge through the outlet face and the hillslope foot every minute (used by the criteria). Depths at the two probes (not used). Depth field at the end (used for the balance) |
| Input generation | `make_init.py` (standard library only) evaluates the formulas of the catchment coordinates at cell centres, writes `data_r0/` and `data_r45/`, and checks that the grid and measurement lines of `param_*.txt` agree with the geometry. It is an implementation independent of `make_inputs.py` (NumPy) of the example, with identical output |

| Configuration | Placement | Grid | Catchment cells (area) | Measuring lines and probes |
|---|---|---|---|---|
| `param_r0.txt` | Channel along a grid axis (0°) | 68 × 83 | 4,050 (1.620 km²) | Outlet (51, 82)–(51, 2), foot (2, 41)–(51, 41), P1 (51, 42), P2 (26, 38) (70 m from the channel edge) |
| `param_r45.txt` | Rotated by 45° (the channel is one diagonal line) | 107 × 107 | 4,082 (1.633 km²) | Outlet (38, 94)–(94, 38), foot (32, 31)–(66, 65), P1 (66, 66), P2 (51, 46) (61 m from the channel edge) |

The catchment is continued 200 m downstream to keep the outlet face away from the few cells upstream of the place
where the hillslopes end and the channel is flanked by walls, where the channel depth rises. The rain on that reach
enters the channel downstream of the measuring face and is not counted in the outlet discharge. At 45° the outlet lies
inside the domain, where no edge boundary condition can be used, so sea cells serve as the sink.

## Theory

**Hillslope.** For uniform rain $`i`$ on a hillslope of width $`B`$ and slope $`S_S`$, the kinematic wave with unit
discharge $`q = \alpha h^m`$ reads[^ob73]

```math
\frac{\partial h}{\partial t} + \frac{\partial q}{\partial x} = i,
\qquad
q = \alpha h^{m},\quad \alpha = \frac{\sqrt{S_S}}{n_S},\quad m = \frac{5}{3}
```

The discharge at the foot of the hillslope ($`x = B`$) rises to equilibrium while the rain lasts, and after the rain
($`t > t_r`$) decreases following a closed formula obtained from the depth being conserved along the characteristics.

```math
q(B, t) = \alpha (i t)^{m}\ (t \le t_e),\qquad
q(B, t) = i B\ (t_e < t \le t_r),\qquad
t_e = \left(\frac{B}{\alpha\, i^{m-1}}\right)^{1/m} = 29.4\ \mathrm{min}
```

```math
B - \frac{\alpha h^{m}}{i} = m\,\alpha\, h^{m-1}\,(t - t_r),\qquad q(B, t) = \alpha h^{m}\quad (t > t_r)
```

The equilibrium discharge through the measuring line at the foot (one side, length $`L`$) is $`i B L`$ = 2.40 m³/s.

**Channel.** The kinematic wave with lateral inflow from both hillslopes and the rain on the channel is solved for a
wide channel (hydraulic radius = depth)[^dg96].

```math
\frac{\partial A}{\partial t} + \frac{\partial Q}{\partial s} = q_L,
\qquad
q_L = 2\,q(B, t) + i W,
\qquad
Q = \frac{\sqrt{S_C}}{n_C}\, W h^{5/3}
```

$`dh/dt = q_L/W`$ is integrated numerically along the characteristics $`ds/dt = dQ/dA`$ (`Check_vshaped.py`; time step
1 s, characteristics every 10 s). The channel cells of ENCflow have bed friction only and no bank friction, so the
wide-channel formula with the hydraulic radius equal to the depth is used. The outlet peak does not depend on the
channel formula: it is the equilibrium discharge of the whole catchment.

```math
Q_{peak} = i\,(2 B L + W L) = 4.86\ \mathrm{m^3/s}
```

The theoretical discharge reaches half of the peak at 39 minutes. The kinematic wave is an approximation that replaces
the water-surface slope with the ground slope, not an exact solution of the shallow water equations (which ENCflow solves
as the dynamic wave). The criteria check that the computation does not depart from this approximate solution by more
than the tolerances.

**Catchment area on the grid.** The catchment is assigned by cell centres, so the catchment area on the grid $`A_g`$
differs from 1.62 km² (+0.8 % at 45°). The equilibrium discharge is proportional to the area, so the peak is
compared with $`i A_g`$.

| Symbol | Meaning | Unit |
|---|---|---|
| $`B`$, $`L`$, $`W`$ | Hillslope width (800), channel length (1000), channel width (20) | m |
| $`S_S`$, $`S_C`$ | Hillslope slope (0.05), channel slope (0.02) | — |
| $`n_S`$, $`n_C`$ | Manning roughness coefficients of the hillslope (0.015) and the channel (0.15) | s/m^(1/3) |
| $`i`$, $`t_r`$ | Rainfall intensity (10.8 mm/h) and end of the rain (90 minutes) | m/s, s |
| $`h`$, $`q`$ | Depth and unit discharge | m, m²/s |
| $`A`$, $`Q`$, $`q_L`$ | Channel cross-sectional area, discharge, lateral inflow (per unit length) | m², m³/s, m²/s |
| $`t_e`$ | Time at which the hillslope reaches equilibrium | s |
| $`A_g`$ | Catchment area on the grid (number of catchment cells × Δx²) | m² |

## Pass criteria

`Check_vshaped.py` checks the following five for each of the two configurations and passes if all are satisfied.
$`Q_k`$ is the outlet discharge every minute ($`k = 1, \dots, K`$), and $`Q^{th}`$ the theoretical solution
interpolated to the same times.

```math
\text{(1)}\quad \frac{1}{Q_{peak}}\sqrt{\frac{1}{K}\sum_{k=1}^{K}\left(Q_k - Q^{th}(t_k)\right)^2} \le 0.04
```

```math
\text{(2)}\quad \frac{1}{i B L}\sqrt{\frac{1}{K}\sum_{k=1}^{K}\left(Q_{h,k} - Q_h^{th}(t_k)\right)^2} \le 0.04
```

```math
\text{(3)}\quad \left|\frac{\max_k Q_k}{i A_g} - 1\right| \le 0.01
```

```math
\text{(4)}\quad \left|t_{50} - t_{50}^{th}\right| \le 3\ \mathrm{min}
```

```math
\text{(5)}\quad \left|\frac{V_{out} + V_{end}}{i\, t_r A_g} - 1\right| \le 0.01
```

$`Q_h`$ in (2) is the discharge through the measuring line at the foot of the hillslope. $`t_{50}`$ in (4) is the
first time at which the one-minute discharge reaches $`Q_{peak}/2`$; the theory, with the same rule, gives 39 minutes.
In (5), $`V_{out}`$ is the trapezoidal integral of the outlet discharge and $`V_{end}`$ the water left in the catchment
cells (`catch.txt`) at the end. `Run_MPI.sh N` applies the same criteria and also checks that the measuring-line CSV
files are byte-identical to the serial result (`result_serial/`). There is no reference.

## Results

![Results: discharges at the outlet and the hillslope foot with the theoretical solution, and the five values of the criteria](figs/result.webp)

**Figure 2** (a) Outlet discharge. The grey line is the theoretical solution and the coloured lines the computation.
The vertical band is the tolerance of $`t_{50}`$ (theory ±3 minutes). (b) Discharge at the hillslope foot. (c) The five
values of the criteria. Grey bands are the tolerances.

**Judgement.** Both configurations satisfy all five criteria, and `Check_vshaped.py` prints
`== vshaped: 2 case(s), 0 FAIL ==`: the test passes.

| Criterion | Tolerance | 0° | 45° |
|---|---|---|---|
| (1) NRMSE of the outlet discharge | 0.04 or less | 0.0194 | 0.0201 |
| (2) NRMSE of the hillslope-foot discharge | 0.04 or less | 0.0211 | 0.0245 |
| (3) Peak ÷ $`i A_g`$ | 1 ± 0.01 | 1.0000 (4.860 m³/s) | 1.0000 (4.898 m³/s) |
| (4) $`t_{50}`$ − theoretical 39 min | ±3 min | +1 min (40 min) | −2 min (37 min) |
| (5) Balance | 1 ± 0.01 | 0.9980 | 0.9993 |

**Rise.** The outlet discharge departs most from the theory on the rising limb: at 0° it is 0.41 m³/s (8.5 % of the
theoretical peak) lower at 47 min, and at 45° 0.37 m³/s (7.6 %) higher at 41 min. The lag and the lead are opposite for
the two orientations, and the differences in $`t_{50}`$ (+1 min, −2 min) go the same ways. At the hillslope foot, the
corner where the theory reaches equilibrium ($`t_e`$ = 29.4 min) is rounded, and the difference at 29 min is 0.17 and
0.19 m³/s (7–8 % of equilibrium). For about the first 6 minutes the hillslope does not flow, until its depth reaches the
threshold depth of 1 mm (in the theory it flows from 1 minute).

**Equilibrium.** By the end of the rain at 90 min the outlet discharge reaches the equilibrium set by the catchment area
on the grid (4.860 m³/s at 0°, 4.898 m³/s at 45°). The peak at 45° exceeds the theoretical 4.86 m³/s because there are
0.8 % more catchment cells. The equilibrium at the hillslope foot is 2.386 (0°) and 2.358 m³/s (45°), 0.6 and 1.7 %
lower than the theoretical 2.40 m³/s (the diagonal edges from the downstream end cell of the measuring line toward the
downstream reach fall outside the line; examples/benchmark/v-shaped).

**End of the recession.** From about 135 min, when the depth at the hillslope foot approaches the threshold depth of
1 mm, the hillslope flow stops earlier than the theory. At 150 min the hillslope-foot discharge is 0.008 (0°) and
0.016 m³/s (45°) against the theoretical 0.101 m³/s, and at 180 min the outlet discharge is 0.233 and 0.203 m³/s against
the theoretical 0.299 m³/s (22 and 32 % lower).

**Depths (not judged).** The largest depth in the outlet channel cell (P1) is 0.446 m at 0° (1.01 times the
kinematic-wave uniform depth of 0.443 m) and 0.554 m at 45° (1.25 times). The channel of one diagonal line of cells is
deeper because its width looks like Δx/√2 (examples/benchmark/v-shaped).

## Limitations

- The theoretical solution is the kinematic-wave approximation, not an exact solution of the shallow water equations.
  The NRMSE includes the approximation of the theory (the sharp corner at equilibrium, the shape of the recession), not
  only the model error.
- Depths are not judged. The depth of the channel represented by one diagonal line of cells is 1.25 times the theory
  (Results), and the depth of the first hillslope line next to the channel departs from the uniform-flow value
  (examples/benchmark/v-shaped). To read depths, resolve the channel with at least 3 cells across.
- Water thinner than the threshold depth (`dd`, default 1 mm) does not flow, so the hillslope does not start to flow
  for about the first 6 minutes of rain, and the end of the recession falls to 0 earlier than the theory (Results).
- Only the 20 m grid is tested. Grid convergence (10 and 5 m), 4 neighbours (`p_diagratio = 0`; at 45° the
  neighbouring channel cells touch only at corners and the outflow is 0), the comparison of governing equations and the
  subgrid channel width are in examples/benchmark/v-shaped.
- No infiltration, interception or structures are used. There is no comparison with observations of a real catchment.

## How to run

```
make
./Run.sh          # generate the inputs -> run the 2 configurations -> Check_vshaped.py (about 1 min serial)
./Run_MPI.sh 2    # MPI (2 ranks): the criteria, plus a byte comparison of the measuring-line CSV with the serial result
python3 Fig.py    # draw Figures 1 and 2 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

`Check_vshaped.py` decides pass or fail by comparison with the theoretical solution (there is no comparison with a
reference). The CI on every push runs it serial and with MPI (np = 2).

| File | Content |
|---|---|
| `param_r0.txt`, `param_r45.txt` | The 0° and 45° configurations |
| `make_init.py` | Creates the inputs `data_r0/`, `data_r45/` (`z.txt`, `rn.txt`, `mask.txt`, `sw.txt`, `hinit.txt`, `catch.txt`) |
| `Check_vshaped.py` | Theoretical solution (computed with the standard library only) and criteria |
| `Run.sh`, `Run_MPI.sh` | Run and judge (a copy of the serial measuring-line CSV is kept in `result_serial/`) |
| `Fig.py` | Figures 1 and 2 (the setup from the geometry of `make_init.py`, the results from `result_r0/`, `result_r45/` with the functions of `Check_vshaped.py`) |
| `result_r0/`, `result_r45/` | Results (`fluxes/`, `probes/`, depth at the end `H9998.txt`) |

## Related documents

- [The shallow water equations and the dynamic, diffusion and kinematic waves](../../../docs/en/users_guide/shallow_water.md) — the kinematic wave versus the dynamic wave
- [Passage-width adjustment](../../../docs/en/users_guide/passage_width.md), [Choosing the diagonal share d](../../../docs/en/users_guide/diagratio.md) — the 8-neighbour edges that connect a diagonal channel
- [examples/benchmark/v-shaped](../../../examples/benchmark/v-shaped/en/README.md) — 20, 10 and 5 m grids, 4 neighbours, comparison of governing equations, subgrid channel width
- [test/hillslope](../../hillslope/en/README.md) — kinematic wave on a uniform plane hillslope, and a V-shaped catchment on coarse grids

## References

[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (The original paper of the ENC grid; uses this problem to compare the dependence on grid orientation and spacing with a staggered grid.)
[^ob73]: Overton, D. E. and Brakensiek, D. L. (1973): A kinematic model of surface runoff response. *Proc. Symp. on the Results of Research on Representative and Experimental Basins*, IAHS Publ. 96. (The closed-form kinematic wave on a plane.)
[^dg96]: Di Giammarco, P., Todini, E. and Lamberti, P. (1996): A conservative finite elements approach to overland flow: the control volume finite element formulation. *Journal of Hydrology*, 175, 267–291. doi:10.1016/S0022-1694(96)80014-X. (This V-shaped catchment problem and its kinematic-wave solution.)
