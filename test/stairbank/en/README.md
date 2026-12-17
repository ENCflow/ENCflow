# test/stairbank — a one-cell-wide channel oblique to the grid and higher cells beside it (shelves and corner cells)

> English mirror of test/stairbank/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A one-cell-wide channel oblique to the grid (8-connected, the same type as a D8 flow line) has cells 10 m above the
bed beside it (shelves and corner cells), onto which water spills when the water level rises, and the discharge is
raised and lowered in steps, 2,000 → 10,000 → 2,000 m³/s. The test looks at how the momentum-conservative advection
term treats cells beside the channel that are wet but hardly flowing
([Advection schemes](../../../docs/en/users_guide/advection.md) §4.4,
[One-cell-wide channels and the upwind donors of the advection term](../../../docs/en/users_guide/advection_donor.md)).
With the combination of four values (`f_advection_donor = 4`, `f_advection_bend = 2`, `f_advection_lateral = 2`,
`f_dry_head_cap = 4`; the default) it judges that the depths on the rising and falling stages agree, that the maximum
velocity in the domain does not exceed that of the walls-only channel, and that no water gets onto wall cells. The
results with the combination of the old values (3, 1, 1, 3) are recorded as limits of those rules.

A channel whose banks are walls only is steady, balances mass and has the same depth on the rising and falling
stages with either combination. In the channels with shelves or corner cells, the combination of the four values has
a largest rising−falling difference of 0.30 m and a maximum velocity 0.79–0.97 times that of the walls-only
channel. With the combination of the old values, the staircase channel with shelves stays at 10.37 m after the
discharge is lowered to 2,000 m³/s, even when held for 90 minutes (the walls-only channel has 6.60 m), so it has two
depths at the same discharge; the channel with two corner cells oscillates violently (standard deviation of the
discharge 1,222 m³/s), its maximum velocity reaches 2.1 times that of the walls-only channel, and water gets onto
wall cells 60 m above the bed. The backwater caused by corner cells remains with the four values too, as depths
1.9–4.9 m greater than in the walls-only channel.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plans of the three shapes and the imposed discharge](figs/setup.webp)

**Figure 1** Setup. (a) Staircase channel (`zs`; `zw` is the shape without shelves), (b) diagonal channel (`ds`;
`dw` is the shape without shelves), (c) channel with a single stair (`sab`; `sw` has no corner cells and `sa` only A).
Blue cells are the one-cell-wide channel, light brown cells are shelves and corner cells (bed + 10 m), and dark brown
cells are walls (bed + 60 m). The discharge is given in the second channel cell from the upstream end (■), and the
east side is a free outflow. The depth is taken in the ● cell, and the discharge on the dashed transect (the east
boundary of that column). (d) Imposed discharge. Depth and discharge are averaged over the yellow windows (the last
10 minutes of each stage).

![Setup: close-up of the stair and a cross-section](figs/setup_step.webp)

**Figure 2** (a) Close-up of the channel with a single stair. The channel cell before the stair is called P and the
cell just after it Q. Corner cell A is north of P (= west of Q), and B is east of P (= south of Q). A is "the
neighbour on the upstream side of the line" of the edge leaving Q eastward, and B lies "straight ahead on the line"
of the edge entering P eastward. (b) North–south cross-section of the staircase channel with shelves (`zs`) at the
column of the transect. The shelves are 10 m above the bed of the nearest channel cell.

| Item | Value |
|---|---|
| Grid | Δx = Δy = 50 m. 51 × 8 to 66 × 33 cells depending on the shape (table below) |
| Bed | 400 − 0.0065 s m at the distance s along the course from the upstream end at 400 m (slope 0.0065) |
| Cells that are not channel | from the bed of the nearest channel cell (the lower bed when equally near): walls + 60 m (water does not reach them), shelves and corner cells + 10 m |
| Roughness | 0.04 in channel cells, 0.05 elsewhere |
| Discharge | source in the second channel cell from the upstream end. 2,000 → 4,000 → 6,000 → 8,000 → 10,000 → 8,000 → 6,000 → 4,000 → 2,000 m³/s, 30 minutes each (including 5 minutes of change; only the last 2,000 m³/s lasts 90 minutes) |
| Downstream end | free outflow through the east side |
| Initial state | dry channel |
| Time step, duration | Δt = 0.75 s, 330 minutes |
| Output | probes and transects every 30 seconds. Depth fields at the end (330 minutes) and the maximum over the run (H9999) |

