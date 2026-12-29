# test/sedfeed — Sediment feed at a segment inflow: capacity feed fixes the bed at the inlet, and the ledgers of the feed and of the open boundaries close

> English mirror of test/sedfeed/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This check gives the segment inflow at the west end of a straight channel the three ways of feeding bed load and
suspended sediment (capacity feed `fluv_bcfeed`, a bed-load source `inflow_qb`, and the equilibrium-concentration feed of
suspended sediment `inflow_cs_eq`). It compares the bed change at the inlet with the no-feed run and confirms that the
ledger of the bed change, the feed and the outflow at open boundaries closes to machine precision. It also confirms that
bed load does not leave through the faces of the inflow segment, that slope creep combined with bed load does not
count the outflow at open boundaries again, and that a lateral Neumann edge combined with bed load on a grid one cell
wide stops at start-up. The rules are in [the sediment transport supplement](../../../docs/en/users_guide/sediment.md)
§3 and §4 and in the segment inflow of [Boundary conditions](../../../docs/en/users_guide/boundary.md).

In 30 minutes (morfac = 10), the inlet cells drop by 0.443 m without feed, stay at 0 with the capacity feed (factor 1),
and drop by 0.392 m with factor 0.5. The ledger of the feed closes within 1.1e-12 (relative) and the open-boundary ledger
within 4.0e-11 (relative). The suspended-sediment concentration in the inflow column is 1.0010 times the equilibrium
concentration as a mean of the 5 rows (1.0009 to 1.0012 times row by row).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, inlet close-up, long profile and cross-section](figs/setup.webp)

**Figure 1** Setup. (a) Plan. A 5 m wide channel between high dry ground on both banks receives its discharge through
the 5 cells at the west end. The black column is the inlet cells (the inflow cells) that checks 1 to 3 and 5 look at; the
dashed frame is the window that check 2 averages over. The last 4 columns in the east are a non-erodible bed (in the
configurations with free outflow at the east edge). (b) Inlet close-up. Only in qbturn, the 3 cells east of the inflow
cells (column 2, rows 8 to 10) are dry ground raised by 2 m, which turns the inflowing water to the 2 rows to the north.
(c) Long profile. Nothing below the bottom of the soil erodes. (d) Cross-section.

| Item | Value |
|---|---|
| Domain | 300 m × 16 m (300 × 16 cells, Δx = Δy = 1 m) |
| Channel | 5 m wide (rows 6 to 10), slope 0.002 (higher in the west), n = 0.03 |
| Banks | dry ground at bed + 2 m on both sides of the channel (5 rows north, 6 rows south) |
| Bed | mobile bed with 2 m of soil. In the configurations with free outflow at the east edge, the last 4 columns (x = 296–300 m) have no soil (non-erodible bed; `sdinit.txt`) |
| Inflow | segment inflow at the west end (column 1, rows 6 to 10), Q = 2.347724 m³/s (the Manning unit discharge of the uniform depth 0.5 m × 5 m), split equally over the 5 cells (`inflow_dist = 0`) |
| Downstream end | free outflow at the east edge (`f_bc_e = 1`); a wall in qb and qbturn (`f_bc_e = 0`) |
| Initial state | depth 0.5 m in the channel, velocity 0 |
| Bed load | Ashida–Michiue formula (`f_qbform = 1`), d50 = 3 mm, τ*c = 0.05, λ = 0.4, s = 1.65, `fluv_dzmax = 0.005` m, updated every step |
| Suspended sediment (cseq) | `f_suspend = 1`, simple equilibrium formula (`f_esform = 1`, default esa = 1e-4), d = 0.2 mm, τ*c = 0.05, settling velocity from Rubey's formula |
| Shallow-water flow | `f_opening_dynamic = 2` (the setting with which the uniform flow of this channel matches the Manning formula) |
| Time | Δt = 0.1 s. 30 min with morfac = 10 (20 min in qb and qbturn); cseq runs 15 min with morfac = 1 |
| Output | maps of depth, velocity, bed and soil depth every 10 min (cseq also the suspended-sediment column Hs), and the save at the end |

There are 7 configurations. `feed1` refers to `param_feed1.txt`, `result_feed1/`, `save_feed1/` and `Screen_feed1.log`.

