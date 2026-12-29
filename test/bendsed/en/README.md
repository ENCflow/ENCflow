# test/bendsed — Direction correction of bed load in a 90° bend (bed-slope and equilibrium secondary-flow terms)

> English mirror of test/bendsed/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A constant discharge runs for 600 s through a channel 10 m wide that turns 90° with a centreline radius of 25 m. The
test checks that the direction correction of bed load (the bed-slope term with `fluv_slope = 1` and the equilibrium
secondary-flow term with `f_secflow = 1`) moves the bed of the bend toward deep at the outer bank and shallow at the
inner bank, by comparison with a control run without the correction. There is no comparison with an analytic
solution: the criteria are the sign of the difference between the mean bed change of the outer and inner halves of the
arc, the mirror symmetry of the left and right bends, and the dry banks staying unchanged. The equations are in the
[sediment transport supplement](../../../docs/en/users_guide/sediment.md) §3.

With the correction, the mean bed change of the outer half ends 0.078 m below that of the inner half (the criterion's
boundary is 0.05 m); without it, it ends 0.006 m above (the inner half is scoured more). Left and right differ by
round-off of order 1e-14 m, and the dry banks do not move at all.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, cross-section and bed-load direction](figs/setup.webp)

**Figure 1** Setup. (a) Plan (the left configuration). The discharge enters at the west end, turns north along the arc
and leaves freely through the north edge. The yellow cells are the arc section that the criteria average over; cells
inside the centreline (dotted), $`n > 0`$, count as the inner half, the others as the outer half. The right
configuration is the north–south mirror of the arrays: it turns south and leaves through the south edge.
(b) Cross-section of the straight reach. Dry banks 2 m above the bed flank the channel. (c) The three parts of the
bed-load direction with the correction. The secondary-flow term points toward the inner bank and the bed-slope term
toward the outer bank; they balance at the transverse slope where their transverse parts cancel.

| Item | Value |
|---|---|
| Domain, grid | 91 m × 51 m (91 × 51 cells, Δx = Δy = 1 m) |
| Channel | W = 10 m wide. From the west end, straight east for L1 = 60 m → a 90° arc of centreline radius R = 25 m → straight for L2 = 20 m to the exit edge |
| Bed | slope 0.002 along the channel length s; bed level 10 m at the west end |
| Banks | dry ground 2 m above the bed at the nearest channel length |
| Roughness | n = 0.03 |
| Inflow | section inflow Q = 6 m³/s into the 10 channel cells at the west end (constant; no sediment feed) |
| Exit | free outflow through the exit edge (north for left, south for right) |
| Initial | depth 0.6 m in the channel; the banks are dry |
| Bed load | Ashida–Michiue, d50 = 1 mm, τ*c = 0.05, submerged specific gravity 1.65, porosity λ = 0.4, limit of bed change per update `fluv_dzmax` = 0.05 m, soil thickness 10 m |
| Direction correction (on) | `fluv_slope = 1` (μs = 1.0, μk = 0.45), `f_secflow = 1` (N* = 7.0); all equal to the defaults, given explicitly in the parameter files |
| Time | dt = 0.05 s, 600 s; the bed is updated every step |
| Output | H, Z, Sd at 0 and 600 s into `result_<configuration>/`; the final state into `save_<configuration>/state.dat` (used by the criteria) |
| Averaging section | arc length s = 62–97.27 m (the arc without 2 m at each end); 158 cells in the inner half, 193 in the outer half |

There are four configurations. The inflow cells of right are rows 2–11 (41–50 for left), and both the ground and the
initial depth are the left arrays flipped north–south.

| Configuration | Turn, exit | Direction correction | Criteria |
|---|---|---|---|
| left_on | north, north edge | on | 1, 3, 4 |
| right_on | south, south edge | on | 1, 3, 4 |
| left_off | north, north edge | off (control) | 2, 3, 4 |
| right_off | south, south edge | off (control) | 2, 3, 4 |