The last stage is long because the water on the shelves takes about an hour to drain back into the channel. The inputs
are made by `make_stairbank.py`.

| Shape | Grid | Course | Beside the channel |
|---|---|---|---|
| `zw` | 66 × 31 | staircase (8 cells eastward at the entrance, east and northeast alternating 24 times, 8 cells at the exit) | walls only |
| `zs` | 66 × 33 | same | all 8 neighbours of the channel cells are shelves |
| `dw` | 52 × 41 | diagonal (8 cells at the entrance, 34 cells to the northeast, 8 cells at the exit) | walls only |
| `ds` | 52 × 43 | same | shelves |
| `sw` | 51 × 8 | a single stair (24 cells east, 1 cell northeast, 24 cells east) | walls only |
| `sa` | 51 × 8 | same | only corner cell A is open |
| `sab` | 51 × 8 | same | corner cells A and B are open |

There are 14 configurations: the 7 shapes × 2 combinations of rules. A configuration with the combination of the old
values has the name of the shape itself (`zs`); one with the combination of the four values has a 4 appended (`zs4`).
Every configuration states all four switches (none depends on the defaults).

| Combination | `f_advection_donor`, `f_advection_bend`, `f_advection_lateral`, `f_dry_head_cap` | Checks |
|---|---|---|
| old values (`zw` etc.) | 3, 1, 1, 3 | walls-only shapes judged (items 1–3); shapes with shelves or corner cells recorded (items 4–7) |
| four values (`zw4` etc.) | 4, 2, 2, 4 (default) | walls-only shapes (items 1–3, 8); shapes with shelves or corner cells (items 9–11) |

The depth is taken in a channel cell in the middle of the course for `zw`, `zs`, `dw` and `ds`, and in the cell Q
just after the stair for `sw`, `sa` and `sab`. Other probes are in the cells at 1/3 and 2/3 of the course in the
staircase and diagonal shapes, and in the cells 4 upstream of the stair, just before it, 1 and 3 downstream of it and
in the corner cells in the single-stair shapes. The transect crosses the whole column of the cell where the depth is
taken from south to north.

## Theory

**What the results are compared with.** The depth in an oblique one-cell-wide channel has no analytical solution (it
is set by the passage widths of the grid and the rules of the advection term). This test compares the results with
four physical properties.

- In a steady flow, the depth at a given discharge does not depend on whether the discharge was raised or lowered to
  it (each stage is long enough to become steady).
- When the flow is steady, the discharge through a transect equals the imposed discharge (mass conservation).
- Opening cells beside the channel adds to the flow section, so the depth and velocity at a given discharge should not
  exceed those of the walls-only channel.
- Water cannot climb higher than the energy head of the flow. The wall height of 60 m is well above the sum of the
  depth and velocity head of the flow, so if a wall cell gets wet, energy has been gained in the computation.

```math
z_b + h + \frac{V^2}{2g} \ < \ z_b + 60\ \mathrm{m}
```

**The artificial brake caused by cells beside the channel.** The momentum-conservative advection term counts the
momentum carried by the water passing the faces of the control volume around an edge e
([Advection schemes](../../../docs/en/users_guide/advection.md) §4.2; the idea of the conservative form follows
Stelling and Duinmeijer[^sd03]).

```math
A_e = -\,\frac{\ell_m}{\bar h_e}\left[
\frac{q_n\,(\bar u_n - u_e) - q_c\,(\bar u_c - u_e)}{L_k}
+ \frac{q_{t+}\,(\bar u_{t+} - u_e) + q_{t-}\,(\bar u_{t-} - u_e)}{W_k}
\right]
```

