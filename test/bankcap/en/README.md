# test/bankcap — Channel water below the bank does not climb onto a thinly wet bank (check of f_dry_head_cap)

> English mirror of test/bankcap/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This check confirms that, when the water level of an incised channel is 1.0 m below the bank, the channel water does not
climb onto a thinly wet bank. The rule under test caps the edge depth toward higher ground by the energy head
(`f_dry_head_cap` of `&list_enc`; [The cap on the edge depth toward higher ground](../../../docs/en/users_guide/dry_head_cap.md)).
It also confirms that, when the channel water level crosses the height of the bank, the discharge does not flip back and
forth every step at the threshold of the cap, and that water gets from the channel onto the floodplain once the level is
above the bank.

With the default 4, and with 2 and 3, the film on the bank does not grow beyond 2 cm. With 1, which does not cap toward a
wet receiver, channel water climbs and the depth in the bank row reaches 15 cm. In the configurations where the water
level crosses the bank, the largest step-to-step second difference of the discharge is 0.69 m³/s with 2 and 0.002 m³/s
with 3 and 4 (tolerance 2.0 m³/s).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, cross-section and inflow](figs/setup.webp)

**Figure 1** Setup. (a) Plan. An incised channel between a floodplain to the north and a plateau to the south receives
its discharge at the west end. The thick line is the bank line whose crossing discharge is recorded every step; the dots
are the cells whose water level and depth are recorded every step. (b) Cross-section. The energy head of the channel
water is 0.62 m short of the bank. (c) Inflow at the west end.

| Item | Value |
|---|---|
| Domain | 400 m × 80 m (80 × 16 cells, Δx = Δy = 5 m) |
| Channel | 20 m wide (4 cells), slope 0.002 (higher in the west), n = 0.03 |
| Floodplain (8 northern rows) | bed + 3.5 m, n = 0.05. The wet configurations start with a 2 cm film |
| Plateau (4 southern rows) | bed + 7 m |
| Inflow | segment inflow of 137.3 m³/s at the west end (uniform depth 2.50 m). In the crossing configurations it rises to 330 m³/s in 10 minutes and returns in 10 minutes |
| Downstream end | free outflow at the east edge |
| Initial state | uniform depth and uniform-flow velocity in the channel |
| Time | Δt = 0.2 s. 15 minutes for the wet- and dry-bank configurations, 30 minutes for the crossing configurations |
| Output | maps of depth and speed every 5 minutes. The crossing configurations write maps of depth, and record the line and cells of Figure 1 (a) every step |

There are 11 configurations. The columns are the values of `f_dry_head_cap`, and the numbers are the configuration
numbers (the same as in the headings of the parameter files). `wet2` stands for `param_wet2.txt` and `result_wet2/`.

| Situation | 1 | 2 | 3 | 4 (default) |
|---|---|---|---|---|
| Wet bank (2 cm film) | 2 `wet1` | 1 `wet2` | 6 `wet3` | 9 `wet4` |
| Dry bank | 4 `dry1` | 3 `dry2` | 7 `dry3` | 10 `dry4` |
| Water level crossing the bank | — | 5 `cross` | 8 `cross3` | 11 `cross4` |

Every configuration states the switches of the advection term explicitly. The column of 4 uses the default combination
(`f_advection_donor`, `f_advection_bend`, `f_advection_lateral` = 4, 2, 2); the other columns use 3, 1, 1.

## Theory

**Uniform flow in the channel.** The Manning uniform depth and velocity of a channel of width $`B`$ are as
follows[^chow59]. In the dry-bank configurations the channel depth should equal this uniform depth.

```math
h_n = \left(\frac{n\,Q}{B\sqrt{S}}\right)^{3/5} = 2.50\ \mathrm{m},
\qquad
V_n = \frac{Q}{B\,h_n} = 2.75\ \mathrm{m/s}
```

**Energy head and the bank.** Water cannot climb onto ground above its own energy head (the Bernoulli
relation[^chow59]). The energy head of the channel water is 0.62 m below the bank, so the channel water should not climb
onto the bank.

```math
\eta + \frac{V_n^2}{2g} = z_b + 2.50 + 0.38\ \mathrm{m} \;<\; z_{\mathrm{bank}} = z_b + 3.50\ \mathrm{m}
```