| Configuration | Setting | Checks |
|---|---|---|
| nofeed | no feed (`fluv_bcfeed = 0`); a degradation wave travels from the upstream end | 1, 3, 7 |
| feed1 | capacity feed (`fluv_bcfeed = 1`, `fluv_bcfeed_fac = 1`) | 2, 7 |
| feed05 | capacity feed with factor 0.5 | 3, 7 |
| qb | bed-load source `inflow_qb` = 0.0005 m³/s (wall at the east edge, 2 m of soil everywhere) | 4 |
| qbturn | qb with dry ground raised by 2 m east of the inflow cells (column 2, rows 8 to 10; `zturn.txt`, `hturn.txt`) | 8 |
| cseq | equilibrium-concentration feed of suspended sediment (`inflow_cs_eq = 1`, `inflow_cs_fac = 1`); no capacity feed | 5 |
| nofeed_creep | control: nofeed with slope creep added (`f_creep = 1`, `creep_d` = 1e-30 m²/s) | 6 |

Two settings must stop (check 9). Both are small grids with a flat bed and `f_fluvial = 1`.

| Configuration | Setting |
|---|---|
| bad1 | a grid of 30 × 1 cells whose north and south edges are lateral Neumann (`f_bc_n = f_bc_s = 3`) |
| bad2 | a grid of 1 × 30 cells whose west and east edges are lateral Neumann (`f_bc_w = f_bc_e = 3`) |

## Theory

**Uniform flow.** The inflow discharge is the unit discharge of Manning's uniform flow[^chow59] at the depth $`h_n`$ =
0.5 m times the channel width.

```math
Q = B\,\frac{h_n^{5/3} S^{1/2}}{n} = 5 \times \frac{0.5^{5/3} \times 0.002^{1/2}}{0.03} = 2.3477\ \mathrm{m^3/s}
```

**Bed load and the Exner equation.** The bed-load rate on each edge follows the Ashida–Michiue formula[^ashida72], and
the bed moves with the budget of the transport (the Exner equation[^exner25]). $`\tau_*`$ is the dimensionless shear
stress evaluated with Manning's friction law.

```math
q_{b*} = 17\,\tau_*^{3/2}\left(1 - \frac{\tau_{*c}}{\tau_*}\right)\left(1 - \sqrt{\frac{\tau_{*c}}{\tau_*}}\right),
\qquad
\tau_* = \frac{n^2 V^2}{s\,d\,h^{1/3}},
\qquad
(1 - \lambda)\frac{\partial z}{\partial t} = -\nabla\cdot\mathbf{q}_b
```