The flux $`q_c`$ of the streamwise face c is all the water entering the face cell, and its upwind value
$`\bar u_c`$ is taken from the link on the upstream side of the line k of the edge. At a stair of a one-cell-wide
channel, most of the water at the face comes through a diagonal link, and the link on the upstream side of the line
leads only to a bank or a corner cell (A → Q in Figure 2 (a)). If that cell is wet and slow
($`\bar u_c \approx 0`$), $`q_c\,u_e`$ remains inside the brackets, and the edge decelerates at the rate
$`\ell_m q_c u_e/(\bar h_e L_k) \approx u_e^2/L_k`$. Hardly any water comes from A, so this deceleration exists only in
the computation. With the combination of the old values, three things add up.

- If the cell on the upstream side of the line is wet and at least a tenth as deep as the face cell, its slow velocity
  is applied to the whole discharge passing the face (`f_advection_donor = 3`). The brake strengthens as the water
  deepens, so two depths arise at the same discharge (`zs`, `sa`).
- An edge leaving a corner cell has a wall on the upstream side of its line, so no inertia is counted for it. It flows
  at the velocity set by the water-surface slope and friction alone, so once water starts circulating among the two
  corner cells and the channel cells, the velocity rises without the bound set by energy (`sab`).
- A diagonal link of the staircase is narrower, so its velocity is 1.41 times that of the channel. The cap on the edge
  depth of climbing edges (`f_dry_head_cap = 3`) counts this velocity as it is in the velocity head, so water gets onto
  a shelf lying ahead of the diagonal link before the water level reaches it
  ([The cap on the edge depth toward higher ground](../../../docs/en/users_guide/dry_head_cap.md) §4.1).

The two depths of the staircase channel with shelves (`zs`) appear with any of `f_advection_lateral = 0`,
`f_advection_donor = 0` and scheme 1. They come from the basic way the momentum-conservative form takes the upwind
value: the velocity of a wet neighbouring cell is applied to the whole discharge of the face. The oscillation with two
corner cells (`sab`) stops with `f_advection_lateral = 0`, but the backwater just after the stair (4 m deeper than with
walls only at 8,000 m³/s) and a large maximum velocity (29.8 m/s) remain (the values in this paragraph come from runs
outside the configurations of this test; developer.md §112.1 and §112.2). The ups and downs of the transect discharge
at high discharge on the 50 m grid of the Chichibu basin with the combination of the old values come from the same
mechanism (developer.md §111.14; they do not appear with the default four values, developer.md §114.7).

**The rules of the four values.** Each changes the following. All are rules of ENCflow's own
([Advection schemes](../../../docs/en/users_guide/advection.md) §4.4, developer.md §102, §110.25 and §113).

| Switch | Value | Treatment |
|---|---|---|
| `f_advection_donor` | 3 | when the actual flow of the donor on the upstream side of the line is below ε times the largest inflow into the face cell and its depth is also below ε times that of the face cell, the upwind value is moved toward $`u_e`$ (neutral; ε = 0.1) |
| | 4 | the flux of the face is split into the streams of the links entering it, and the velocity of the link on the upstream side of the line is applied only to the streams that link represents |
| `f_advection_bend` | 1 | the inertia of the edge just after a bend is counted with the value along the inflow path |
| | 2 | in addition to 1, for the part where no inertia is counted, the acceleration from the arrival speed of the water is counted by an advection term that conserves the energy head |
| `f_advection_lateral` | 1 | thin parallel links on the lateral faces are not used, and the deficit of a junction is counted |
| | 2 | in addition to 1, the velocity of a parallel link faster than the entering water is used with a weight reduced by the ratio of the discharges |
| `f_dry_head_cap` | 3 | the cap of a climbing edge counts the velocity head of the flow entering the sender |
| | 4 | the speed of the entering flow in 3 is limited from above by the mean velocity of the sender cell |