$`z_b`$ is the channel bed. The flow is parallel to the bank, so it has no velocity component toward the bank. With the
8-direction connections, however, the edges running diagonally toward the bank row also carry the flow component
$`V\cos 45^\circ`$. Its velocity head is $`V^2/4g`$: 0.19 m at the uniform-flow velocity, and 0.41 m at 4.0 m/s, the
channel velocity in the crossing configurations when water starts to get onto the bank.

**The cap.** In the discretisation, the edge depth $`h_e`$ toward the cell the flow is heading for (the receiver) is
limited to the amount by which the energy head of the sender exceeds the bed of the receiver. $`\eta_s`$ is the water
level of the sender, $`u_n`$ the normal velocity on the edge, and $`z_r`$ the bed of the receiver.

```math
h_e \leftarrow \min\!\left(h_e,\ \max\!\left(\eta_s + \frac{u_n^2}{2g} - z_r,\ 0\right)\right)
```

An edge capped to 0 also gets zero velocity. The values differ in which edges are capped and in how the velocity head
is taken. All of them are ENCflow's own rules.

| Value | Edges capped | Velocity head |
|---|---|---|
| 1 | edges toward a dry receiver | velocity of this edge |
| 2 | as 1, and also edges toward a wet receiver whose bed is above the water level of the sender; a transition joins the two sides of the threshold | velocity of this edge |
| 3 | climbing edges (the bed of the receiver is above the bed of the sender), whether the receiver is dry or wet | the larger of the velocity of this edge and that of the flow entering the sending cell |
| 4 (default) | as 3 | as 3, but the speed of the entering flow is limited by the mean velocity of the sending cell projected on the edge |

With 1, a thinly wet bank cell is not capped. The edge depth of the continuity equation goes back to the mean of the two
sides (the mean of the deep channel and the thin film). The diagonal edges get a normal velocity from the mean of the
velocities of the channel cell and the bank cell, so channel water below the bank climbs onto it. This check uses 1 as
a control that confirms that item 1 can tell the difference.

**The transition of 2.** When 2 caps toward a wet receiver, the cap is relaxed while the water level of the sender is
just below the bed of the receiver. When the bed of the receiver is $`d = z_r - \eta_s`$ above the water level of the
sender, the edge depth is as follows.

```math
h_e \leftarrow \max\!\left(\max\!\left(\frac{u_n^2}{2g} - d,\ 0\right),\ h_e - \frac{\kappa\,d}{|u_n|\,m_s}\right),\qquad \kappa = \frac{1}{4}
```

The first term is the cap above. The second term joins no cap ($`d = 0`$) and the first term: it reduces the unit-width
discharge $`|u_n| h_e`$ by $`\kappa d / m_s`$. $`m_s`$ converts the unit-width discharge of this edge into the change in
depth of the sender over one step ($`l_k \Delta t / (\Delta x \Delta y)`$ of the continuity equation, divided by the
porosity and the plan-area ratio of the channel).

- Without the transition, the cap switches on and off every few steps while the water level is at the height of the bed
  of the receiver.
- The width of the transition is proportional to the Courant number normal to the edge, and the rule converges to the
  first term alone as the time step is reduced.
- $`\kappa = 1/4`$ keeps the one-step response of the water level from crossing the threshold even when four edges
  lead to receivers of the same height.

**The caps of 3 and 4.** 3 caps the edge depth of a climbing edge by the following value. It has no transition.

```math
h_e \leftarrow \min\!\left(h_e,\ \max\!\left(w\,h_\mathrm{harm},\ \sigma + v_h,\ 0\right)\right),\qquad
\sigma = \eta_s - z_r,\qquad
v_h = \max\!\left(\frac{u_n^2}{2g},\ v_a\right)
```

```math
v_a = \begin{cases} u_a^2/2g & (u_a^2 \le g\,h_s) \\ \tfrac{3}{2} h_c - h_s & (u_a^2 > g\,h_s) \end{cases},\qquad
h_c = \left(\frac{u_a^2 h_s^2}{g}\right)^{1/3},\qquad
h_\mathrm{harm} = \frac{2 h_s h_r}{h_s + h_r},\qquad
w = \min\!\left(\max\!\left(\frac{\sigma}{h_r},\ 0\right),\ 1\right)
```

