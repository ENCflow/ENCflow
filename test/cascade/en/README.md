# test/cascade — Steep stepped channel (the flow head never exceeds the level at the inflow cell)

> English mirror of test/cascade/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test feeds a discharge at zero velocity into the upstream cell of a steep, one-cell-wide channel in which drops
and flat reaches alternate, and measures how far the "bed + velocity head of the largest speed" of each cell exceeds
the water level at the inflow cell (the excess). Energy does not increase along the flow, so the excess should be zero
or less. Where fast (supercritical) flow runs up onto a low bank in front of it or on the inner side of a bend and
returns to the channel, the excess depends on the combination of the cap on the edge depth toward higher ground
(`f_dry_head_cap` in `&list_enc`) and the treatment of water entering from the side through the lateral faces
(`f_advection_lateral`)
([The cap on the edge depth toward higher ground](../../../docs/en/users_guide/dry_head_cap.md) §5.3,
[Advection schemes](../../../docs/en/users_guide/advection.md) §4.4).

The largest excess of the two configurations with cap 3 and of the default set of four values is +4.4 to +4.9 m; it
is within the allowance (below 10 m) but does not come down to zero or less. Cap 2 gives +45.1 m (largest speed
49.1 m/s, whereas even lossless flow could reach only 39 m/s) and is recorded as the limitation of 2. The discharge at
the downstream transect matches the given 8,000 m³/s within 0.26 % in the mean of the last 10 minutes. The three
configurations with the old rules, however, make the discharge at the transect swing between 1,000 and 13,000 m³/s
while the inflow is being raised (with the default set it rises along with the given inflow).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, bed along the main path, inflow](figs/setup.webp)

**Figure 1** Setup. (a) Plan. Ground elevation of the area cut out of the 50 m grid data of test/chichibu; blue
outlines are the channel-mask cells, the line is the main path (from the inflow cell ★ to the east edge, following the
line of the channel mask), the thick line is the downstream transect, and the dots are probes 2 to 4 (probe 1 is the
inflow cell). (b) The bed along the main path and the lower bank (the lowest ground among the eight neighbours of each
path cell that lie outside the channel mask). The side cells range from the bed level (in the flat upstream reach and
near the downstream end) to 20 m above it, and here and there low banks rise only 3 to 15 m above the bed.
(c) The source at the inflow cell.

| Item | Value |
|---|---|
| Terrain | A 43 × 55 cell cut-out (columns 603 to 645, rows 364 to 418) of the 50 m grid data of [test/chichibu](../../chichibu/en/README.md) (elevation source in [tutorials/chichibu](../../../tutorials/chichibu/en/README.md)), made by `make_cascade.py`. The main river is a one-cell-wide (50 m) channel descending from south-west to north-east; along the 4,666 m path the bed falls from 353.8 to 267.9 m (mean slope 1/54) |
| Grid | Δx = Δy = 50 m; 189 channel-mask cells |
| Roughness | 0.05 on the slopes, 0.02 on the channel-mask cells (the slope value as in tutorials/chichibu, the channel value as in the test/chichibu regression case) |
| Inflow | Source at cell (606, 415) (enters at zero velocity). Raised to 2,000 m³/s in 5 min, held until 20 min, raised to 8,000 m³/s over 120 min, and held for 30 min |
| Boundaries | Free outflow on the east edge (`f_bc_e = 1`, the river outlet); the other three edges are the default walls |
| Initial state | Dry |
| Time | Time step 0.75 s; 170 min of computation |
| Output | Largest depth over the run `H9999.txt`, largest speed over the run `V9999.txt` (`f_out_vvmax = 1`), and four probes and the downstream transect at the record interval set to 10 s (13 time steps = 9.75 s). Probe 1 = inflow cell (606, 415), 2 = (616, 392), 3 = (624, 374), 4 = (628, 372). The transect crosses the reach with bed 290.5 m along column 626, rows 368 to 378 (550 m) |