## Theory

**Bed-load rate and the Exner equation.** The dimensionless shear stress $`\tau_*`$ is computed from the velocity
$`V`$ and depth $`h`$ averaged over the two cells of an edge, and the Ashida–Michiue formula[^ashida72] gives the bed
load per unit width $`q_b`$ (solid volume). The bed moves by the Exner equation[^exner25], by the balance of the edge
fluxes $`Q_k`$ alone.

```math
\tau_* = \frac{n_m^2 V^2}{s\,d\,h^{1/3}},
\qquad
q_b = 17\,\tau_*^{3/2}\left(1 - \frac{\tau_{*c}}{\tau_*}\right)\left(1 - \sqrt{\frac{\tau_{*c}}{\tau_*}}\right)\sqrt{s\,g\,d^3},
\qquad
\Delta z = -\frac{\Delta t}{(1-\lambda)\,\Delta x\,\Delta y}\sum_{k=1}^{8} Q_k
```

**Direction correction.** Without the correction, bed load moves in the depth-averaged flow direction
$`\hat{\mathbf t}`$. The correction adds a part running down the slope and a part that the near-bed secondary flow
turns toward the inside of the bend.

```math
\mathbf q_b = q_b\left(\hat{\mathbf t} + r\,\hat{\mathbf n} - \gamma\,\nabla z\right),
\qquad
\gamma = \sqrt{\frac{\tau_{*c}}{\mu_s\,\mu_k\,\tau_*}},
\qquad
r = N_*\,h\,\kappa,
\qquad
\kappa = \frac{u^2 v_x - v^2 u_y + u v\,(v_y - u_x)}{(u^2 + v^2)^{3/2}}
```

$`\hat{\mathbf n}`$ is the left normal of the flow direction and $`\kappa`$ the streamline curvature of the
depth-averaged velocity field (positive for a left turn). Since $`\kappa\hat{\mathbf n}`$ points to the centre of
curvature, $`r\hat{\mathbf n}`$ always points to the inside of the bend, whichever way it turns. The bed-slope term has
Hasegawa's form[^hasegawa89] and the secondary-flow term is Engelund's equilibrium secondary flow[^engelund74]; the
defaults $`\mu_s = 1.0`$, $`\mu_k = 0.45`$ and $`N_* = 7.0`$ follow Asahi et al.[^asahi13]. The curvature is evaluated
by central differences only in cells whose four neighbours are all wet; along the banks, in boundary columns and at the
waterline $`r = 0`$. It is evaluated only when $`\lvert\mathbf V\rvert > 0.01`$ m/s and capped at $`\lvert r\rvert \le 1`$.

**Edge flux.** In the flux of edge $`k`$, the part carried by the flow is distributed along the water discharge
$`Q_{w,k}`$ of the edge in the shallow-water solver (the default of `fluv_route`), and the direction corrections are added
as their components along the edge times the passage width $`L_k`$. $`q_{w,e}`$ is the mean of the sizes of the discharge
per unit width of the two cells, $`\hat{\mathbf n}`$ and $`r`$ are means of the two cells, and the bed slope is the
direct difference across the edge (the central-difference gradient does not see the two-cell checkerboard, so a
checkerboard would not decay; developer.md §84.3).

```math
Q_k = \frac{q_b}{q_{w,e}}\,Q_{w,k} + q_b\,L_k\left[\bar r\,\hat{\mathbf n}\cdot\hat{\mathbf e}_k - \gamma\,\frac{z_n - z_c}{d_k}\right]
```

$`\hat{\mathbf e}_k`$ is the unit vector of the edge and $`d_k`$ the distance between the cell centres. Bed load rolls
on the bed: a dry cell supplies none, and none is carried onto ground higher than the water surface of the supplying
cell (a bank face; developer.md §84.2). The ground of the dry banks therefore does not move at all.