**Capacity feed.** The supply $`Q_f`$ through the inflow faces is $`f`$ times the net outflow $`Q_o`$ of the inflow cells
(the bed load leaving the inflow cells minus the bed load entering them; $`f`$ = `fluv_bcfeed_fac`; a definition of
ENCflow's own). The Exner equation of the inflow cells becomes:

```math
(1 - \lambda)\,A_{\mathrm{in}}\,\frac{d z_{\mathrm{in}}}{dt} = Q_f - Q_o = -(1 - f)\,Q_o
```

With $`f = 1`$, the bed at the inlet does not move at all (check 2). With $`0 < f < 1`$, the drop of the inlet flattens
the slope, which reduces both $`Q_o`$ and $`Q_f`$, so the drop does not shrink in proportion to $`f`$ (check 3).
Integrated over time, the total supply is set by the erosion of the inlet itself,
$`V_{\mathrm{in}} = -(1 - \lambda) A_{\mathrm{in}} \Delta z_{\mathrm{in}}`$:

```math
\int Q_f\,dt = f \int Q_o\,dt = f\left(\int Q_f\,dt + V_{\mathrm{in}}\right)
\quad\Longrightarrow\quad
\int Q_f\,dt = \frac{f}{1 - f}\,V_{\mathrm{in}}
```

**The bed-load source and its ledger.** `inflow_qb` splits the rate $`Q_b`$ equally over the inflow cells and adds it to
their bed; the bed load of the inflow cells carries it inward (it piles up when it exceeds the capacity). The faces of
the inflow segment (the normal faces of the inflow cells and the oblique faces opened on wall edges for the inflow
segment) are faces through which no water leaves, so no bed load leaves through them either (developer.md §19.12). With
a wall at the east edge there is no other open face, so the solid volume left in the bed equals the volume fed. The
morphological time runs morfac times faster, and so does the feed.

```math
V_b \equiv (1 - \lambda)\sum_{\mathrm{cells}} (z - z_0)\,A = \mathrm{morfac}\int_0^{T} Q_b\,dt
= 10 \times 0.0005 \times 1200 = 6\ \mathrm{m^3}
```

**The open-boundary ledger.** In the configurations with open boundaries, the net solid volume through them,
$`V_{\mathrm{net}}`$ (outflow minus inflow, with the capacity feed counted as inflow; the screen line "net bed load out
through open boundaries (out - in)" at the end), equals the loss from the bed (developer.md §89.12).

```math
V_b + V_{\mathrm{net}} = 0
```

**Equilibrium-concentration feed.** The concentration of the inflowing suspended sediment is the equilibrium
concentration evaluated from the shear stress of the inflow cell (`inflow_cs_fac` = 1). The equilibrium concentration of
`f_esform` = 1 is a simple formula for calibration, and its coefficient esa = 1e-4 is an empirical value without a
literature source ([the sediment transport supplement](../../../docs/en/users_guide/sediment.md) §4). Pick-up
$`w_f C_{eq}`$ and deposition $`w_f \beta C`$ ($`\beta`$ = 1) balance, so water entering at the equilibrium
concentration should keep it in the inflow column. The settling velocity $`w_f`$ from Rubey's formula[^rubey33] is
2.528e-2 m/s.

```math
C_{\mathrm{in}} = C_{eq} = \mathrm{esa}\left(\frac{\tau_*}{\tau_{*c}} - 1\right)\quad(\tau_* > \tau_{*c}),
\qquad
\Delta h_s = w_f\,(C_{eq} - \beta\,C)\,\Delta t
```

**Lateral Neumann edges of a grid one cell wide.** The bed load of a lateral Neumann edge is copied to the boundary face
from the interior edge shifted one cell inward along the edge normal. A grid with only one cell in that direction has no
such edge; the diagonal boundary faces would keep the treatment of an open boundary (outflow at capacity, zero inflow), and
the whole bed would keep dropping even in uniform flow. The run therefore stops at start-up (developer.md §210).

**Combination with creep.** The height that creep with `creep_d` = 1e-30 m²/s moves in one update is many orders of
magnitude below the ULP of the bed elevation (about 2e-15 m at about 10 m), so the bed should be bit-identical to
nofeed. If the creep update counted again the bed-load outflow at open boundaries left in the work array of the edge
fluxes, the cells at the east end would be dug out and the results would differ (developer.md §19.10). Check 6 detects
this.

| Symbol | Meaning | Unit |
|---|---|---|
| $`Q`$, $`B`$ | discharge of the segment inflow (2.3477) and channel width (5) | m³/s, m |
| $`h_n`$, $`S`$, $`n`$ | uniform depth (0.5), bed slope (0.002), Manning's roughness coefficient (0.03) | m, —, s/m^(1/3) |
| $`q_{b*}`$, $`\mathbf{q}_b`$ | dimensionless transport rate, bed-load rate per unit width (solid volume) | —, m²/s |
| $`\tau_*`$, $`\tau_{*c}`$ | dimensionless shear stress and its critical value (0.05 for bed load and suspended sediment) | — |
| $`s`$, $`d`$ | submerged specific gravity of the grains (1.65), grain size (bed load 3 mm, suspended 0.2 mm) | —, m |
| $`h`$, $`V`$ | depth, speed | m, m/s |
| $`\lambda`$ | porosity of the bed (0.4) | — |
| $`z`$, $`z_0`$, $`A`$ | bed elevation, initial elevation, cell area (1) | m, m, m² |
| $`Q_f`$, $`Q_o`$, $`f`$ | supply of the capacity feed, net outflow of the inflow cells, factor | m³/s, m³/s, — |
| $`A_{\mathrm{in}}`$, $`z_{\mathrm{in}}`$, $`V_{\mathrm{in}}`$ | area of the inflow cells (5), their bed elevation, solid volume eroded from them | m², m, m³ |
| $`Q_b`$, $`T`$ | bed-load rate of `inflow_qb` (0.0005), run time (1200) | m³/s, s |
| $`V_b`$, $`V_{\mathrm{net}}`$ | change of the solid volume in the bed, net outflow at open boundaries | m³ |
| $`C`$, $`C_{eq}`$, $`C_{\mathrm{in}}`$ | suspended-sediment concentration $`h_s/h`$, equilibrium concentration, inflow concentration | — |
| $`h_s`$, $`w_f`$, $`\beta`$ | suspended-sediment column, settling velocity, near-bed concentration coefficient (1) | m, m/s, — |

## Pass criteria

$`\overline{\Delta z}_i`$ is $`z - z_0`$ in column $`i`$ of the bed output at 30 minutes (`Z0003.txt`; 4 decimals),
averaged over the 5 channel rows (rows 6 to 10). $`V_b`$ and the largest differences come from $`z`$ in the save at the end
(`save_<configuration>/state.dat`).

**1. Without feed the inlet drops** (nofeed).

```math
\overline{\Delta z}_1 < -0.2\ \mathrm{m}
```

**2. With the capacity feed (factor 1) the inlet is fixed and the upstream reach is stable** (feed1). The window is columns
21 to 120 (x = 20–120 m).

```math
\max_{6 \le j \le 10} \left|z_{1,j} - z_{0,1,j}\right| < 10^{-9}\ \mathrm{m},
\qquad
\frac{1}{100}\sum_{i=21}^{120} \left|\overline{\Delta z}_i\right| < 0.03\ \mathrm{m}
```

**3. With factor 0.5 the inlet drops less than without feed, but drops** (feed05).

```math
\overline{\Delta z}_1^{\,\mathrm{nofeed}} < \overline{\Delta z}_1^{\,\mathrm{feed05}} < 0
```

**4 and 8. Ledger of the bed-load source** (qb, qbturn). $`V_b`$ is the sum over all cells; $`z_0`$ of qbturn is
`zturn.txt`. Check 8 also requires that `Screen_qbturn.log` has no line of net outflow at open boundaries (net bed load out
through open boundaries).

```math
\left|\frac{V_b}{6\ \mathrm{m^3}} - 1\right| < 10^{-9}
```

**5. Equilibrium-concentration feed** (cseq). In rows 6 to 10 of the inflow column (column 1) at the end of the run (15
minutes), $`C_{eq}`$ is computed from the depth $`h`$ in `save_cseq/state.dat` and the output speed $`V`$ ($`h`$ floored at
1e-3 m). $`h_s`$ is taken from `state.dat` as well (the output Hs has 4 decimals, whose rounding alone changes a value of
0.002 m by 2.5 %). $`\langle\cdot\rangle`$ is the mean of the 5 rows.

```math
\left|\frac{\langle h_s/h \rangle}{\langle C_{eq} \rangle} - 1\right| < 0.01
```

**6. Creep combined with bed load does not change the bed** (nofeed_creep).

```math
\max_{\mathrm{cells}} \left|z^{\mathrm{nofeed\_creep}} - z^{\mathrm{nofeed}}\right| = 0
```

**7. Open-boundary ledger** (nofeed, feed1, feed05). $`V_{\mathrm{net}}`$ is the value at the end in
`Screen_<configuration>.log`.

```math
\max_{\mathrm{3\ configs}} \frac{\left|V_b + V_{\mathrm{net}}\right|}{\left|V_{\mathrm{net}}\right|} < 10^{-8},
\qquad
\min_{\mathrm{3\ configs}} V_{\mathrm{net}} > 0
```

**9. The settings that must stop do stop at start-up** (bad1, bad2). `Run.sh` confirms that the exit code is not 0 and that
the screen output has the reason (requires at least 2 cells in the direction normal to a side).

## Results

![Results: long profiles of the bed change, the inlet cells and the open-boundary ledger](figs/result_bed.webp)

**Figure 2** Configurations with open boundaries. (a) Long profile of the bed change at the end (mean of the 5 channel
rows). The yellow band is the window of check 2 and the grey band its tolerance. (b) Bed change of the inlet cells. The ×
marks are nofeed_creep, on top of nofeed. (c) Open-boundary ledger. The solids lost from the bed and the net outflow at the
open boundaries agree. Green is the total supply of the capacity feed.

![Results: bed change of the bed-load source and suspended-sediment concentration in the inflow column](figs/result_ledger.webp)

**Figure 3** (a)(b) Bed change of qb and qbturn at the end (first 40 m from the inlet). (c) Concentration in the inflow
column of cseq. The grey band is ±1 % of the 5-row mean of the equilibrium concentration.

| Check | Configuration | Value | Result |
|---|---|---|---|
| 1 | nofeed | $`\overline{\Delta z}_1`$ of the inlet cells = −0.443 m | pass |
| 2 | feed1 | $`\max\lvert z - z_0\rvert`$ of the inlet cells = 0, window mean 0.0067 m (nofeed 0.0678 m, feed05 0.0665 m) | pass |
| 3 | feed05 | $`\overline{\Delta z}_1`$ of the inlet cells = −0.392 m (nofeed −0.443 m) | pass |
| 4 | qb | $`V_b`$ = 6.000000000 m³, relative difference 1.0e-12 | pass |
| 5 | cseq | 5-row mean hs/h = 0.00282, $`C_{eq}`$ = 0.00281, ratio 1.0010 | pass |
| 6 | nofeed_creep | largest difference 0 | pass |
| 7 | nofeed, feed1, feed05 | $`V_{\mathrm{net}}`$ = 51.0149, 16.4191, 49.8647 m³, relative differences 4.0e-11, 2.2e-11, 2.1e-11 | pass |
| 8 | qbturn | $`V_b`$ = 6.000000000 m³, relative difference 1.1e-12, no line of net outflow at open boundaries | pass |
| 9 | bad1, bad2 | stop at start-up (the reason matches) | pass |

- The capacity feed (factor 1) supplies 35.27 m³ in 30 minutes (screen output). The volume leaving through the east edge
  is 35.27 + 16.42 = 51.69 m³, almost the same as the 51.01 m³ without feed.
- With factor 0.5 the supply stays at 1.18 m³, 3 % of that with factor 1. This equals the erosion of the inlet cells
  themselves, (1 − λ) × 5 m² × 0.3925 m = 1.18 m³, as the formula in the theory section says ($`f/(1 - f) = 1`$). Most of
  the inlet drop happens in the first 10 minutes (nofeed −0.363 m, feed05 −0.293 m).
- Downstream of the window of check 2, all three configurations drop alike by 0.015 to 0.031 m at x = 150–250 m. This is
  the lowering toward the free outflow at the downstream end and is not judged.
- From x ≈ 255 m to the non-erodible bed (x = 296 m), a 2-cell bumpy bed remains. Its amplitude grows downstream: the
  lowered columns drop by up to 0.150 m (column 294), and the columns next to them rise by up to 0.011 m (Figure 2 (a); the
  same in all three configurations).
- The warnings of the supply limiter on the screen (359,241 times for nofeed, and so on) are close to the number of times
  bed load is stopped from leaving the 20 cells of the non-erodible bed (the last 4 columns × the 5 channel rows) every
  step (18,000 steps × 20 = 360,000).
- In qb and qbturn the east edge is a wall, so water accumulates. In 20 minutes the depth at the east end reaches 2.40 m,
  and downstream of x ≈ 107 m the water spreads over the banks. The feed piles up in the inflow cells and their east
  neighbours (at most +1.15 m).
- In qbturn, the turning flow digs the middle row of the inflow cells by 1.02 m and piles 1.23 m in the row at the south
  end. The limit on the bed change (`fluv_dzmax`) acts on 663 edges (a warning on the screen). Still, the ledger closes to
  1.1e-12 and no net outflow at open boundaries appears.
- Row by row too, the concentration in the inflow column of cseq is 1.0009 to 1.0012 times the equilibrium concentration.
  Check 5 looks only at the ratio of the 5-row means.

## Limitations

- The three ways of feeding are checked with one grid, one discharge and one grain size. The check looks at the shape of
  the bed at the inlet and at the ledgers of the feed; it does not judge the accuracy of the time evolution of the bed
  (conservation and basic operation of bed load are in [test/fluvial](../../fluvial/en/README.md)).
- The cause of the 2-cell bumps at the downstream end has not been investigated (developer.md §110.23). With a mobile
  bed up to the free outflow, this shape sets the bed far upstream. A computation not in Run.sh (developer.md §110.32,
  §152.10): without the non-erodible last 4 columns and with `f_dry_head_cap = 3`, erosion advances from the downstream end and the
  window mean of check 2 becomes 0.17 m (tolerance 0.03 m). In computations where a mobile bed reaches a free-outflow
  boundary, make the last few columns a non-erodible bed
  ([The cap on the edge depth toward higher ground](../../../docs/en/users_guide/dry_head_cap.md) §4).
- Intermediate factors of the capacity feed reduce the drop at the inlet, but not in proportion (give a partial feed with
  `inflow_qb`).
- Check 6 is a control whose creep contribution is below the ULP. A computation not in Run.sh (developer.md §19.10): with
  `creep_d` around 1e-12 m²/s, the contribution of creep itself (around 1e-7 m) grows to 0.16 m through the nonlinear
  development of the degradation, so it cannot serve as a control. The physics of creep is checked by
  [test/creep](../../creep/en/README.md).
- Check 5 looks only at one time (the end of the run, 15 minutes) in the inflow column. It does not look at the development of the
  concentration downstream, nor at the validity of the equilibrium formula itself (the balance of suspended sediment is in
  [test/suspend](../../suspend/en/README.md)). esa is an empirical value.
- Check 7 is a ledger of bed load only. The net bed-load outflow at open boundaries in cseq (2.44 m³; screen output) and
  the ledger of suspended sediment are not judged (ledgers of concentration and transport-rate boundaries are in
  [test/sedinflow](../../sedinflow/en/README.md)).
- qb and qbturn are closed channels where water keeps accumulating; only the ledger of the feed is looked at. The shape of
  the bed and the hydraulics are not judged.
- Check 9 only looks at the stop. The bed load through a lateral Neumann edge of a grid with 2 or more cells is checked on
  beaches uniform alongshore by [test/wfsed](../../wfsed/en/README.md) and [test/wfswash](../../wfswash/en/README.md).

## How to run

```
make
./Run.sh            # serial (7 runs; about 8 min or less on 1 thread)
./Run_MPI.sh 2      # MPI (the same checks, and bit identity with the serial save)
python3 Fig.py      # draws Figures 1-3 into figs/ (python3 Fig.py en draws the English version into en/figs/)
```

There is no comparison with a reference. `Check_sedfeed.py` decides pass or fail. `Run.sh` copies the saves to
`save_<configuration>_serial/`, and `Run_MPI.sh` confirms that the MPI `save_<configuration>/state.dat` is bit-identical to
them (the comparison uses serial and MPI executables built with strict floating-point flags; developer.md §28.3).

| File | Content |
|---|---|
| `make_init.py` | generates the ground, initial depth and soil depth (`zinit.txt`, `hinit.txt`, `sdinit.txt`, `zturn.txt`, `hturn.txt`); shares its constants with `Check_sedfeed.py` and `Fig.py` |
| `param_<configuration>.txt` | parameters of each configuration (7, and bad1 and bad2 that must stop) |
| `Run.sh`, `Run_MPI.sh` | generate the inputs, run the 7 configurations, check (check 9 only in `Run.sh`) |
| `Check_sedfeed.py` | checks 1 to 8 |
| `Fig.py` | Figures 1 to 3 |
| `Screen_<configuration>.log` | screen output of each configuration (checks 7 and 8 read the ledger lines) |
| `result_<configuration>/`, `save_<configuration>/` | results and the save at the end |

## Related documents

- [The sediment transport supplement](../../../docs/en/users_guide/sediment.md) §3, §4 — bed-load formulas, the Exner equation, the feed at open boundaries and segment inflows, the equilibrium concentration of suspended sediment
- [Boundary conditions](../../../docs/en/users_guide/boundary.md) — `inflow_qb` and `inflow_cs_eq` of the segment inflow
- [Sediment and landform change](../../../docs/en/users_guide/geomorph.md) — `fluv_bcfeed`, `fluv_bcfeed_fac` and the ledger lines on the screen
- [The cap on the edge depth toward higher ground](../../../docs/en/users_guide/dry_head_cap.md) §4 — computations where a mobile bed reaches a free-outflow boundary
- developer.md §84.9 (the three ways of feeding), §89.12 (open-boundary ledger), §19.12 (faces of the inflow segment),
  §19.10 (combination with creep), §110.23, §110.32 and §152.10 (non-erodible bed at the downstream end), §210 (lateral Neumann
  edges of a grid one cell wide). The design of the feeds is in docs/meander_plan.md §3.6a (in Japanese)
- [test/fluvial](../../fluvial/en/README.md), [test/suspend](../../suspend/en/README.md),
  [test/sedinflow](../../sedinflow/en/README.md), [test/creep](../../creep/en/README.md)

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Manning uniform flow, and subcritical and supercritical flow by the Froude number)
[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
[^exner25]: Exner, F. M. (1925): Über die Wechselwirkung zwischen Wasser und Geschiebe in Flüssen. *Sitzungsber. Akad. Wiss. Wien, Math.-Naturwiss. Kl.*, 134, 165–204.
[^rubey33]: Rubey, W. W. (1933): Settling velocities of gravel, sand, and silt particles. *Am. J. Sci.*, 25, 325–338.