Cells are numbered (column, row) in the original grid, with rows counted from the north. The reaches of the main river
are as follows.

| Reach | Cells | Bed (m) |
|---|---|---|
| The inflow cell and the flat reach below it | (606, 415) to (617, 405) | 353.8, 350.8 |
| Series of drops (35 m down in 11 cells) | (617, 404) to (621, 395) | 343.9 → 315.5 |
| Flat reach | (620, 394) to (615, 391) | 312.8 |
| Series of drops | (614, 391) to (611, 385) | 309.0 → 302.5 |
| Flat reach (a meander and a reach diagonal to the grid) | (612, 384) to (629, 371) | 293.8, 290.5 |
| Series of drops | (630, 371) to (635, 369) | 280.9 → 268.7 |
| Flat reach downstream (to the east edge) | (636, 369) to (645, 367) | 267.9 |

| Configuration | `f_dry_head_cap` | `f_advection_lateral` | `f_advection_donor` | `f_advection_bend` | Judged |
|---|---:|---:|---:|---:|---|
| c2 | 2 | 0 | 3 | 1 | Item 1; item 2 recorded |
| c3 | 3 | 0 | 3 | 1 | Items 1 and 2 |
| c3j | 3 | 1 | 3 | 1 | Items 1 and 2 |
| c4 | 4 | 2 | 4 | 2 | Items 1 and 2 |

The parameters are in `param_<configuration>.txt`. Every configuration states all four switches of the advection rules
explicitly (none relies on a default). c2, c3 and c3j change only `f_dry_head_cap` and `f_advection_lateral` on top of
the old rules (`f_advection_donor = 3`, `f_advection_bend = 1`); c2 and c3j are each a former default set (how to
reproduce them: [guide](../../../docs/en/users_guide/dry_head_cap.md) §7). c4 is the current default set of four
values.

## Theory