**What is compared.** Two runs that differ only in the correction terms are compared by the transverse pattern of
bed change in the arc. The secondary-flow term carries bed load toward the inner bank and the slope term returns the
resulting transverse slope toward the outer bank, so with the correction the bed moves toward deep at the outer half and
shallow at the inner half. The two balance at the equilibrium transverse slope

```math
\frac{\partial z}{\partial n} \approx \frac{r}{\gamma}
```

A 600 s run does not reach this equilibrium (see Limitations), so the test looks only at the direction. Without the
correction, the depth-averaged flow is faster on the inner side and the inner half is scoured more. Left and right are
mirrors of the same ground, so if the sign of the curvature and the left normal do not depend on the orientation of the
coordinates, the bed changes are mirrors too.

| Symbol | Meaning | Unit |
|---|---|---|
| $`z`$, $`\Delta z`$ | ground level and its change from the start | m |
| $`h`$, $`V`$ | depth and speed | m, m/s |
| $`u`$, $`v`$ | x and y components of the depth-averaged velocity (subscripts are partial derivatives) | m/s |
| $`n_m`$ | Manning roughness coefficient (0.03) | s/m^(1/3) |
| $`\tau_*`$, $`\tau_{*c}`$ | dimensionless shear stress and its critical value (0.05) | — |
| $`s`$, $`d`$ | submerged specific gravity (1.65) and grain size (0.001) | —, m |
| $`\lambda`$ | bed porosity (0.4) | — |
| $`q_b`$, $`Q_k`$ | bed load per unit width and edge flux (solid volume) | m²/s, m³/s |
| $`\hat{\mathbf t}`$, $`\hat{\mathbf n}`$ | unit vector of the flow direction and its left normal | — |
| $`\gamma`$ | coefficient of the bed-slope term | — |
| $`\mu_s`$, $`\mu_k`$ | static and kinetic friction coefficients (1.0, 0.45) | — |
| $`r`$, $`N_*`$, $`\kappa`$ | strength of the secondary-flow term, its coefficient (7.0), streamline curvature | —, —, 1/m |
| $`L_k`$, $`d_k`$ | passage width of the edge and distance between the cell centres | m |
| $`Q_{w,k}`$, $`q_{w,e}`$ | water discharge of the edge, and mean of the sizes of the discharge per unit width of the two cells | m³/s, m²/s |
| $`n`$ | transverse distance from the centreline (positive on the inner side; used by the criteria) | m |

## Pass criteria

`Check_bendsed.py` subtracts the initial ground that the model read (`zinit_*.txt`, 6 decimals) from the ground level in
`save_<configuration>/state.dat` to obtain $`\Delta z`$. It splits the cells of the arc section $`62 \le s \le 97.27`$ m
by the distance from the centreline $`n`$ of `make_init.py` into the inner half ($`n > 0`$, $`N_i`$ cells) and the outer
half ($`n \le 0`$, $`N_o`$ cells), and computes the difference of the means $`C`$.

```math
C = \frac{1}{N_o}\sum_{n \le 0}\Delta z - \frac{1}{N_i}\sum_{n > 0}\Delta z
```

**1. The outer half deepens with the correction** (left_on, right_on).

```math
C < -0.05\ \mathrm{m}
```

**2. The inner half is scoured more without the correction** (left_off, right_off). This is the control showing that
the correction reverses the sign.

```math
C > 0
```

**3. Left and right are mirrors** (on and off each; all cells). $`N_y = 51`$ is the number of rows.

```math
\max_{i,j}\left|\Delta z^{\mathrm{left}}_{i,j} - \Delta z^{\mathrm{right}}_{i,\,N_y+1-j}\right| < 10^{-4}\ \mathrm{m}
```

**4. The dry banks do not move** (all four configurations; every cell outside the channel).

```math
\max_{\mathrm{bank}}\left|\Delta z\right| = 0
```

There is no comparison with a reference.

## Results

![Results: plan view of the bed change with and without the correction, and the transverse profile over the arc](figs/result.webp)