- $`u_a`$ is the speed of the flow entering the sending cell along the same line (the unit-width discharge of the edge
  one step upstream divided by the depth of the sender).
- $`v_a`$ is its velocity head. For a supercritical flow it is the specific energy of the critical flow of the same
  discharge, $`\tfrac{3}{2}h_c`$, minus the depth of the sender ($`h_c`$ is the critical depth).
- The first term is a floor for submerged steps (the harmonic mean of the depths on both sides when the water level of
  the receiver is at or below that of the sender).

Because it uses the velocity head of the entering flow, which has a value even while the edge is closed, water starts to
enter shallowly when the energy head of the sender reaches the bed of the receiver, and the amount grows continuously
with the water level.

4 limits the speed $`u_a`$ of the entering flow from above by the component, along the edge, of the mean unit-width
discharge $`(M, N)`$ of the sending cell. $`(n_x, n_y)`$ is the unit vector along the edge (from the sender to the
receiver).

```math
u_a \leftarrow \min\!\left(u_a,\ \frac{\max(M\,n_x + N\,n_y,\ 0)}{h_s}\right)
```

The full definitions and the trade-offs of each value are in §3, §4.1 and §5 of the
[guide](../../../docs/en/users_guide/dry_head_cap.md).

**What the crossing configurations are compared with.** They have no analytic solution. Instead, items 8 to 10 confirm
that the discharge does not flip back and forth every step, that water gets from the channel onto the floodplain once
the water level is above the bank, and that no water gets onto the bank while the water level is well below it.

| Symbol | Meaning | Unit |
|---|---|---|
| $`Q`$, $`B`$ | channel discharge (137.3) and width (20) | m³/s, m |
| $`n`$, $`S`$ | Manning roughness of the channel (0.03) and bed slope (0.002) | s/m^(1/3), — |
| $`h_n`$, $`V_n`$ | uniform depth and velocity of the channel | m, m/s |
| $`g`$ | gravitational acceleration (9.8) | m/s² |
| $`\eta`$, $`\eta_s`$ | water level, water level of the sender | m |
| $`z_b`$, $`z_{\mathrm{bank}}`$, $`z_r`$ | channel bed, bank, bed of the receiver | m |
| $`h_e`$ | edge depth (the depth that carries the discharge in the continuity equation) | m |
| $`u_n`$ | normal velocity on the edge | m/s |
| $`d`$ | bed of the receiver − water level of the sender | m |
| $`\kappa`$, $`m_s`$ | coefficient of the transition of 2 (1/4), and the factor converting a unit-width discharge into the one-step change in depth of the sender | —, s/m |
| $`\sigma`$ | water level of the sender − bed of the receiver (thickness of the water going over) | m |
| $`v_h`$, $`v_a`$ | velocity head, share of the entering flow | m |
| $`u_a`$, $`h_c`$ | speed of the flow entering the sending cell, its critical depth | m/s, m |
| $`h_s`$, $`h_r`$, $`h_\mathrm{harm}`$ | depths of the sender and the receiver, their harmonic mean | m |
| $`M`$, $`N`$ | mean unit-width discharge of the sending cell (components along the two grid directions) | m²/s |

## Pass criteria

$`h_f`$ = 0.02 m is the initial film. $`Q_t`$ is the discharge across the bank line at each step, and it is
<strong>positive from the floodplain to the channel</strong> (a flux transect counts flow passing to the right of the walk from
its start R to its end L as positive; this line runs from R in the west to L in the east, so southward flow is positive;
"Flux transects" in [Measurement](../../../docs/en/users_guide/record.md)). $`\delta_t`$ is the bed of the bank cell
(40, 8) minus the water level of the channel cell next to the bank (40, 9).

**1 to 3. No climbing onto the wet bank** (wet2, wet3, wet4). $`h_b^{\max}`$ is the largest depth in the bank row
(row 8) over the run, $`h_b^{\mathrm{end}}`$ the largest depth in the bank row at the end, and $`V_k`$ the volume of
water on the floodplain at the $`k`$-th output. Item 1 requires that the film does not grow (tolerance 0.1 mm), item 2
that the film drains into the channel, and item 3 that the floodplain volume does not grow from one output to the next.