**Energy along the flow.** The total head $`H`$ of a steady open-channel flow decreases along the flow by the losses
$`h_L \ge 0`$ from friction and hydraulic jumps, and never increases (Bernoulli's theorem with head loss[^chow59]). If
point 2 lies downstream of point 1,

```math
H = z_b + h + \frac{V^2}{2g},
\qquad
H_2 = H_1 - h_L \le H_1
```

**The inflow cell is the upper limit.** Water enters the inflow cell at zero velocity, so the total head of that cell is
its water level $`\eta_\mathrm{in} = z_\mathrm{in} + h_\mathrm{in}`$. The discharge is only quadrupled over 120 min, and
the flow front reaches the transect (3.6 km down the path) at about 11 min, so the flow can be treated as nearly steady
at each moment. Hence $`H \le \eta_\mathrm{in}`$ in every downstream cell.

**The lower bound used in the criteria.** Dropping the depth $`h \ge 0`$ gives
$`z_b + V^2/2g \le H \le \eta_\mathrm{in}`$. With the largest speed over the run $`V_{\max}`$ of each cell and the
largest level over the run at the inflow cell $`\eta_{\mathrm{in},\max}`$, the excess is counted as

```math
e = z_b + \frac{V_{\max}^2}{2g} - \eta_{\mathrm{in},\max} \le 0
```

Since $`\eta_{\mathrm{in},\max}`$ is higher than the level at any moment, $`e > 0`$ means that at the time of the
largest speed the head of that cell exceeds the level at the inflow cell by at least $`e`$. The depth is not counted,
so this is a lower bound of the exceedance.

**Speed of lossless flow.** The same relation bounds the speed as below. For the reach with bed 290.5 m and
$`\eta_\mathrm{in} = 368.3`$ m it is 39.0 m/s.

```math
V \le \sqrt{2g\,(\eta_\mathrm{in} - z_b)}
```

**Cap on the edge depth.** Caps 3 and 4 limit the edge depth of a climbing edge (an edge whose receiver ground is
higher than the donor ground) by

```math
h_e \le \max\!\left(w\,h_\mathrm{harm},\ \sigma + v_h,\ 0\right),
\qquad
v_h = \max\!\left(\frac{u_n^2}{2g},\ v_a\right)
```

([guide](../../../docs/en/users_guide/dry_head_cap.md) §3). $`v_a`$ is the share of the flow entering the donor cell
along the same line: if its speed $`u_a`$ is subcritical it is the velocity head; if supercritical it is the specific
energy of critical flow at the same discharge minus the donor depth.

```math
v_a = \frac{u_a^2}{2g} \quad \left(u_a^2 \le g\,h_s\right),
\qquad
v_a = \frac{3}{2}\,h_c - h_s, \quad h_c = \left(\frac{u_a^2\,h_s^2}{g}\right)^{1/3} \quad \left(u_a^2 > g\,h_s\right)
```

Cap 4 further limits $`u_a`$ from above by the component, in the direction of the edge, of the mean unit discharge
$`(M, N)`$ of the donor cell ([guide](../../../docs/en/users_guide/dry_head_cap.md) §4.1).

```math
u_a \leftarrow \min\!\left(u_a,\ \frac{\max(M\,n_x + N\,n_y,\ 0)}{h_s}\right)
```

Cap 2 applies, on edges whose receiver ground is higher than the donor level, a cap that counts only the velocity
head of the edge's own speed $`u_n^2/2g`$ (guide §5.2). The speed of an edge closed by the cap returns to zero, so this
strongly suppresses flow running up onto the bank. All the cap rules are specific to ENCflow.

**Treatment of the lateral faces.** `f_advection_lateral = 0` uses the speed of the parallel links on the lateral faces
as it is (when the banks are wet from rain, the slow speed of that film brakes the channel flow). 1 does not let a film
that is thin compared with the entering water represent the face, and counts the momentum deficit of water entering
from another direction. 2 adds to 1 a reduction of how far the fast speed of a parallel link is carried in
([Advection schemes](../../../docs/en/users_guide/advection.md) §4.4; specific to ENCflow).

| Symbol | Meaning | Unit |
|---|---|---|
| $`H`$ | Total head | m |
| $`z_b`$ | Bed (ground elevation) | m |
| $`h`$, $`V`$ | Depth, magnitude of the velocity | m, m/s |
| $`g`$ | Gravitational acceleration (9.8) | m/s² |
| $`\eta_\mathrm{in}`$ | Water level at the inflow cell | m |
| $`V_{\max}`$, $`h_{\max}`$ | Largest speed over the run (`V9999.txt`) and largest depth over the run (`H9999.txt`) of each cell | m/s, m |
| $`e`$ | Excess (bed + velocity head of the largest speed − largest level at the inflow cell) | m |
| $`h_e`$ | Edge depth | m |
| $`\sigma`$ | Donor level − receiver ground | m |
| $`u_n`$ | Speed at the edge | m/s |
| $`u_a`$, $`v_a`$ | Speed of the flow entering the donor, and its share of the velocity head | m/s, m |
| $`h_s`$, $`h_c`$ | Donor depth, critical depth | m |
| $`h_\mathrm{harm}`$, $`w`$ | Harmonic mean of the depths on both sides, and its weight | m, — |
| $`(M, N)`$, $`(n_x, n_y)`$ | Mean unit discharge of the donor cell, unit vector in the direction of the edge | m²/s, — |

## Pass criteria

The criteria are in `Check_cascade.py` (there is no regression comparison by Compare_ref.sh and no reference).

**Item 1 (all four configurations): mass balance.** The mean of the discharge $`Q`$ at the downstream transect over the
last 10 minutes (records at 160 min and later) is within ±1 % of the given discharge $`Q_\mathrm{hi}`$ = 8,000 m³/s.

```math
\left\lvert \frac{\bar Q}{Q_\mathrm{hi}} - 1 \right\rvert < 0.01,
\qquad
\bar Q = \frac{1}{N} \sum_{t_k \ge 160\ \mathrm{min}} \lvert Q(t_k) \rvert
```

**Item 2 (c3, c3j, c4): largest excess.** The largest excess over the cells whose largest depth is 0.5 m or more
(including cells outside the channel mask) is below 10 m. The limit of 10 m is set at a little under twice the value
for the terrain with walled banks (5.7 m; see Results) and is not derived from theory.

```math
e_{\max} = \max_{h_{\max} \ge 0.5\ \mathrm{m}} \left( z_b + \frac{V_{\max}^2}{2g} - \eta_{\mathrm{in},\max} \right) < 10\ \mathrm{m},
\qquad
\eta_{\mathrm{in},\max} = z_\mathrm{in} + h_{\max,\mathrm{in}}
```

Recorded items (not part of the pass/fail):

- The largest excess of c2 with its cell, bed and speed (the limitation of 2).
- The largest of the largest speeds over the run in the domain and its cell (all cells, whatever their largest depth).

## Results

![Results: discharge at the transect, item 1, item 2, head and speed along the path](figs/result.webp)

**Figure 2** Results. (a) Discharge at the downstream transect (every record) and the given inflow (dashed). Yellow is
the averaging window of item 1. (b) Close-up of 140 to 170 min. Grey is 8,000 m³/s ±1 %, and the legend gives the
means of the last 10 minutes. (c) The largest excess of item 2 and its cell (numbered in the original grid). The grey
band is the allowance (below 10 m); the open c2 marker is recorded only. (d) "Bed + velocity head of the largest speed"
along the main path (cells with largest depth 0.5 m or more). Dashed lines are the largest level at the inflow cell for
each configuration. (e) The largest speed along the main path and the bound for lossless flow (computed with the
highest $`\eta_\mathrm{in}`$ of the four configurations, 370.1 m).

| Configuration | Item 1: mean of the last 10 min (m³/s) | Largest level at the inflow cell (m) | Item 2: largest excess (m) | Its cell (bed, largest speed) | Recorded: largest speed (m/s) |
|---|---:|---:|---:|---|---:|
| c2 | 7,998 (−0.03 %) | 368.3 | +45.1 (recorded) | (629, 371) (290.5 m, 49.1 m/s) | 49.1 (629, 371) |
| c3 | 7,979 (−0.26 %) | 369.5 | +4.4 | (615, 408) (372.4 m, 5.4 m/s) | 36.5 (624, 374) |
| c3j | 7,980 (−0.25 %) | 368.8 | +4.9 | (618, 400) (336.1 m, 27.1 m/s) | 38.4 (628, 372) |
| c4 | 7,999 (−0.01 %) | 370.1 | +4.5 | (618, 400) (336.1 m, 27.5 m/s) | 27.5 (618, 400) |

**Cap 2 exceeds by far when the banks are dry.** There are 13 cells with a positive excess, and the 7 that exceed by
10 m or more are channel cells in the reach with bed 290.5 to 312.8 m. The bound for lossless flow in the reach with bed
290.5 m is 39.0 m/s, but 49.1 m/s occurs (Figure 2 (e)). The large excess of 2 appears where supercritical flow runs up
onto a low bank and returns to the channel.

**With cap 3 and the default set the excess does not come down to zero or less either.** c3 and c3j each have four
cells with a positive excess: the cells in the series of drops (618, 400) and (617, 404) (+1.8 to +4.9 m), the bank
cell (615, 408) whose bed is higher than the level at the upstream end (water 0.6 m deep sits on its bed of 372.4 m;
+4.4 to +4.8 m), and one cell beside the flat upstream reach (+0.1 to +0.6 m). The largest speed in the reach with bed
290.5 to 293.8 m is 36 to 38 m/s, which does not exceed the bound for lossless flow. In c4 the only positive cell is
(618, 400) (+4.5 m). c4 counts the acceleration of edges whose inertia is not counted from the speed of the arriving
water in a form that conserves the energy head (`f_advection_bend = 2`;
[Advection schemes](../../../docs/en/users_guide/advection.md) §4.4), so the largest speed in the domain drops to
27.5 m/s (36 to 38 m/s with cap 3).

**With the three old-rule configurations the discharge at the transect swings widely while the inflow is raised.** As
the table below shows, between 20 and 140 min c2, c3 and c3j make the discharge at the transect jump to 2.4 to 3.4 times
the discharge given at the same moment, and it departs from the mean of the three records on either side (seven records
= about 1 min in all) by 3,455 to 5,899 m³/s. The departure of c4 is 94 m³/s or less. The fluctuation over 140 to
170 min is also large for c3 and c3j, and even in the last 10 minutes the standard deviation of c3 is 159 m³/s. Item 1
looks only at the mean of the last 10 minutes, so it does not judge these swings. They look like the discharge swings
that the old rules cause in a one-cell-wide channel diagonal to the grid
([Advection schemes](../../../docs/en/users_guide/advection.md) §4.4), but their cause has not been investigated in
this test.

| Configuration | Range of the transect discharge, 20 to 140 min (m³/s) | Largest departure from the 1-min moving mean (m³/s) | Standard deviation, 140 to 170 min (m³/s) | Standard deviation, last 10 min (m³/s) |
|---|---:|---:|---:|---:|
| c2 | 1,188 to 12,796 | 5,899 | 57 | 24 |
| c3 | 1,054 to 12,902 | 3,843 | 268 | 159 |
| c3j | 1,170 to 12,935 | 3,455 | 190 | 44 |
| c4 | 1,682 to 8,228 | 94 | 48 | 17 |

**Runs not included in Run.sh.** Values from runs with other bank and rain conditions (developer.md §110.29 and
§110.30, guide §5.3). Even with terrain in which the bank cells are walls (cells outside the channel mask raised by
300 m, so that nothing runs up onto the banks) the head exceeds the level; the largest excess is +5.7 m for c2, c3 and
c3j (all at the foot cell of the series of drops, (620, 399); 33.5 m/s) and +8.8 m for c4. In c4 the speed at the foot
is the same, but the largest level at the inflow cell is 3.6–3.7 m lower (378.0 m, against 381.6–381.7 m for the others), so the
excess is larger. The values of the cap 3 configurations (+4.4 to +4.9 m) are of the same order as the wall value, and
the value of c4 (+4.5 m) is smaller than the wall value.

| Run | c2 | c3 | c3j | c4 |
|---|---:|---:|---:|---:|
| Terrain with walled banks | +5.7 m | +5.7 m | +5.7 m | +8.8 m |
| Banks wetted by rain (20 mm/h) | −3.6 m (24.1 m/s) | −1.1 m (24.3 m/s) | −1.0 m (35.8 m/s) | — |
| Cap that limits the share of the entering flow to half the donor depth | — | +14.0 m (41.7 m/s) | +63.9 m (52.1 m/s) | — |

- When rain wets the banks, cap 2 does not exceed either. `f_advection_lateral = 0` uses the slow speed of the film on
  the banks as the speed of water entering from the side, which brakes the channel flow (the same holds for c3). c3j
  (`f_advection_lateral = 1`, which does not count the film) does not exceed even with rain, at a largest speed of
  35.8 m/s.
- Combining 2 with `f_advection_lateral = 1` removes the brake of the film, so the excess is +21.8 m even with rain
  (43.9 m/s; +52.8 m and 50.6 m/s on dry banks).
- The difference between 2 and 3 is how running up onto the banks is counted. 2 takes the velocity head of the cap from
  the speed of the edge toward the bank itself. 3 also counts the share of the flow entering the donor cell (for
  supercritical flow, up to the specific energy of critical flow at the same discharge). As the third row of the table
  shows, the more strongly running up is suppressed, the larger the excess.

## Limitations

- This test cuts out one reach of real terrain. It does not imply that no excess appears on other terrain.
- The excess is a lower bound that does not count the depth. The largest speed and the largest level over the run are
  not values at the same moment; the comparison treats the flow as nearly steady.
- Why strongly suppressing running up onto the banks produces an excess (which term adds the momentum) has not been
  identified. What is known is that the size depends on how running up is counted (developer.md §110.29).
- The allowance ±1 % of item 1 and the allowance 10 m of item 2 are not derived from theory. Item 1 looks only at the
  mean of the last 10 minutes, so it does not judge the swings while the inflow is raised (see Results).
- The roughness 0.02 of the channel-mask cells is small for a mountain stream with a series of drops, so the speeds come
  out higher than in reality. The size of the excess depends on these speeds.
- Hydraulic jumps at the foot of the drops, air entrainment and run-up on the banks cannot be represented by
  depth-averaged equations.
- The runs with walled banks and with rain are not in Run.sh, so they are not checked on every run.
- `Run_MPI.sh` only runs the same four configurations on N ranks and applies the same criteria; it does not compare
  bit for bit with the serial result.

## How to run

```bash
make
./Run.sh          # serial (about 80 s for the four configurations)
./Run_MPI.sh 2    # MPI (N ranks; for both np = 2 and 4 a band boundary crosses the channel)
python3 Fig.py    # figures (figs/); python3 Fig.py en draws the English figures (en/figs/)
```

`Run.sh` cuts out the input (`cs_z.txt`, `cs_rw.txt`, `cs_mask.txt`) with `make_cascade.py`, runs the four
configurations and then judges with `Check_cascade.py`. There is no comparison with a reference; `Check_cascade.py` alone
decides pass or fail. `Run_MPI.sh N` applies the same criteria.

| File | Contents |
|---|---|
| `make_cascade.py` | Cut-out (`python3 make_cascade.py z` etc. write the input to standard output) and the constants of the inflow, probes, transect and configurations |
| `param_c2.txt` to `param_c4.txt` | Parameters of the four configurations |
| `Check_cascade.py` | Criteria (items 1 and 2, and the recorded items) |
| `Fig.py` | Figures 1 and 2 |
| `result_<configuration>/H9999.txt`, `V9999.txt` | Largest depth and largest speed over the run |
| `result_<configuration>/fluxes/flux0001.csv` | Discharge at the downstream transect |
| `result_<configuration>/probes/probe0001.csv` to `probe0004.csv` | Probes 1 to 4 |

## Related documents

- [The cap on the edge depth toward higher ground](../../../docs/en/users_guide/dry_head_cap.md) — the formula of 3
  (§3), 4 (§4.1), 2 (§5.2) and its limitation (§5.3), reproducing earlier results (§7)
- [Advection schemes](../../../docs/en/users_guide/advection.md) §4.4 — the treatment of the lateral faces
  `f_advection_lateral` and the set of four values
- developer.md §110.29 (comparison of ways to count running up), §110.30 (the rule that counts entering supercritical
  flow by the specific energy of critical flow, and this test), §113.9 (the corrections of the four-value rules, and the
  comparison of the discharge fluctuation in this test)
- [test/chutepool](../../chutepool/en/README.md) — supercritical flow after a drop hitting a high slope in front of it
  (why supercritical flow is counted this way)
- [test/bankspill](../../bankspill/en/README.md), [test/bankcap](../../bankcap/en/README.md) — onset of spilling from
  a subcritical channel onto the banks
- [test/stairbank](../../stairbank/en/README.md) — a one-cell-wide channel diagonal to the grid with high cells beside
  it (why 4 exists)
- [test/chichibu](../../chichibu/en/README.md) — the regression case the terrain comes from

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Bernoulli's theorem and head loss, specific energy and critical flow)