**Figure 2** Bed change after 600 s. Plan view (a) with and (b) without the correction (left; right is the mirror and
differs by about 1e-14 m). The solid lines are the ends of the averaging section. (c) Transverse profile: the cells of
the arc section averaged over 1 m bins of distance from the centreline, inner side on the left. The dashed lines are the
inner and outer means used by the criteria.

| Configuration | Outer mean Δz (m) | Inner mean Δz (m) | Difference C (m) | Mirror difference (m) | Largest on dry banks (m) | Result |
|---|---:|---:|---:|---:|---:|---|
| left_on, right_on | −0.0543 | +0.0238 | −0.0781 | 7.1e-15 | 0 | pass (criteria 1, 3, 4) |
| left_off, right_off | −0.0130 | −0.0192 | +0.0062 | 8.9e-15 | 0 | pass (criteria 2, 3, 4) |

- With the correction, the bin next to the inner bank ($`n`$ = 4–5 m) rises by +0.099 m and the bin next to the outer
  bank ($`n`$ = −5 to −4 m) falls by −0.082 m. The transverse profile crosses zero near $`n \approx 2`$ m
  (Figure 2 (c)).
- Without the correction, the bed falls almost uniformly across the channel by about −0.02 m, and the inner mean is
  scoured 0.006 m more than the outer mean. Criterion 2 has a small margin: a slight change in the shape of the
  uncorrected profile could flip its sign.
- Criterion 1 has a margin of 0.028 m (about 60 % of the 0.05 m boundary).
- The mean bed change over the arc is −0.019 m with the correction and −0.016 m without. There is no sediment feed
  upstream, so the whole channel degrades slightly. The net bed load leaving through the exit is 11.34 m³ with the
  correction and 10.62 m³ without (the `net bed load out` line of the screen output).
- The inflow cells (the west column) receive no feed and are scoured by −0.33 to −0.34 m with the correction and
  −0.35 to −0.36 m without. They lie outside the averaging section.
- The cells next to the stair-stepped banks of the arc scatter from cell to cell, with or without the correction
  (Figure 2 (a), (b); the minimum and maximum over the arc section are −0.35 and +0.26 m with the correction and −0.36
  and +0.22 m without). The criteria average over the section and do not look at this scatter cell by cell.
- The mirror difference is about 1e-14 m (the same order with a `make OPT=fast` build). The positive feedback of the
  bed change can amplify round-off differences, so the tolerance is set to 1e-4 m (developer.md §84.3).

## Limitations

- There is no comparison with the equilibrium transverse slope $`\partial z/\partial n \approx r/\gamma`$ (remaining
  work of developer.md §84.3).
  - An estimate with the initial depth 0.6 m, velocity 1.0 m/s and radius of curvature 25 m gives $`\tau_* = 0.65`$,
    $`\gamma = 0.41`$ and $`r = 0.17`$, so $`r/\gamma \approx 0.4`$.
  - The transverse slope after 600 s (the difference of the two bins next to the banks divided by 9 m) is 0.020, far
    from equilibrium. A quantitative comparison needs a long run with fixed banks.
- There is one bend shape (width-to-depth ratio 17, ratio of radius to width 2.5) and one grid orientation. A comparison
  with the grid rotated by 45° has not been made.
- Only the default coefficients (μs, μk, N*) are used; the sensitivity to their values is not checked.
- The curvature is set to zero in the rows along the banks, so the secondary-flow term does not act there and only the
  bed-slope term does.