```math
h_b^{\max} \le h_f + 10^{-4}\ \mathrm{m},
\qquad
h_b^{\mathrm{end}} < \frac{h_f}{2},
\qquad
V_{k+1} \le V_k
```

**4. Control: 1 climbs** (wet1). This confirms that item 1 can tell the difference.

```math
h_b^{\max} > 2\,h_f
```

**5 and 6. The dry bank stays dry, and the channel is uniform** (dry1 to dry4). $`h_{fp}^{\max}`$ is the largest depth
on the floodplain (rows 1 to 8) over the run, and $`\bar h_{ch}`$ the channel depth at the end (rows 9 to 12, averaged
over x = 100 to 300 m).

```math
h_{fp}^{\max} = 0,
\qquad
\left|\frac{\bar h_{ch}}{h_n} - 1\right| < 0.01
```

**7. On a dry bank 1, 2 and 3 give the same result** (`Run.sh`). The depth and speed outputs and `Log.txt` of dry1 and
dry2, and of dry2 and dry3, are byte-identical. Toward a dry receiver 1 and 2 are the same rule, and for flow parallel
to the bank 3 gives the same values as 2.

**8. The discharge does not flip back and forth every step** (cross, cross3, cross4). The first 60 seconds of transient
are excluded. The tolerance of 2.0 m³/s is about a tenth of the jumps of a rule that flips at the threshold (17 to
36 m³/s per step; developer.md §108.9).

```math
\max_{t \ge 60\ \mathrm{s}} \left|Q_{t+1} - 2Q_t + Q_{t-1}\right| < 2.0\ \mathrm{m^3/s}
```

**9. Water gets from the channel onto the floodplain while the water level is above the bank** (the same runs).
$`V_{\mathrm{load}}`$ is the discharge in the loading (negative) direction, summed over the steps with
$`\delta_t < 0`$; $`\Delta t_t`$ is the record interval (one step).

```math
V_{\mathrm{load}} = \sum_{\delta_t < 0} \max\left(-Q_t,\ 0\right)\Delta t_t > 400\ \mathrm{m^3}
```

If the cap stayed closed after the water level rose above the bank, no water would get onto the floodplain and
$`V_{\mathrm{load}}`$ would be 0. The 400 m³ is a regression lower bound set at about half of the smallest value of the
three configurations (771 to 859 m³). The flow from the floodplain back to the channel (positive) in the same period is
not judged: it runs down toward lower ground, so it does not use a climbing edge, where the cap applies.

**10. No water gets onto the bank while the water level is well below it** (the same runs). $`h_{b,t}`$ is the depth in
the bank cell (40, 8) and $`m`$ the margin.

```math
\max_{t < t_m} h_{b,t} \le h_f + 10^{-4}\ \mathrm{m},
\qquad
t_m = \min\{\, t : \delta_t < m \,\}
```

The margin is 0.3 m for 2 and 3, and 0.41 m for 4. 0.41 m is the upper limit of the velocity head counted by the cap of
4 (the velocity head of the component of the channel flow along a diagonal edge; see Theory): while the water level is
lower than this, the counted energy head does not reach the bank. 0.3 m is a regression bound set at the water level
at which the depth in the bank cell exceeds the initial film with 3 (0.29 m below the bank).

## Results

![Results: wet and dry banks](figs/result_bank.webp)

**Figure 2** Wet- and dry-bank configurations. (a) Largest depth in the bank row over the run. (b) Water on the
floodplain; 2, 3 and 4 overlap. (c) Channel depth at the end (mean of the 4 channel rows) divided by the uniform depth.
The grey band is the tolerance of item 6 and the yellow band the averaging window.

| Item | Configurations | Value | Result |
|---|---|---|---|
| 1 | wet2, wet3, wet4 | largest depth in the bank row 0.0200 m (the initial film) | pass |
| 2 | same | depth in the bank row at the end 0.0041, 0.0041, 0.0039 m | pass |
| 3 | same | floodplain volume 320.0 → 237.9 → 204.6 → 179.1 m³ (wet4: 204.5 → 179.0) | pass |
| 4 | wet1 | largest depth in the bank row 0.1538 m, 0.0042 m at the end | pass |
| 5, 6 | dry1 to dry4 | largest depth on the floodplain 0, channel depth 2.5006 m (dry4: 2.5005 m; 1.0002 times the uniform depth) | pass |
| 7 | dry1, dry2, dry3 | the 12 depth and speed outputs and `Log.txt` are byte-identical | pass |