| Symbol | Meaning | Unit |
|---|---|---|
| $`z_b`$, $`h`$, $`V`$ | bed elevation, depth, speed | m, m, m/s |
| $`g`$ | gravitational acceleration (9.8) | m/s² |
| $`A_e`$ | advection term of edge e | m/s² |
| $`u_e`$ | velocity of edge e | m/s |
| $`q_c`$, $`q_n`$, $`q_{t\pm}`$ | unit-width discharges of the streamwise faces c and n and of the lateral faces (lateral faces positive outward) | m²/s |
| $`\bar u_c`$, $`\bar u_n`$, $`\bar u_{t\pm}`$ | upwind values of the faces | m/s |
| $`\bar h_e`$ | depth of the control volume | m |
| $`L_k`$, $`W_k`$ | length and width of the control volume | m |
| $`\ell_m`$ | effective inertia coefficient | — |
| $`Q_n`$ | imposed discharge of stage n | m³/s |
| $`\bar h_{n,k}`$, $`\Delta h_{n,k}`$ | mean and range (maximum − minimum) of the depth at probe k over the last 10 minutes of stage n | m |
| $`\bar Q_n`$, $`\sigma_n`$ | mean and standard deviation of the transect discharge over the last 10 minutes of stage n | m³/s |
| $`V_{\max}`$ | maximum velocity in the domain (maximum over the run) | m/s |
| $`h_{\mathrm{wall}}`$ | largest of the maximum depths over the run on wall cells (cells that are neither channel nor shelf nor corner cells) | m |

## Pass criteria

`Check_stairbank.py` judges with the following inequalities from the probe depths and the transect discharge over the
last 10 minutes of each stage n (n = 1–9: 2,000↑ … 10,000 … 2,000↓). Stage n on the rising side is compared with stage
10 − n of the same discharge on the falling side (n = 1–4: 2,000, 4,000, 6,000 and 8,000 m³/s). $`V_{\max}`$ is the
maximum over the run of the maximum-velocity column of `Log.txt`, and $`h_{\mathrm{wall}}`$ is the largest value on
wall cells of the maximum depth over the run (`H9999.txt`).

**1. Steady** (the walls-only shapes `zw`, `dw`, `sw` and their 4 configurations). For all stages and all probes:

```math
\max_{n,k} \Delta h_{n,k} < 0.20\ \mathrm{m},
\qquad
\max_n \frac{\sigma_n}{Q_n} < 0.01
```

**2. Mass balance** (the same 6 configurations).

```math
\max_n \frac{\left|\bar Q_n - Q_n\right|}{Q_n} < 0.005
```

**3. The same depth on the rising and falling stages** (the same 6 configurations). For all probes:

```math
\max_{1 \le n \le 4,\ k} \left|\bar h_{n,k} - \bar h_{10-n,k}\right| < 0.02\ \mathrm{m}
```

**4–7. Records** (the shapes with shelves or corner cells `zs`, `ds`, `sa`, `sab` with the combination of the old
values; not judged). At the cell where the depth is taken: the rising − falling depth (4), the difference in depth from
the walls-only shape (`zw` for `zs`, `dw` for `ds`, `sw` for `sa` and `sab`; 4 and 6), $`\max_n \sigma_n`$ (5), and
the ratio of $`V_{\max}`$ to that of the walls-only shape and $`h_{\mathrm{wall}}`$ (7).

**8. The walls-only shapes have the same depths with the four values as with the old values** (`zw4`, `dw4`, `sw4`).
For all stages and all probes:

```math
\max_{n,k} \left|\bar h_{n,k}^{(4)} - \bar h_{n,k}^{(3)}\right| < 0.02\ \mathrm{m}
```

**9. No two depths on the rising and falling stages** (`zs4`, `ds4`, `sa4`, `sab4`). At the cell where the depth is
taken:

```math
\max_{1 \le n \le 4} \left|\bar h_{n} - \bar h_{10-n}\right| < 0.5\ \mathrm{m}
```

**10. Energy is not gained** (the same 4 configurations, compared with the 4 configuration of the walls-only shape).

