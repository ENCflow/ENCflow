# test/gwbed — The limit and leakance forms of the streambed exchange (f_gwbed) against analytical values of the discrete equations

> English mirror of test/gwbed/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks the streambed exchange (`f_gwbed` in `&list_gwflow`), which throttles the exchange between surface water
and groundwater on channel-mask cells. For the limit form (`f_gwbed = 1`) it checks the cap on the lateral discharge, the
cut-off and the replacement of the vertical infiltration capacity; for the leakance form (`f_gwbed = 2`) it checks the
lateral series resistance and the vertical infiltration and connection. Five set-ups whose answers are known analytically
are compared with analytical values of the discrete equations, and every item is within 0.41 times its tolerance (the mean
groundwater storage of configuration 1 matches the analytical value in all 14 digits of the Log). The equations are in
[groundwater models §9](../../../docs/en/users_guide/gwflow_models.md#9-streambed-exchange-f_gwbed--1-2) and the parameters
in the [groundwater chapter](../../../docs/en/users_guide/gwflow.md#streambed-exchange-f_gwbed1-2-list_gwflow_bed).

Configuration 1 also serves as a regression test (bit-identity of Log.txt with the reference). The test that compares bank
storage during a flood with analytical solutions is [test/gwbank](../../gwbank/en/README.md).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Set-up: plan, section of configurations 1, 2, 4, columns of configurations 3, 5, edges of the P2 cell](figs/setup.webp)

**Figure 1** Set-up. (a) Plan. Three rows [floodplain, channel, floodplain] are repeated three times, separated by rows
outside the domain (4 and 8). Thick lines are levees (the boundary between channel and floodplain); P1 and P2 are probes.
(b) Section of one group in configurations 1, 2 and 4. The channel lies 3 m below the floodplain and levees with a crest at
+2 m separate the surface water, so water moves between channel and floodplain only through the subsurface. Arrows show the
vertical infiltration (K_sv on the floodplain, the streambed in the channel) and the lateral flow. (c) Columns of
configurations 3 and 5. They are flat, without levees or lateral flow, and compare only the infiltration rates. The dashed
line is the connection depth M of configuration 5. (d) The eight edges of the P2 cell. It is linked to the channel by one
axial and one diagonal edge (thick lines), and the passage width of the diagonals pointing outside the domain is
transferred to the axial edge.

| Item | Value |
|---|---|
| Domain, grid | 2 × 11 cells, Δx = Δy = 2 m. Rows 4 and 8 are outside the domain. 18 active cells (12 floodplain, 6 channel) |
| Topography | Configurations 1, 2, 4: floodplain z = 0 m, channel (rows 2, 6, 10; `rw = 1`) z = −3 m, levee `bank0 = 2` (relative to the floodplain; `f_bank_datum = 1`). Configurations 3, 5: flat (z = 0), no levee |
| Soil layer | Soil depth `sd0 = 1` m, specific yield `sy0 = 0.2` (storage capacity 0.2 m), impermeable base |
| Boundaries | The domain edges and the rows outside the domain are no-flux |
| Initial state | Uniform depth h0 (configurations 1, 2, 4: 1.2 m; configuration 3: 0.1 m; configuration 5: 0.5 m), no groundwater |
| Vertical infiltration | Green-Ampt (constant capacity with `gw_psif = 0`). Configurations 1, 2, 4: `gw_ksv_mmh = 36000` (1e-2 m/s); configuration 3: 36 (1e-5 m/s) |
| Lateral flow | Configurations 1, 2, 4: `f_gwlateral = 1`, `gw_ksh_mmh = 360000` (0.1 m/s, large so that the Darcy discharge far exceeds the cap). Configurations 3, 5: none |
| Diagonal split | `gw_diagratio` = 1/3, `f_gw_opening` = 1 (both defaults) |
| Time step, duration | Configurations 1, 2, 4: dt = 0.25 s, 1800 s. Configuration 3: 0.5 s, 3600 s. Configuration 5: 0.5 s, 7200 s. Groundwater every step |
| Output | Log.txt (domain means of surface water, groundwater storage and total; all digits with `f_disp_debug = 1`) and probes (5 digits), every 100 s in configurations 1, 2, 4 and every 300 s in configurations 3, 5 |

| Configuration | Parameters → results | `f_gwbed` | Streambed values | What is checked | Criteria |
|---|---|---|---|---|---|
| 1 gaining | `param.txt` → result | 1 (limit form) | k_bed = 3600 mm/h (1e-3 m/s) | The lateral discharge from the floodplain to the channel is throttled by the cap | 1–4, regression |
| 2 cut-off | `param_lined.txt` → result_lined | 1 | k_bed = 0 | The channel cells are cut off from the subsurface | 1–4 |
| 3 vertical | `param_vert.txt` → result_vert | 1 | k_bed = 3.6 mm/h | The infiltration capacity of the channel cells is replaced by k_bed | 1, 5 |
| 4 leakance, lateral | `param_leak.txt` → result_leak | 2 (leakance form) | K_b = 7200 mm/h, λ = 86.4 1/day (M = 2 m) | The lateral Darcy discharge is multiplied by the series-resistance factor | 1, 6, 7 |
| 5 leakance, vertical | `param_leakvert.txt` → result_leakvert | 2 | K_b = 36 mm/h, λ = 1.728 1/day (M = 0.5 m) | Infiltration of a disconnected stream and the supply after connection (all cells are channel; `rw_all.txt`) | 1, 8 |

The three groups are identical so that the MPI strip boundaries cross edges between channel and floodplain (for example
with np = 4).

## Theory

**Limit form (configurations 1–3).** River–aquifer exchange is usually represented as Darcy flow through the streambed
conductance, as in the RIV package of MODFLOW[^harbaugh05]. Instead, the limit form gives channel cells an exchange
capacity per unit area $`k_{bed}`$, replaces their vertical infiltration capacity with it, and caps the lateral discharge on
the edges between channel and non-channel cells in both directions (a simplification specific to ENCflow).

```math
f_v = \min\left(k_{bed}\,\Delta t,\ h,\ \mathrm{cap} - h_g\right),
\qquad
\lvert q_k \rvert \le k_{bed}\,L_k\,h_e,
\qquad
\mathrm{cap} = s_d\,s_y
```

**Gaining flow in configuration 1.** The floodplain saturates in about 20 s (capacity 0.2 m at an infiltration capacity of
1e-2 m/s). After that, what is lost laterally in each step is refilled from the surface water within the same step
([groundwater models §4](../../../docs/en/users_guide/gwflow_models.md#4-lateral-flow-f_gwlateral--1)), so the floodplain is
always saturated (interface saturated thickness $`h_e = s_d`$). The channel cells also saturate between 100 and 200 s, and all further inflow seeps out to the surface.
$`K_{sh}`$ is large so that the Darcy discharge far exceeds the cap (still more than 6 times at 1800 s; see Results), and
the edge discharge equals the cap $`k_{bed} L_k s_d`$. Each floodplain cell touches the channel through one axial and one
diagonal edge, and each channel cell receives through four edges from both sides.

```math
\lambda' = \frac{k_{bed}\,s_d\,(L_{\mathrm{ax}} + L_{\mathrm{diag}})}{A} = 5.345 \times 10^{-4}\ \mathrm{m/s},
\qquad
\frac{dh_{\mathrm{bank}}}{dt} = -\lambda',
\qquad
\frac{dh_{\mathrm{chan}}}{dt} = +2\lambda'
```

The passage widths follow the same eight-direction split as the ENC scheme itself[^tada26]; the diagonal width is
$`L_{\mathrm{diag}} = (d/2)\sqrt{\Delta x^2 + \Delta y^2}`$ = 0.4714 m ($`d`$ = `gw_diagratio`). The axial edge receives the
width of one diagonal pointing outside the domain from each end cell (`f_gw_opening = 1`; the transfer rule is specific to
ENCflow), so $`L_{\mathrm{ax}} = (1 - d + d/2)\Delta y`$ = 1.6667 m. $`A = \Delta x \Delta y`$ = 4 m² is the cell area.

All cells are saturated at the output times as well, so the mean groundwater storage equals the capacity and stays
constant, and the total water is conserved. The cap on the lateral discharge does not show in the groundwater storage, only
in the rise and fall of the surface water depths ($`\lambda'`$ above).

```math
h_{g,\mathrm{bank}} = h_{g,\mathrm{chan}} = \mathrm{cap},
\qquad
S_{\mathrm{grnd}} = \frac{12\,h_{g,\mathrm{bank}} + 6\,h_{g,\mathrm{chan}}}{18} = \mathrm{cap} = 0.2
```

**Configuration 2 (cut-off).** With $`k_{bed} = 0`$ the channel cells have neither vertical infiltration nor lateral
exchange, so the channel keeps $`h_g = 0`$ and $`h = 1.2`$ m at all times, and $`S_{\mathrm{grnd}} = 12 \times 0.2/18`$ after
saturation. With `f_gwbed = 0` the floodplain groundwater would flow into the channel and seep out, so this invariance
tests the cut-off.

**Configuration 3 (vertical replacement).** During the 3600 s, the surface water and the remaining capacity exceed
$`K \Delta t`$ in every cell, so the infiltration stays at $`K \Delta t`$ and the storage grows at the mean of $`K_{sv}`$ on
the 12 floodplain cells and $`k_{bed}`$ on the 6 channel cells.

```math
S_{\mathrm{grnd}}(t) = \frac{12\,K_{sv} + 6\,k_{bed}}{18}\,t = \frac{12 \times 10^{-5} + 6 \times 10^{-6}}{18}\,t = 7 \times 10^{-6}\,t\ \mathrm{m}
```

**Lateral leakance form (configuration 4).** The Darcy discharge on the edges between channel and non-channel cells is
multiplied by the factor $`f`$ of the series resistance of the aquifer $`\Delta s_k/K_{sh}`$ and the bank layer
$`1/\lambda`$. $`d_\perp`$ is the grid spacing normal to the interface; on a square grid it is $`\Delta y`$ = 2 m for both
axial and diagonal links (this allocation is specific to ENCflow; $`a = K_{sh}/\lambda`$ has the same meaning as the
streambank leakance of Hall & Moench[^hall72]).

```math
q_k = f\,K_{sh}\,h_e\,\frac{H_c - H_n}{\Delta s_k}\,L_k,
\qquad
f = \frac{\lambda\,d_\perp}{\lambda\,d_\perp + K_{sh}} = \frac{10^{-3} \times 2}{10^{-3} \times 2 + 0.1} = \frac{1}{51}
```

The water table of the channel cells starts 1 m below the bed (< M = 2 m), so as a connected stream they are filled from
the surface water in the first step. Once the floodplain is saturated, the total head of a saturated cell is the surface
water level $`z + h`$; each floodplain cell loses $`c\,\Delta\,\Delta t`$ in proportion to the head difference $`\Delta`$
between floodplain and channel, and the channel receives from two cells and seeps out. $`\Delta`$ decreases geometrically
every step.

```math
c = \frac{f\,K_{sh}\,s_d}{A}\left(\frac{L_{\mathrm{ax}}}{\Delta y} + \frac{L_{\mathrm{diag}}}{\Delta s_{\mathrm{diag}}}\right) = 4.902 \times 10^{-4}\ \mathrm{s^{-1}},
\qquad
\Delta_{n+1} = \Delta_n\,(1 - 3c\,\Delta t)
```

The floodplain is refilled from the surface water within the same step for what it loses, so the groundwater storage stays
at the capacity ($`S_{\mathrm{grnd}}`$ = cap) and the decrease of the head difference shows in the surface water depths.
The value $`D = 3 + h_{\mathrm{bank}} - h_{\mathrm{chan}}`$ built from the probe depths is taken after the floodplain loss of
that step, $`c\,\Delta t\,\Delta_n`$, and the channel seepage, $`2c\,\Delta t\,\Delta_n`$, so it equals $`\Delta_{n+1}`$ of
the next step and decreases at the same ratio for each step between outputs.

**Vertical leakance form (configuration 5).** While the depth $`d_w`$ of the water table of a channel cell below the bed is
greater than $`M = K_b/\lambda`$, the stream is disconnected and infiltrates by the column version of the RIV cap,
$`\lambda(h + M) = K_b + \lambda h`$. Within $`M`$ (a connected stream) the cell is filled from the surface water regardless
of the infiltration capacity (a simplification specific to ENCflow).

```math
f_v =
\begin{cases}
\min\left(h,\ \mathrm{cap} - h_g\right) & (d_w \le M)\\
\min\left((K_b + \lambda h)\,\Delta t,\ h,\ \mathrm{cap} - h_g\right) & (d_w > M)
\end{cases}
\qquad
d_w = \frac{\mathrm{cap} - h_g}{s_y}
```

While disconnected, $`h_{n+1} + M = (h_n + M)(1 - \lambda \Delta t)`$, so the exact solution of the explicit scheme has a
closed form. All cells are identical columns, so the mean groundwater storage is the $`h_g`$ of one column.

```math
h_n = (h_0 + M)\,(1 - \lambda\,\Delta t)^n - M,
\qquad
h_{g,n} = h_0 - h_n,
\qquad
\text{connected when}\ \ h_g \ge \mathrm{cap} - M\,s_y = 0.1\ \mathrm{m}
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$, $`h_g`$ | Surface water depth and groundwater storage (as a water height) | m |
| $`s_d`$, $`s_y`$, $`\mathrm{cap}`$ | Soil depth (1), specific yield (0.2), storage capacity (0.2) | m, —, m |
| $`k_{bed}`$ | Streambed exchange capacity of the limit form | m/s |
| $`K_{sv}`$, $`K_{sh}`$ | Vertical infiltration capacity and lateral saturated hydraulic conductivity (0.1) | m/s |
| $`K_b`$, $`\lambda`$, $`M`$ | Bed-layer conductivity, leakance and connection depth $`K_b/\lambda`$ of the leakance form | m/s, 1/s, m |
| $`f_v`$, $`h_e`$ | Vertical infiltration in one step and the interface saturated thickness | m |
| $`q_k`$, $`L_k`$, $`\Delta s_k`$ | Discharge, passage width and centre distance of edge $`k`$ | m³/s, m, m |
| $`d`$ | Share given to the diagonal edges (`gw_diagratio` = 1/3) | — |
| $`\lambda'`$ | Rate at which the surface water of one floodplain cell decreases in configuration 1 | m/s |
| $`f`$, $`c`$, $`d_\perp`$ | Series-resistance factor, coefficient of the decay rate of the head difference, and grid spacing normal to the interface (2) in configuration 4 | —, 1/s, m |
| $`H`$, $`\Delta`$ | Total head and the head difference between floodplain and channel | m |
| $`d_w`$ | Depth of the water table of a channel cell below the bed | m |
| $`S_{\mathrm{grnd}}`$, $`S_{\mathrm{total}}`$ | Domain means of groundwater storage and of total water including surface water | m |
| $`\Delta t`$, $`A`$ | Time step and cell area (4) | s, m² |

## Pass criteria

`Check_gwbed.py` reads the Log.txt (all digits) and the probes (5 digits) of each configuration. $`t_n`$ is a Log record
time, $`S_0`$ the initial depth (1.2, 0.1, 0.5 m), and $`\lambda'`$, $`c`$ and the other values are computed with the same
equations as in Theory.

**1. Water conservation** (all configurations). In every Log row, $`\lvert S_{\mathrm{total}}(t_n) - S_0 \rvert \le 10^{-12} S_0`$.

**2. Groundwater storage after saturation** (configurations 1, 2). In rows with $`t_n \ge 300`$ s the storage is compared
with the theoretical value $`S_{\mathrm{grnd}}^{\mathrm{an}}`$ (configuration 1: cap; configuration 2: $`12 \times 0.2/18`$ with
$`h_{g,\mathrm{chan}} = 0`$):
$`\lvert S_{\mathrm{grnd}}(t_n) - S_{\mathrm{grnd}}^{\mathrm{an}} \rvert \le 10^{-12} S_{\mathrm{grnd}}^{\mathrm{an}}`$.

**3. Increments of the probe depths** (configurations 1, 2). The depth differences between consecutive outputs after 300 s
(interval $`\delta t`$ = 100 s) are compared with the slope $`+2\lambda'`$ for P1 (channel) and $`-\lambda'`$ for P2
(floodplain).

```math
\left\lvert \delta h_{\mathrm{P1}} - 2\lambda'\,\delta t \right\rvert \le 2 \times 10^{-5}\ \mathrm{m},
\qquad
\left\lvert \delta h_{\mathrm{P2}} + \lambda'\,\delta t \right\rvert \le 2 \times 10^{-5}\ \mathrm{m}
```

**4. Groundwater storage at the probes** (configurations 1, 2). At each output after 300 s, $`h_g`$ of P1 is compared with
$`h_{g,\mathrm{chan}}`$ and $`h_g`$ of P2 with $`h_{g,\mathrm{bank}}`$; in configuration 2 the depth of P1 is also compared
with the initial 1.2 m.

```math
\left\lvert h_{g,\mathrm{P1}} - h_{g,\mathrm{chan}} \right\rvert \le 10^{-5}\ \mathrm{m},
\qquad
\left\lvert h_{g,\mathrm{P2}} - h_{g,\mathrm{bank}} \right\rvert \le 10^{-5}\ \mathrm{m},
\qquad
\left\lvert h_{\mathrm{P1}} - 1.2 \right\rvert \le 10^{-5}\ \mathrm{m}\ \ (\text{configuration 2})
```

**5. Vertical replacement** (configuration 3). In every Log row, $`\lvert S_{\mathrm{grnd}}(t_n) - 7 \times 10^{-6} t_n \rvert \le 10^{-10} \times (7 \times 10^{-6} \times 3600)`$
(relative 1e-10 of the value at 3600 s).

**6. Geometric decay of the head difference** (configuration 4). For consecutive probe outputs after 300 s, the value
$`D = 3 + h_{\mathrm{P2}} - h_{\mathrm{P1}}`$ built from the depths is compared with the geometric factor over the number of
steps between them, $`N_n = (t_{n+1} - t_n)/\Delta t`$ (= 400). The probes are written with 5 decimals, so the rounding of
$`D`$ is at most 1e-5 m.

```math
\left\lvert D(t_{n+1}) - q^{N_n}\,D(t_n) \right\rvert \le 3 \times 10^{-5}\ \mathrm{m},
\qquad
q = 1 - 3c\,\Delta t
```

**7. Saturation kept** (configuration 4). In rows with $`t_n \ge 300`$ s, $`\lvert S_{\mathrm{grnd}}(t_n) - \mathrm{cap} \rvert \le 10^{-12}\,\mathrm{cap}`$.

**8. Vertical leakance form** (configuration 5). $`h_g^{\mathrm{rec}}`$ is obtained by running the cases of $`f_v`$ in
Theory in Python every 0.5 s.

```math
\left\lvert S_{\mathrm{grnd}}(t_n) - h_g^{\mathrm{rec}}(t_n) \right\rvert \le 10^{-10}\,\max\left(h_g^{\mathrm{rec}}(t_n),\ 10^{-3}\right)
```

**Regression** (configuration 1). `Compare_ref.sh` compares result/Log.txt with reference/Log.txt and requires every
whitespace-separated token to match (ULP = 0; RTOL = ATOL = 0).

## Results

![Results: probe depths, groundwater storage, decay of the head difference, connection in configuration 5, margins](figs/gwbed.webp)

**Figure 2** (a) Probe depths in configurations 1 and 2. The lines are the analytical slopes $`+2\lambda'`$ and
$`-\lambda'`$ from 300 s. In configuration 2 ($`k_{bed} = 0`$) the channel depth stays at 1.2 m. (b) Mean groundwater
storage in configurations 1 and 2 and the analytical values (horizontal lines). (c) Groundwater storage of configuration 3
and $`7 \times 10^{-6} t`$. (d) Head difference in configuration 4 (log scale). The values $`D`$ from the probe depths (dots) lie on the
geometric decay drawn from the value at 300 s (line).
(e) Groundwater storage of configuration 5 and the recursion. The dashed line is the storage of 0.1 m at which the stream
connects, and the dotted line is the time of filling from the surface. (f) For every item of Check_gwbed.py, the value
judged divided by its tolerance (the grey band is the passing range). Open triangles are 0 (all digits equal).

| Configuration | Quantity judged | Computed | Analytical | Value / tolerance | Result |
|---|---|---:|---:|---:|---|
| 1 | $`S_{\mathrm{grnd}}`$ (after 300 s) | 0.20000000000000 | 0.2 (cap) | 0.00014 | pass |
| 1 | Increment of P1 per 100 s | 0.10690–0.10691 m | 0.1069036 m | 0.34 | pass |
| 1 | Increment of P2 per 100 s | −0.05346 to −0.05345 m | −0.0534518 m | 0.41 | pass |
| 1 | $`h_g`$ of P1, P2 | 0.20000, 0.20000 m | 0.2, 0.2 m | 0, 0 | pass |
| 1–5 | Largest relative deviation of $`S_{\mathrm{total}}`$ | 1.9e-13 (configuration 1), 2.0e-13 (configuration 3), others below 1e-14 | 0 | 0.20 or less | pass |
| 2 | $`h`$, $`h_g`$ of P1 and $`S_{\mathrm{grnd}}`$ | 1.2, 0 m; 0.13333333333333 | 1.2, 0; 12 × 0.2/18 | 0, 0.025 | pass |
| 3 | $`S_{\mathrm{grnd}}`$ (3600 s) | 0.02520000000000 m | 0.0252 m | 0 | pass |
| 4 | Decay of the probe head difference $`D`$ | largest deviation 5.9e-6 m | $`q^{400} D`$ | 0.20 | pass |
| 4 | $`S_{\mathrm{grnd}}`$ (after 300 s) | 0.20000000000000 | 0.2 (cap) | 0 | pass |
| 5 | $`S_{\mathrm{grnd}}`$ | largest relative deviation 3.6e-13 | recursion | 0.0036 | pass |
| 1 | Regression (Log.txt) | all digits equal | reference | — | pass |

- From 200 s on, the mean groundwater storage of configuration 1 equals the capacity of 0.2 m in all 14 digits of the Log.
  The 12 floodplain cells are refilled from the surface water within the same step for the lateral loss of that step,
  $`\lambda' \Delta t`$ = 1.33629e-4 m. That the lateral discharge equals the cap is confirmed by the probe increments, whose
  differences are within the rounding of the 5-digit output.
- The head difference of configuration 1 shrinks to 0.171 m at 1800 s, but the Darcy discharge is still 8.6 times (axial)
  and 6.1 times (diagonal) the cap, so the cap keeps acting.
- In configuration 2, $`h`$ and $`h_g`$ of the channel and the mean groundwater storage do not change at any time, so the
  cut-off works (the remaining items are 0).
- In configuration 3, all digits of the Log equal $`7 \times 10^{-6} t`$. On the flat surface the surface water flows towards
  the floodplain because the channel infiltrates less, and at 3600 s both probes show the same depth of 0.0748 m, but the
  amount of infiltration does not change.
- In configuration 4, $`D`$ decreases geometrically from 1.97 m at 300 s to 0.217 m at 1800 s. Allocating by the link
  centre distance $`\Delta s_k`$ instead of $`d_\perp`$ would give the diagonal links a factor of 0.0275 and change $`c`$ to
  5.23e-4 1/s, shifting the 100 s ratio from 0.863 to 0.855. The prediction of $`D`$ at the next output would change by
  2.1e-3 to 1.7e-2 m (more than 70 times the tolerance), so this criterion distinguishes the allocations.
- In configuration 5, after 0.09697 m at 5100 s, the storage reaches 0.1 m at 5268 s (the water table at M = 0.5 m below the
  bed) and in the next step (5268.5 s) the column is filled from the surface water at once to 0.2 m. The discontinuity in
  which about 0.1 m of water (at most $`M s_y`$) moves in one step at the moment of connection is how the connection is
  specified.
- Unfavourable points:
  - The deviation in water conservation grows with time through accumulated rounding. In configuration 1 it is 1e-14 m up
    to 900 s and 2.3e-13 m at 1800 s (0.19 of the tolerance), so longer runs approach the tolerance.
  - The cap on the lateral discharge in configuration 1 and the decay of the head difference in configuration 4 are
    confirmed only by the probe depths with 5 digits, because the floodplain is refilled from the surface water within the
    same step and the groundwater storage, written with all digits in the Log, stays at the capacity. The increment criteria
    (tolerance 2e-5 m) have small margins of 0.34–0.41.
  - Configurations 1 and 2 are judged only after saturation (from 300 s); the process up to saturation is not judged.

## Limitations

- The limit form is a simplification specific to ENCflow and does not represent the streambed resistance as Darcy flow
  proportional to the head difference. This test confirms that the discrete equations work as designed (throttling by the
  cap); it does not confirm realistic exchange rates for real rivers. Typical values are in
  [groundwater models §9](../../../docs/en/users_guide/gwflow_models.md#9-streambed-exchange-f_gwbed--1-2).
- On the losing side of the limit form (water leaving the channel into the bank), the supply limit $`k_{bed}`$ × plan area
  and the lateral cap act in series, which makes inflow and return asymmetric (models §9). This set-up is gaining only and
  does not exercise that behaviour. Water entering and leaving the bank during a flood is checked in
  [test/gwbank](../../gwbank/en/README.md) (without resistance and with the leakance form).
- The channel is one cell wide. The resistance of the leakance form acts only on the edges at the channel margin and does
  not represent exchange through the whole bed under the inner cells of a wide channel. The $`d_\perp`$ of diagonal links
  in rectangular cells ($`\Delta x \ne \Delta y`$) is an approximation and is not tested.
- The analytical values of configuration 1 hold only while the floodplain is refilled from the surface every step and the
  Darcy discharge exceeds the cap. The floodplain depth at 1800 s is 0.057 m; if the run continued, the Darcy discharge of
  the diagonal edges would fall below the cap after about 90 s, and the floodplain surface water would run out after about
  110 s (an estimate not included in Run.sh).
- Layer 2, the conduit layer, the salt-water zone of the fresh/salt two-layer model (the same cap and factor are applied),
  the frost reduction factor, cell-wise input (`fn_gwbed_k`, `fn_gwbed_leak`) and the limit form with the bucket vertical
  model (the leakance form stops with the bucket model) are not exercised here.

## How to run

```
make
./Run.sh            # serial (about 1 min or less for the 5 runs; CPU 0.13 s for configuration 1)
./Run_MPI.sh 2      # MPI (N ranks, default 2; N ≤ 5 because there are 11 rows)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (python3 Fig.py en draws the English versions in en/figs/)
```

Pass or fail is decided by the comparison of the Log.txt of configuration 1 with the reference (regression) and by the five
checks of `Check_gwbed.py` (the exit code of Run.sh). `Run_MPI.sh` runs configuration 1 with MPI and compares it with the
same serial reference (ULP = 0), runs configurations 4 and 5 with the same number of ranks and checks them, and compares
their Log.txt byte by byte with np = 1 of the same binary (configurations 2 and 3 are not run).
CI runs the serial and MPI (np = 2) versions on every push.

| File | Contents |
|---|---|
| `param.txt`, `param_lined.txt`, `param_vert.txt`, `param_leak.txt`, `param_leakvert.txt` | Parameters of configurations 1–5 |
| `data_gwbed/` | Topography z.txt, mask mask.txt, channel rw.txt (rows 2, 6, 10) and rw_all.txt (all cells; configuration 5) |
| `Run.sh`, `Run_MPI.sh` | The 5 runs, regression comparison and checks |
| `Check_gwbed.py` | Pass criteria (items 1–8) |
| `reference/` | Reference Log.txt of configuration 1 |
| `Fig.py` | Figures 1 and 2 (computes the analytical values and the judged values with the same equations as the checks) |
| `result/`, `result_lined/`, `result_vert/`, `result_leak/`, `result_leakvert/` | Results (Log.txt, probes, maps) |

## Related documents

- [Groundwater models §9](../../../docs/en/users_guide/gwflow_models.md#9-streambed-exchange-f_gwbed--1-2) — equations of
  the limit and leakance forms, simplifications specific to ENCflow, typical values
- [Groundwater chapter](../../../docs/en/users_guide/gwflow.md#streambed-exchange-f_gwbed1-2-list_gwflow_bed) — `f_gwbed`,
  `gwbed_k_mmh`, `gwbed_leak_1d`, choice by channel width
- developer.md §16.5 (design of the streambed exchange and configurations 1–3), §157 (leakance form and configurations 4, 5),
  §16.6 (transfer `f_gw_opening`)
- [test/gwbank](../../gwbank/en/README.md) (bank storage during a flood), [test/gwlateral](../../gwlateral/en/README.md)
  (lateral flow)

## References

[^harbaugh05]: Harbaugh, A. W. (2005): MODFLOW-2005, the U.S. Geological Survey modular ground-water model — the Ground-Water Flow Process. *USGS Techniques and Methods*, 6-A16. (RIV package)
[^hall72]: Hall, F. R. and Moench, A. F. (1972): Application of the convolution equation to stream-aquifer relationships. *Water Resour. Res.*, 8, 487–493. (bibliography and abstract checked only)
[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (The original paper of the ENC grid: eight-neighbourhood connected collocated grid and the split of passage widths.)