- With 1, channel water climbs onto the bank within the first 5 minutes, and the largest depth in the bank row reaches
  12 to 15 cm everywhere except the upstream column. This water cannot physically climb: its energy head does not
  reach the bank. It later drains into the channel and is 0.4 cm at the end.
- With 2, 3 and 4 the depth in the bank row does not exceed the initial 2 cm. The film drains into the channel and is
  0.4 cm at the end.
- The dry-bank configurations match the uniform depth along the whole channel.

![Results: water level crossing the bank](figs/result_cross.webp)

**Figure 3** Configurations in which the water level crosses the bank. (a) Water level of the channel cell next to the
bank minus the bank level. The grey band is the margin of item 10. (b) Depth in the bank cell. The dots mark when the
water level reaches the lower edge of the margin. (c) Discharge across the bank line; positive is the direction from the
floodplain back to the channel, and the shaded area is the volume loaded in item 9. (d) Step-to-step second difference of the discharge (maximum over each 5 s). The yellow
band is the period in which the water level is above the bank with 2.

| Item | cross (2) | cross3 (3) | cross4 (4) | Result |
|---|---|---|---|---|
| 8 largest second difference | 0.693 m³/s (414.6 s) | 0.002 m³/s (1,021.8 s) | 0.002 m³/s (1,010.4 s) | pass |
| 9 volume loaded while the water level is above the bank | 858.9 m³ (477 to 1,021 s) | 771.1 m³ (457 to 996 s) | 790.0 m³ (477 to 987 s) | pass |
| 10 largest depth in the bank cell before the margin is reached | 0.0200 m (up to 321 s) | 0.0200 m (up to 339 s) | 0.0200 m (up to 293 s) | pass |

- With 2, the depth in the bank cell jumps from 0.7 cm to 25 cm within 8 seconds after 445 s, when the water level
  reaches 0.09 m below the bank (Figure 3 (b)).
  - For about 2 minutes, from 398 to 511 s, the discharge swings by 0.1 to 0.7 m³/s every step (Figure 3 (d)). This is
    within the tolerance of 2.0 m³/s.
- With 3 and 4, water starts to get onto the bank cell at 334 and 337 s, when the water level reaches 0.31 and 0.33 m
  below the bank (the depth exceeds the initial film of 2 cm at 344 and 348 s, 0.29 and 0.30 m below the bank).
  - The water on the bank grows continuously with the water level, and the step-to-step second difference of the
    discharge stays at 0.002 m³/s or less.
  - Water gets onto the bank before the water level reaches it because the cap counts the velocity head of the flow
    component along the diagonal edges (0.41 m at the channel velocity of 4.0 m/s at that time; see Theory).
- In every configuration, the discharge across the bank line is negative until about 600 s, with up to 8 to 10 m³/s
  getting onto the floodplain. Afterwards it is positive, with up to 14 to 17 m³/s returning to the channel
  (Figure 3 (c)).
  - Most of the water on the floodplain gets there outside this line (x < 100 m and x > 300 m). From 300 to 600 s
    the water on the whole floodplain grows by 5,700 to 6,500 m³, while the net amount crossing this line onto the
    floodplain is 1,000 to 1,340 m³.
  - The volume counted by item 9, loaded while the water level is above the bank (771 to 859 m³), is 13 to 17 % of the
    volume returning in the same period (5,040 to 5,780 m³). Water also gets onto the floodplain while the level is
    below the bank: 194 m³ with 2, and 570 and 557 m³ with 3 and 4 (the Limitations section explains why 3 and 4 load
    early).
- At the peak, the channel water level is 0.37 to 0.43 m above the bank and the depth in the bank cell is 0.49 to
  0.58 m.

## Limitations