```math
V_{\max} \le 1.1\,V_{\max}^{\mathrm{wall}},
\qquad
h_{\mathrm{wall}} < 0.01\ \mathrm{m}
```

**11. The discharge does not keep oscillating** (the same 4 configurations).

```math
\max_n \frac{\sigma_n}{Q_n} < 0.05
```

The thresholds of items 9–11 are regression bounds set with a margin over the present values, not values derived from
theory. The difference in depth from the walls-only shape (the backwater) is recorded as a remaining limit. There is
no comparison with a reference.

## Results

![Results: rising and falling depths and the judged values](figs/result.webp)

**Figure 3** (a)–(d) Depth at the cell where depth is examined, over the last 10 minutes of each stage. (a) Staircase
channel, (b) diagonal channel, (c) single-stair channel with only corner cell A open, (d) with A and B open. Blue is
the walls-only shape, orange the combination of the old values and green the combination of the four values; solid
lines with filled markers are rising stages, dashed lines with open markers falling stages. (e) Largest absolute
rising−falling difference in depth (item 9). (f) Ratio of the maximum velocity in the domain to that of the
walls-only shape (item 10). (g) Largest standard deviation of the transect discharge relative to the imposed
discharge (item 11). In (e)–(g), the grey bands are the tolerances, open squares the combination of the old values
(recorded) and filled circles the combination of the four values (judged).

Depth (m) over the last 10 minutes of each stage. ↑ is a rising stage and ↓ a falling stage. The three walls-only
shapes give the same values to the digits shown with the combination of the four values (the differences of item 8
are below 0.001 m), so each is shown in one row.