- The result depends on the reassignment of blocked passage widths (`f_opening_dynamic`; default 3). The values below
  are recorded in developer.md §68.38 and were computed with code older than the current one (computations not included
  in Run.sh, not checked with the current code).
  - With setting 1, which does not reassign (this case has no channel mask), the cells next to the stair-stepped banks
    lose conveyance and the arc becomes a contraction of the flow.
  - As a result, the whole arc keeps lowering numerically (after 600 s the arc mean is −0.30 m, the largest velocity
    4.1 m/s, the smallest depth 0.02 m, and the inner half is also scoured by −0.15 m). The difference was then
    $`C`$ = −0.120 m (control +0.027 m).
  - With reassignment on all edges (setting 2), the mean velocity of the arc matched the straight reach (1.12 against
    1.06 m/s) and the mean bed change of the arc was −0.016 m.
- The banks do not move. Bank retreat is handled by [test/berode](../../berode/en/README.md), and long runs of a
  meandering channel by [examples/meander](../../../examples/meander/en/README.md).

## How to run

```
make
./Run.sh            # serial (4 runs; at most about 5 minutes on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks; default 2)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

There is no comparison with a reference. `Check_bendsed.py` judges pass or fail. `Run.sh` copies the final states to
`save_<configuration>_serial/`, and `Run_MPI.sh` also checks that the MPI `state.dat` is byte-identical to them.

| File | Contents |
|---|---|
| `make_init.py` | generates the ground (`zinit_*.txt`) and the initial depth (`hinit_*.txt`); shares the channel dimensions and each cell's channel length s and distance from the centreline n with `Check_bendsed.py` and `Fig.py` |
| `param_left_on.txt` and 3 others | parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | generate the inputs, run the 4 configurations, judge |
| `Check_bendsed.py` | the pass criteria (items 1–4) |
| `Fig.py` | Figures 1 and 2 |
| `result_<configuration>/` | output of H, Z, Sd (0 and 600 s) |
| `save_<configuration>/state.dat` | final state; used by the criteria and Figure 2 |

## Related documents

- [Sediment transport supplement](../../../docs/en/users_guide/sediment.md) §3 — bed-load formula, Exner equation and
  the direction correction
- [Sediment and landform change](../../../docs/en/users_guide/geomorph.md) — the parameters `fluv_slope`, `f_secflow`
  and the default coefficients
- developer.md §84.2 (blocking at bank faces), §84.3 (the direction correction and this test), §84.12 (checking the
  coefficients against the literature), §68.38 (the reassignment setting and the values of this test)
- docs/meander_plan.md §3.2 (design study of the direction correction; Japanese)
- [test/bankface](../../bankface/en/README.md) (blocking at bank faces), [test/berode](../../berode/en/README.md) (bank
  erosion), [test/fluvial](../../fluvial/en/README.md) (bed load)

## References

[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
[^exner25]: Exner, F. M. (1925): Über die Wechselwirkung zwischen Wasser und Geschiebe in Flüssen. *Sitzungsber. Akad. Wiss. Wien, Math.-Naturwiss. Kl.*, 134, 165–204.
[^hasegawa89]: Hasegawa, K. (1989): Universal bank erosion coefficient for meandering rivers. *J. Hydraul. Eng.*, 115(6), 744–765. (T = √(τ*c/(μs μk τ*0)) in eq. (6) has the same form as the transverse-slope correction γ; the paper attributes the equation to Hasegawa (1981) and uses μs = 1.0, μk = 0.7 for its order-of-magnitude estimate. §84.12)
[^engelund74]: Engelund, F. (1974): Flow and bed topography in channel bends. *J. Hydraul. Div. ASCE*, 100(HY11), 1631–1648. (Cited by Asahi et al. (2013) as the source of the secondary-flow coefficient N* = 7.0; the paper itself not checked)
[^asahi13]: Asahi, K., Shimizu, Y., Nelson, J. and Parker, G. (2013): Numerical simulation of river meandering with self-evolving banks. *J. Geophys. Res. Earth Surf.*, 118(4), 2208–2229. (Eq. (22) attributes the μs, μk of the transverse-slope correction to Hasegawa (1984), and the notation table states μs = 1.0, μk = 0.45; eq. (18) states N* = 7.0 [Engelund 1974]. Checked in developer.md §84.12)