- In the wet-bank configurations the channel depth is not uniform with any value (Figure 2 (c)).
  - At the end the depth falls from 2.49 m at the upstream end to 2.24 m at the downstream end, and the mean over
    x = 100 to 300 m is 2.42 m (2.40 m with 4).
  - This is shallower than the 2.50 m of the dry bank, and the water surface falls toward the free outflow at the
    downstream end. The cause has not been investigated (developer.md §110). It is outside the pass criteria.
- The channel flow is parallel to the bank. Spilling into a bank ahead of the flow is covered by
  [test/bankspill](../../bankspill/en/README.md).
- With 3 and 4, water gets onto the bank before the water level reaches it, by the velocity head of the flow component
  along the diagonal edges, even for flow parallel to the bank (from 0.3 m below the bank in this setup). A real flow
  with no velocity component toward the bank should not get onto it until the water level is above the bank. This
  comes from the flow component carried by the diagonal edges of the 8-direction connections; item 10 only bounds
  the amount from above.
- While the water level is above the bank, the water surface in the bank row stays higher than that of the channel
  cell next to it (at 600 and 900 s over x = 100 to 300 m: 0.20 to 0.30 m with 2, 0.09 to 0.24 m with 3 and 4). The
  floodplain water returns to the channel with this step kept. Why the step remains has not been investigated. It is
  outside the pass criteria.
- Item 9 looks only at the volume crossing the bank line (x = 100 to 300 m). Most of the water on the floodplain gets
  there outside this line, and the loading outside the line is not judged.
- Item 10 checks whether the depth in the bank cell exceeds the initial film (2 cm). By the time the margin is reached
  the film has drained to 0.6 cm, so growth of up to 1.4 cm before then goes unnoticed. With 3 the depth starts to grow
  before the margin is reached (0.31 m below the bank).
- The width of the transition of 2 is proportional to the normal velocity and the time step. In deep, fast channels on
  real terrain or with large time steps it has reached tens of centimetres, and over 1 m in a narrow channel given a
  width (§5.2 of the [guide](../../../docs/en/users_guide/dry_head_cap.md)).
- There is only one grid, time step and bank height.
- The discharge is recorded with 4 decimals, so changes below 1e-4 m³/s cannot be read.

## How to run

```
make
./Run.sh            # serial (11 runs, about 30 seconds)
./Run_MPI.sh 2      # MPI (the boundary between the bank row and the channel becomes a band boundary)
python3 Fig.py      # draws Figures 1 to 3 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

There is no comparison with a reference. Pass or fail is decided by `Check_bankcap.py` and by the byte comparison in
`Run.sh` (item 7). How to reproduce cases computed with the earlier defaults (1, 2 and 3) is in §7 of the
[guide](../../../docs/en/users_guide/dry_head_cap.md).

| File | Contents |
|---|---|
| `make_bankcap.py` | generates the ground, roughness and initial depth; shares its constants with `Check_bankcap.py` and `Fig.py` |
| `param_wet2.txt` and 10 others | parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | generate the inputs, run the 11 configurations, judge |
| `Check_bankcap.py` | items 1 to 6 and 8 to 10 |
| `Fig.py` | Figures 1 to 3 |
| `result_<configuration>/` | results. The crossing configurations record every step in `probes/` and `fluxes/` |

## Related documents

- [The cap on the edge depth toward higher ground](../../../docs/en/users_guide/dry_head_cap.md) — the rule, the
  differences between the values, limits, reproducing earlier results
- [Advection schemes](../../../docs/en/users_guide/advection.md) §4.4 — the three switches of the advection term used
  together with the cap
- [Shallow water flow computation](../../../docs/en/users_guide/swflow.md) — parameters of `&list_enc`
- [Measurement](../../../docs/en/users_guide/record.md) — probes and flux transects (the sign of the discharge)
- developer.md §68.16 (cap toward a dry receiver), §108 (extension to wet receivers and the transition), §110.24 (3),
  §112.11 and §113 (4), §50.9 (how the problem was found in the example bridge_wood_jam)
- [test/bankspill](../../bankspill/en/README.md) — spilling into a hollow in a bank ahead of the flow
- [examples/bridge_wood_jam](../../../examples/bridge_wood_jam/en/README.md) — backwater from driftwood caught on a
  bridge, and the flooding that bypasses it

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Uniform flow by the Manning formula, and open channels treated with the specific energy and the energy head.)