| Configuration | 2,000↑ | 4,000↑ | 6,000↑ | 8,000↑ | 10,000 | 8,000↓ | 6,000↓ | 4,000↓ | 2,000↓ | $`\max_n \sigma_n`$ (m³/s) | $`V_{\max}`$ (m/s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `zw`, `zw4` | 6.60 | 10.00 | 12.76 | 15.17 | 17.34 | 15.17 | 12.76 | 10.00 | 6.60 | 0 | 13.7 |
| `zs` | 8.05 | 11.97 | 12.87 | 13.78 | 14.60 | 13.78 | 12.87 | 11.97 | 10.37 | 100 | 13.9 |
| `zs4` | 6.60 | 12.20 | 13.46 | 14.58 | 15.60 | 14.58 | 13.46 | 12.22 | 6.60 | 10 | 13.3 |
| `dw`, `dw4` | 7.39 | 11.21 | 14.29 | 16.98 | 19.39 | 16.98 | 14.29 | 11.21 | 7.39 | 0 | 16.6 |
| `ds` | 7.39 | 12.47 | 13.65 | 14.46 | 15.54 | 14.46 | 13.67 | 12.54 | 7.40 | 277 | 13.8 |
| `ds4` | 7.39 | 11.91 | 14.07 | 14.71 | 15.98 | 14.72 | 14.07 | 12.21 | 7.40 | 69 | 13.2 |
| `sw`, `sw4` | 6.19 | 9.39 | 11.97 | 14.21 | 16.23 | 14.21 | 11.97 | 9.39 | 6.19 | 22 | 13.9 |
| `sa` | 6.19 | 9.39 | 19.41 | 23.59 | 27.45 | 23.60 | 19.42 | 14.73 | 6.22 | 53 | 12.7 |
| `sa4` | 6.19 | 9.39 | 13.86 | 17.75 | 21.15 | 17.75 | 13.88 | 9.39 | 6.19 | 290 | 12.9 |
| `sab` | 6.19 | 11.42 | 14.53 | 25.74 | 29.01 | 25.92 | 22.43 | 18.09 | 6.25 | 1,222 | 29.5 |
| `sab4` | 6.19 | 11.38 | 15.18 | 18.26 | 21.11 | 18.26 | 15.18 | 11.38 | 6.19 | 13 | 12.9 |

With the combination of the old values (recorded):

- **The staircase channel with shelves (`zs`) has two depths at the same 2,000 m³/s.** The walls-only channel has
  6.60 m, but after the discharge is lowered it stays at 10.37 m even when held for 90 minutes. The 8.05 m on the
  rising stage is a value while the deep state is spreading from upstream (over the last 10 minutes, the cell at 1/3
  of the path is at 10.34 m, the middle cell moves over a range of 3.9 m, and the cell at 2/3 is at 5.78 m; the mean
  transect discharge is 1,728 m³/s). At 4,000 m³/s it is also 2.0 m deeper than the walls-only channel (10.00 m).
- **The diagonal channel with shelves (`ds`) keeps oscillating at 6,000 m³/s** (standard deviation 277 m³/s; also
  269 m³/s on the falling stage).
- **One corner cell (`sa`) makes the cell just below the stair 7.4–11.2 m deeper** (6,000–10,000 m³/s). Corner cell
  A is under 9–17 m of water. At 4,000 m³/s the depths on the rising (9.39 m) and falling (14.73 m) stages differ.
- **With two corner cells (`sab`), the flow starts oscillating violently when the discharge is raised to 8,000 m³/s,
  and energy increases.** The oscillation continues until the discharge is lowered to 4,000 m³/s (the standard
  deviation of the discharge is 600 m³/s when raised to 8,000 m³/s and largest, 1,222 m³/s, at 4,000 m³/s on the
  falling stage). The maximum velocity in the domain reaches 29.5 m/s (2.12 times the 13.9 m/s of the walls-only
  channel), and water climbs onto wall cells 60 m above the bed (a run-maximum depth of 6.3 m; 0.02 m remains at the
  end of the run). That height cannot be reached with the energy head of the flow 4 cells above the stair at
  10,000 m³/s (depth 16 m + velocity head 8 m).

With the combination of the four values (judged):

- **Every shape has the same depth on the rising and falling stages** (item 9). `zs4` at 2,000 m³/s has 6.60 m on
  both the rising and the falling stage (the same as the walls-only channel). The largest difference is 0.30 m in
  `ds4` at 4,000 m³/s, where the depth still moves over the last 10 minutes of the rising stage (over a range of
  0.8 m at the cell where depth is examined and 1.9 m at the cell at 2/3 of the path).
- **Energy does not increase** (item 10). The maximum velocity is 0.79–0.97 times that of the walls-only shape, and the
  depth on wall cells is 0 m even as a run maximum.
- **Oscillation of the discharge remains, within the tolerance** (item 11). In `sa4` the transect discharge keeps
  oscillating with a standard deviation of 1.5–2.9 % of the imposed discharge (6,000–10,000 m³/s; 0.5 % or less in `sa`
  with the old values). This is the fine oscillation of `sa4` in Figure 4 (b) and (d).
- **The backwater caused by corner cells remains.** The difference in depth from the walls-only shape is +1.9–4.9 m
  in `sa4` (6,000–10,000 m³/s; 25–44 % of that with the old values) and +2.0–4.9 m in `sab4` (4,000–10,000 m³/s).
  At 4,000 and 6,000 m³/s, `sab4` (+2.0 and +3.2 m) is the same as or deeper than with the old values (+2.0 and
  +2.6 m). `zs4` is 2.2 m deeper at 4,000 m³/s and, at 10,000 m³/s, 1.7 m shallower because water also flows over the
  shelves (`ds4` is +0.7 to +1.0 m at 4,000 m³/s and −3.4 m at 10,000 m³/s).

![Results: time series of depth and discharge](figs/result_series.webp)

**Figure 4** Time series in the single-stair channel. (a), (b) Depth at cell Q just below the stair; (c), (d)
transect discharge (the black dashed line is the imposed discharge). Left is the combination of the old values and
right the combination of the four values; blue is walls only, orange only corner cell A open and green A and B open.
The means are taken over the yellow windows. `sab` with the old values keeps oscillating from the rise to 8,000 m³/s
until the discharge is lowered to 4,000 m³/s, and `sa4` with the four values oscillates finely at 6,000–10,000 m³/s.

## Limitations

- The backwater caused by corner cells remains with the combination of the four values too (compared with the
  walls-only shape, `sa4` is 1.9–4.9 m deeper at 6,000–10,000 m³/s and `sab4` 2.0–4.9 m deeper at 4,000–10,000 m³/s).
  It is the acceleration, up to the velocity of the main stream, of water that passes slowly through a corner cell and
  returns to the channel (in `sa4` at 8,000 m³/s, 5–9 % of the discharge passes through corner cell A at about 1 m/s,
  while the channel flows at 9–13 m/s; developer.md §112.11). This is a limit of counting the exchange of momentum
  between a one-cell-wide channel and the wet cells beside it by rules for each link of the grid; the values are not
  those of a real flow (the correct depth should be the same as, or shallower than, that of the walls-only channel).
- The thresholds of items 9–11 are regression bounds and do not guarantee that the depth itself is correct in the
  channels with shelves or corner cells.
- The test looks at the means over the last 10 minutes of each stage, so oscillations with periods longer than
  10 minutes and the values during the changes are not examined.
- Only one grid, bed slope, shelf height and roughness are used. Banks wetted by thin films on the shelves (rain) are
  checked by [test/wetbank](../../wetbank/en/README.md), the loss at a junction by
  [test/tjunction](../../tjunction/en/README.md), and the loss at a bend by [test/bendloss](../../bendloss/en/README.md).
- On real topography, in a pool of the 100 m grid of Chichibu (a reach of a staircase one-cell-wide channel whose
  corner cells are flooded), the water level is 2.1–2.5 m higher than in a channel whose side cells are made walls
  (four values; a run outside the configurations of this test; developer.md §113.8).

## How to run

```
make
./Run.sh            # serial (about 3 minutes for the 14 configurations)
./Run_MPI.sh 2      # MPI (for the single-stair shapes (8 rows), the band boundary passes through the rows around the stair)
python3 Fig.py      # draws Figures 1–4 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

There is no comparison with a reference. `Check_stairbank.py` judges pass or fail (the exit code of `Run.sh`).

| File | Contents |
|---|---|
| `make_stairbank.py` | constants of the shapes, discharge stages, probes and transects, and generation of the topography `sb_z_<shape>.txt`, the channel mask `sb_rw_<shape>.txt` and the settings `param_<configuration>.txt` |
| `param_<configuration>.txt` | parameters of the 14 configurations |
| `Run.sh`, `Run_MPI.sh` | input generation, runs of the 14 configurations, checks |
| `Check_stairbank.py` | judged items (1–3, 8–11) and records (items 4–7) |
| `Fig.py` | Figures 1–4 |
| `result_<configuration>/` | results. The checks read `probes/`, `fluxes/`, `Log.txt` and `H9999.txt` |

## Related documents

- [One-cell-wide channels and the upwind donors of the advection term](../../../docs/en/users_guide/advection_donor.md) — how the artificial brake works
- [Advection schemes](../../../docs/en/users_guide/advection.md) §4.2 and §4.4 — the control volume, and the rules of the four values, what has been checked and the limits
- [The cap on the edge depth toward higher ground](../../../docs/en/users_guide/dry_head_cap.md) §4.1 — `f_dry_head_cap = 4`
- developer.md §112.1 and §112.2 (isolating the causes with the combination of the old values), §112.11 (breakdown of the remaining backwater), §113 (the combination of the four values),
  §113.8 (the pool of the 100 m grid of Chichibu), §111.14 and §114.7 (ups and downs of the transect discharge on the 50 m grid of Chichibu)
- [test/wetbank](../../wetbank/en/README.md), [test/tjunction](../../tjunction/en/README.md), [test/bendloss](../../bendloss/en/README.md)

## References

[^sd03]: Stelling, G. S. and Duinmeijer, S. P. A. (2003): A staggered conservative scheme for every Froude number in rapidly varied shallow water flows. *Int. J. Numer. Meth. Fluids*, 43, 1329–1354. (momentum-conservative advection)
