# test/damops — dam operation rules: restricted level, regulation start flow, record time series

> English mirror of test/damops/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Verification case for the operation rules of dams and lakes among the internal hydraulic structures (`&list_struct_dam`; "Operating
rules from practice", "Replaying operation records" and "Multiple release works" in
[Internal hydraulic structures](../../../docs/en/users_guide/structure.md#dams-and-lakes-list_struct_dam); developer.md §132).
Hydrographs are put into five isolated single-cell capture zones by internal sources, and seven dams and release works (the
constant-release method, the form of the constant-rate constant-release method, a release time series, a water-level time series,
two additional release works drawing from a lake, and the conventional constant-rate cut) operate on them and release into a closed
pond. `Check_damops.py` confirms that at every recorded row of the dam CSV files the release and the level follow the rule formulas
and the given time series, that the volume of the closed system is conserved, and that a run saved part-way and restarted matches
the straight run. With the lake-level groundwater forcing (`dam_gw`) added, it confirms that the exchange between the lakes and the
groundwater neither creates nor removes water even when the building porosity of the lake cells is below 1. `Run.sh` also compares
`Log.txt` and the seven dam CSV files with the reference and confirms that nine settings that do not fit the mode stop at start-up.

For all seven, the differences between the recorded releases and levels and the formulas and series are at most $`6.0 \times 10^{-5}`$
(tolerance $`1.5 \times 10^{-4}`$; the CSV prints 4 decimals), and the volume of the closed system is conserved to
$`3.3 \times 10^{-13}`$ m in mean depth (tolerance $`10^{-9}`$ m). With the groundwater forcing, the total water including the
groundwater is also conserved to $`1.9 \times 10^{-13}`$ m.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan (capture zones, pond, release cells), common HV, inflow and given time series](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The isolated single cells in column i = 2 (j = 2, 4, 6, 8, 10) are the capture zones (lakes) of five
dams; ↓ marks the inflow by internal sources. Solid arrows are dam releases, dashed arrows are the releases of release works 5 and 7
drawing from lakes 3 and 6, and □ marks the release cells (numbers = dams and release works). The pond in i = 5–24 has walls on all
sides, and no water leaves the system. (b) The HV common to all dams and key levels. (c) Inflow into the capture zones. (d) Release
series given to dam 3 and release work 5. (e) Water-level series given to dam 4 (`level4.txt`).

| Item | Value |
|---|---|
| Domain and grid | 24 × 14 cells, Δx = Δy = 10 m. 285 valid cells (5 capture zones + 280 pond cells). Ground 0 m in all cells (`make_data.py` writes `data_damops/`) |
| Capture zones | 5 isolated single cells in column i = 2 (j = 2, 4, 6, 8, 10). Their 8 neighbours are outside the domain, so they exchange no flow |
| Inflow | Put into each capture zone by internal sources (`&list_bound_source`). Dams 1, 2, 3 and 6: a triangle from a base of 0.2 to 1.7 at 60 min and back to 0.2 m³/s at 180 min; dam 4: a constant 1.2 m³/s |
| Receiving pond | Flat pond in i = 5–24 (walls on all sides, dry at first). No water leaves the system |
| HV | Polyline common to all dams: (100 m, 0), (105 m, 2.0 × 10⁴ m³), (112 m, 6.0 × 10⁴ m³). Minimum level 100 m and surcharge level 112 m; the emergency release starts at the default 110.8 m |
| Time | Δt = 1 s, 19800 s (330 min). Dam CSV files (`result/dams/dam0001.csv`–`dam0007.csv`) every 60 s, `Log.txt` every 600 s |

| Dam | Settings | What is checked |
|---|---|---|
| 1 | Mode 1, $`Q_0`$ = 0.8 m³/s, restricted level 103 m (initial level 103 m) | Below an inflow of 0.8 it keeps the level at 103 m and passes the inflow; above it, it releases 0.8 and stores; after the flood it returns to 103 m at 0.8 and passes the inflow again |
| 2 | Mode 2, r = 0.5, $`Q_{on}`$ = 0.6, $`Q_{\max}`$ = 1.0 m³/s, restricted level 103 m (initial 103 m) | Goes through four stages: pass-through at the floor, constant rate, the cap, and the return at $`Q_{on}`$ above the floor |
| 3 | Mode 4 (polyline in the namelist; a step from 0.3 to 0.6 at 30 min), initial 104 m | Release = the given release |
| 4 | Mode 5 (`level4.txt`; initial level omitted = the first value of the series, 104 m) | Level = the given level (including t = 0); release = inflow − change of the target storage |
| 5 | Additional release work drawing from the lake of dam 3 (`dam_lake(5) = 3`). Mode 4 (a step from 0.1 to 0 at 200 min) | Release = the given intake; level and storage the same as dam 3 |
| 6 | Mode 2, r = 0.6 (the conventional constant-rate cut), initial 101 m | Release = 0.6 × inflow |
| 7 | Additional release work drawing from the lake of dam 6 (`dam_lake(7) = 6`). Mode 2, r = 0.25, $`Q_{on}`$ = 0.5, $`Q_{\max}`$ = 0.6 m³/s, its own restricted level 100.5 m | Above the floor, release = the formula for the inflow to the lake; at the floor, only up to the water left after the main release (dam 6) |

**Setting with the lake-level groundwater forcing (`wrk_param_gw.txt`).** `Run.sh` also runs a setting that adds the following to
`param.txt`. Dams 1 and 3 get `dam_gw = 1`, the building porosity gv of their lake cells (2, 2) and (2, 6) is 0.5 and 0.8
(`data_damops/gv_gw.txt`; 1 on the other cells), and groundwater with lateral flow only is placed (`f_gwvertical = 0`,
`f_gwlateral = 1`; soil thickness `sd0` = 1 m, the default specific yield 0.2, initially empty). The lake cells are isolated, so there
is no lateral flow, and the exchange between the lakes and the groundwater happens only within the lake cells.

## Theory

Each dam absorbs all the water that reaches its capture zone (lake), stores it as the storage $`V`$ and releases it by its operation
rule (a bucket model that does not solve the flow on the lake surface;
[Hydraulics of structures and boundaries](../../../docs/en/users_guide/hydraulics.md#4-operation-of-dams-and-lakes) §4). The level $`H`$
is tied to $`V`$ by the HV polyline, whose slope $`dV/dH`$ is 4000 m² below 105 m and 40000/7 ≈ 5714 m² above. The storage at the end
of step $`n`$ is

```math
V^{n} = V^{n-1} + Q_{in}\,\Delta t - Q\,\Delta t
```

and, because the capture zones are isolated, the inflow $`Q_{in}`$ is the discharge $`Q_{src}(t - \Delta t)`$ that the internal source put
in during the previous step ($`t`$ is the time at the end of this step).

**Operation rules and restricted level (modes 1 and 2).** The rule release $`Q_{rule}`$ is the constant release $`Q_0`$ in mode 1 and the
constant rate $`r\,Q_{in}`$ in mode 2. Adding the regulation start flow $`Q_{on}`$ and the release cap $`Q_{\max}`$ to mode 2 gives

```math
Q_{rule} = \begin{cases}
Q_{on} & (Q_{in} \le Q_{on}) \\
\min\{\,Q_{on} + r\,(Q_{in} - Q_{on}),\ Q_{\max}\,\} & (Q_{in} > Q_{on})
\end{cases}
```

The release never lowers the storage below that of the restricted level $`H_{lim}`$ (the minimum level when omitted), the floor.

```math
Q\,\Delta t = \min\{\,Q_{rule}\,\Delta t,\ \max(V^{n-1} + Q_{in}\,\Delta t - V(H_{lim}),\ 0)\,\}
```

At the floor ($`V^{n-1} = V(H_{lim})`$), $`Q = \min(Q_{in}, Q_{rule})`$ (an inflow below the formula passes through at a constant level);
above the floor, $`Q = Q_{rule}`$. Mode 1 with a floor is the constant-release method of the Technical Criteria for River Works[^mlit19], and the mode-2
form represents the constant-rate constant-release method[^mlit19] up to the peak without history; $`H_{lim}`$ corresponds to the lower
end of the flood-control capacity (the flood-storage preparation level)[^mlit19]. The form of the formula, the return to the floor at
$`Q_{on}`$ after the flood and the cap $`Q_{\max}`$ are choices of this project (original). An additional release work drawing from a
lake (`dam_lake`) applies the same formula, for the inflow to the referenced lake, to the storage left after the main release, so at
the floor it can draw only the inflow left after the main release ($`Q_{in} - 0.6\,Q_{in} = 0.4\,Q_{in}`$ for release work 7).

**Replaying records (modes 4 and 5).** The given release $`Q_{rec}(t)`$ or level $`H_{rec}(t)`$ is used as it is.

```math
Q = Q_{rec}(t)\ (\text{mode 4}),
\qquad
Q\,\Delta t = \max\{\,V^{n-1} + Q_{in}\,\Delta t - V(H_{rec}(t)),\ 0\,\}\ (\text{mode 5})
```

The series are interpolated linearly in $`t`$; where two points share a time, the value from that time on is that of the later point
(a step). In mode 5, if the previous step met its target, $`V^{n-1} = V(H_{rec}(t - \Delta t))`$, so the release is
$`Q = Q_{in} - [V(H_{rec}(t)) - V(H_{rec}(t - \Delta t))]/\Delta t`$. For dam 4 the target rises by 1.5 m in 60–180 min (passing 105 m at
140 min) and falls by 1.0 m in 240–330 min (passing 105 m at 285 min), so the release takes the steps
$`1.2 - (dV/dH)(dH_{rec}/dt)`$ = 0.3667, 0.0095, 2.2582 and 1.9407 m³/s.

**Volume of the closed system.** The releases only move water from the lakes to the pond, so the S of `Log.txt` (mean depth over all
valid cells, including the lake storage) is

```math
S = \frac{V_0 + \sum_{k=1}^{t/\Delta t} \sum_{s} Q_{src,s}(k\,\Delta t)\,\Delta t}{A}
```

with the initial storage $`V_0`$ = 60000 m³ (12000 m³ for dams 1 and 2, 16000 m³ for dams 3 and 4, 4000 m³ for dam 6) and the valid
area $`A`$ = 28500 m²; adding the 72000 m³ that the sources bring in 330 min gives 132000 m³.

**Volume of the lake-level groundwater forcing.** `dam_gw` sets the layer-1 groundwater amount $`h_g`$ of the lake cells to

```math
h_{g,f} = \min\bigl(s_d\,s_{y0},\ \max\bigl(0,\ s_{y0}\,(H - (z - s_d))\bigr)\bigr)
```

and takes the volume of the difference, $`(h_{g,f} - h_g)\,A_c`$, from the lake storage V (positive from the lake to the groundwater).
$`h_g`$ is a depth per cell area (independent of the building porosity gv), so the volume is not multiplied by gv. In this case the
lake level (100 m or more) is far above the soil bottom $`z - s_d`$ = −1 m, so $`h_{g,f}`$ is capped at the soil capacity
$`s_d\,s_{y0}`$ = 0.2 m, and in the first step each lake passes 0.2 m × 100 m² = 20 m³ to the groundwater. After that the exchange is
0. The total water including the groundwater, $`S_{\mathrm{total}}`$, follows the same formula as S above, and the groundwater
storage is $`S_{\mathrm{grnd}} = 2\,s_d\,s_{y0}/N`$ = 40 m³ / 28500 m² = $`1.4035 \times 10^{-3}`$ m.

**Analytic values for this case** (continuous-time water balance; not used by the criteria, a guide for reading the results). The
inflow to dam 1 exceeds 0.8 at 24 min and falls back to 0.8 at 132 min, so in between the dam stores
$`0.5 \times 0.9 \times 108 \times 60`$ = 2916 m³ and reaches its highest level 103.729 m (V = 14916 m³); it then draws down at 0.8 and is
back at the floor at 237.0 min. Dam 2 starts storing when the inflow exceeds $`Q_{on}`$ at 16 min, is at the cap 1.0 in 48–84 min,
reaches its highest level 103.585 m (14340 m³) at 148 min when the inflow falls back to $`Q_{on}`$, and is back at the floor at
261.5 min. Release work 7 is at its cap 0.6 in 28–124 min while the inflow is 0.9 or more, and lake 6 falls to the floor 100.5 m at
179.4 min. The final storage of lake 3 is 16000 + 12060 − 6840 − 1200 = 20020 m³ (105.0035 m).

| Symbol | Meaning | Unit |
|---|---|---|
| $`V`$, $`H`$ | storage and level (tied by the HV) | m³, m |
| $`Q_{in}`$ | inflow to the lake (volume absorbed in this step / Δt) | m³/s |
| $`Q`$, $`Q_{rule}`$ | release, release by the rule formula | m³/s |
| $`Q_0`$, $`r`$ | constant release (`dam_q0`), release rate (`dam_rate`) | m³/s, − |
| $`Q_{on}`$, $`Q_{\max}`$ | regulation start flow, release cap (`dam_qon`, `dam_qmax`) | m³/s |
| $`H_{lim}`$ | restricted level (`dam_hlim`; floor of the rule releases) | m |
| $`Q_{rec}`$, $`H_{rec}`$ | given release and level series | m³/s, m |
| $`Q_{src,s}`$ | discharge of source $`s`$ (five sources) | m³/s |
| $`S`$, $`A`$ | mean depth in `Log.txt`, area of the valid cells | m, m² |
| $`S_{\mathrm{total}}`$, $`S_{\mathrm{grnd}}`$ | total water and groundwater storage in `Log.txt` of the groundwater-forcing setting (mean depth over the valid cells) | m |
| $`h_g`$, $`h_{g,f}`$ | layer-1 groundwater amount of a lake cell (per cell area), forced value | m |
| $`s_d`$, $`s_{y0}`$, $`z`$ | soil thickness, specific yield, ground elevation | m, −, m |
| $`A_c`$, $`N`$ | cell area, number of valid cells | m², − |

## Pass criteria

`Run.sh` passes when all of the following hold, printing `=== damops verification PASS ===` and exiting with 0 (it stops at the first
failure).

**Regression (agreement with the reference).** `../Scripts/Run_case.sh` and `Compare_ref.sh` compare the numbers in `Log.txt` and the
seven dam CSV files in `result/` with the numbers at the same positions in `reference/`. $`a`$ is the computed value, $`b`$ the
reference value and $`q`$ the last printed digit of that number. The comparison passes when every number satisfies the following
(`ULP=0`, `RTOL=0`: all printed digits agree) and the non-numeric items and the numbers of lines and columns agree. When `param.txt`
differs from `reference/param.txt`, the comparison stops as not comparable.

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) = 0
```

**Operation rules at the recorded rows (`Check_damops.py rules result`; independent of the reference).** The tolerance is
$`\varepsilon = 1.5 \times 10^{-4}`$ (H and Q include the rounding of ±5 × 10⁻⁵ of a print with 4 decimals). Unless stated otherwise,
all 330 rows except the row at t = 0 are checked.

| Criterion | Target | Condition |
|---|---|---|
| 1 | inflow (dams 1, 2, 3, 4, 6) | $`\lvert Q_{in} - Q_{src}(t - \Delta t) \rvert \le \varepsilon`$ |
| 2 | spill (all dams, all rows) | Qsp = 0 |
| 3 | rule with a floor (dams 1, 2, 7) | $`H \ge H_{lim} - \varepsilon`$. Rows with $`H > H_{lim} + \varepsilon`$: $`\lvert Q - Q_{rule} \rvert \le \varepsilon`$; the other rows (at the floor): $`\min(Q_{avail}, Q_{rule}) - \varepsilon \le Q \le Q_{rule} + \varepsilon`$. $`Q_{avail}`$ is the inflow ($`Q_{in,6} - Q_6`$ for dam 7), and $`Q_{rule}`$ of dam 7 uses the inflow to lake 6 |
| 4 | return of dam 1 | Some row is above the floor; in the last row $`\lvert H - 103 \rvert \le \varepsilon`$ and $`\lvert Q - Q_{in} \rvert \le \varepsilon`$ |
| 5 | four stages of dam 2 | Rows exist for each of pass-through at the floor ($`\lvert H - 103 \rvert \le \varepsilon`$, $`Q_{in} < Q_{on} - \varepsilon`$, $`\lvert Q - Q_{in} \rvert \le \varepsilon`$), constant rate ($`Q_{on} + \varepsilon < Q < Q_{\max} - \varepsilon`$), cap ($`\lvert Q - Q_{\max} \rvert \le \varepsilon`$) and return above the floor ($`H > 103 + \varepsilon`$, $`Q_{in} < Q_{on} - \varepsilon`$, $`\lvert Q - Q_{on} \rvert \le \varepsilon`$) |
| 6 | dams 3 and 5 | $`\lvert Q - Q_{rec}(t) \rvert \le \varepsilon`$. Dam 3: 0.3 in the row at 29 min and 0.6 in the row at 30 min (the step), level above the minimum level + ε. Dam 5: printed H and V the same as dam 3, $`Q_{in}`$ = 0 |
| 7 | dam 4 | In all rows including t = 0, $`\lvert H - H_{rec}(t) \rvert \le \varepsilon`$ (104 m at t = 0); $`\lvert Q - \max(Q_{in} - [V(H_{rec}(t)) - V(H_{rec}(t - \Delta t))]/\Delta t,\ 0) \rvert \le \varepsilon`$ |
| 8 | dam 6 | $`\lvert Q - 0.6\,Q_{in} \rvert \le \varepsilon`$ |
| 9 | dam 7 | Printed H the same as dam 6; rows both above the floor and at the floor exist, and some row has $`\lvert Q - 0.6 \rvert \le \varepsilon`$ |
| 10 | volume of the closed system (all 34 rows of `Log.txt`) | the formula below |

```math
\left\lvert S - \frac{V_0 + \sum_{k=1}^{t/\Delta t} \sum_{s} Q_{src,s}(k\,\Delta t)\,\Delta t}{A} \right\rvert \le 10^{-9}\ \mathrm{m}
```

**Restart (`Check_damops.py restart`).** From a run that saves its state at 165 min and stops (`wrk_param_rt1.txt`;
`f_state_save = 1`), a run is restarted and continued to 330 min (`wrk_param_rt2.txt`; `f_state_restore = 1`); its rows after 165 min
in the seven dam CSV files (165 rows each) and S in `Log.txt` (17 rows) must match the straight run as strings. The row at the restart
time is not compared (its Qin and Qout are diagnostics that are not saved).

**Lake-level groundwater forcing (`Check_damops.py gwbal result_gw`; developer.md §188.3).** In all 34 rows of `Log.txt` of the
groundwater-forcing setting, the total water must match the volume of the closed system, and the groundwater storage must match the
soil capacity of the two lake cells (0 in the row at t = 0).

```math
\left\lvert S_{\mathrm{total}} - \frac{V_0 + \sum_{k=1}^{t/\Delta t} \sum_{s} Q_{src,s}(k\,\Delta t)\,\Delta t}{A} \right\rvert \le 10^{-9}\ \mathrm{m},
\qquad
\left\lvert S_{\mathrm{grnd}} - \frac{2\,s_d\,s_{y0}}{N} \right\rvert \le 10^{-9}\ \mathrm{m}\ \ (t > 0),
\qquad
S_{\mathrm{grnd}}(0) = 0
```

**Stop on invalid settings.** The following nine settings, made by replacing the line `! @BAD@` in `param.txt`, must stop at start-up
with the expected message.

| Replaced line | Reason for stopping |
|---|---|
| `dam_qon(1) = 0.5` | `dam_qon` is a parameter of mode 2 only (dam 1 is in mode 1) |
| `dam_hlim(3) = 101.0` | `dam_hlim` is for modes 1 and 2 only (dam 3 is in mode 4) |
| `dam_qout_val(:,1,1) = 0, 0.5` | `dam_qout_val` is for mode 4 only |
| `dam_qmax(2) = 0.5` | `dam_qmax` is smaller than `dam_qon` |
| `dam_qout_val(:,4,3) = 20, 0.6` | the times of the series decrease |
| `dam_tadashigaki(3) = 110.0` | the emergency release does not apply to modes 4 and 5 |
| `dam_hlim(1) = 111.0` | the restricted level is at or above the start of the emergency release |
| `fn_dam_h_val(4) = ''` and `dam_h_val(:,1,4) = 0, 99.0` | the level series lies outside the range from the minimum level to the surcharge level |
| `dam_lake(8) = 4` and more (adding release work 8) | an additional release work cannot draw from a lake operated by a level series (mode 5) |

`Run_MPI.sh N` computes with N ranks (default 2), compares the result with the same serial reference under the same condition
(`ULP=0`) and checks `Check_damops.py rules` (it does not run the restart, groundwater-forcing and stop checks).

## Results

![Results: discharge, level and judged differences of the seven dams and release works, and the volume of the closed system](figs/damops.webp)

**Figure 2** (a)–(e) Discharge (top; dashed lines are the formulas and the given series), level (middle) and the judged differences
(bottom; the light grey band is the tolerance $`1.5 \times 10^{-4}`$, and zero differences are drawn at $`10^{-8}`$) for each dam and
release work. (f) Volume of the closed system (S × valid area, and the initial storage + the cumulative sources) and their difference.

(a) Dam 1 keeps the level at 103 m and passes the inflow until the inflow exceeds 0.8 m³/s; in the rows of 25–237 min it releases 0.8
(storing until 132 min and drawing down afterwards), and from the row at 238 min it passes the inflow at the floor. (b) Dam 2 moves
through pass-through at the floor → constant rate → cap 1.0 → constant rate → return at $`Q_{on}`$ = 0.6 → pass-through at the floor
(above the floor the release lies on the dashed formula). (c) The release of dam 3 and the intake of dam 5 lie on the given series
(including the steps). (d) The level of dam 4 lies on the given level, and the release changes its step at 140 and 285 min, when the
level passes the HV break at 105 m. (e) Release work 7 reaches its own floor 100.5 m in the row at 180 min and from then on draws only
the 0.4 × inflow = 0.08 m³/s left after the main release (dam 6). (f) S × valid area lies on the initial storage + the cumulative
sources. All the differences in the bottom panels are of the size of the rounding of the CSV print (4 decimals) and lie inside the
tolerance band.

| Criterion | Result | Tolerance | Verdict |
|---|---|---|---|
| Regression | `Log.txt` and the seven dam CSV files are byte-identical to the reference | all printed digits agree | pass |
| 1 inflow | at most 1.7 × 10⁻⁵ (0 for dam 4) | 1.5 × 10⁻⁴ | pass |
| 2 spill | 0 in all dams and rows | 0 | pass |
| 3 dam 1 | difference 0 in the 212 rows above the floor; the 118 rows at the floor within the bounds | 1.5 × 10⁻⁴ | pass |
| 3 dam 2 | at most 5.0 × 10⁻⁵ in the 244 rows above the floor; the 86 rows at the floor within the bounds | 1.5 × 10⁻⁴ | pass |
| 3 dam 7 | at most 5.0 × 10⁻⁵ in the 179 rows above the floor; the 151 rows at the floor within the bounds | 1.5 × 10⁻⁴ | pass |
| 4 return of dam 1 | in the last row H = 103.0000 m, Q = 0.2000 = $`Q_{in}`$ | 1.5 × 10⁻⁴ | pass |
| 5 stages of dam 2 | all four visited | − | pass |
| 6 dams 3 and 5 | at most 3.3 × 10⁻⁵ and 0; the step at 30 min, the same level | 1.5 × 10⁻⁴ | pass |
| 7 dam 4 | at most 4.4 × 10⁻⁵ in the level and 4.1 × 10⁻⁵ in the release | 1.5 × 10⁻⁴ | pass |
| 8 dam 6 | at most 6.0 × 10⁻⁵ | 1.5 × 10⁻⁴ | pass |
| 9 dam 7 | the same level; visits both the cap and the floor | 1.5 × 10⁻⁴ | pass |
| 10 volume | at most 3.3 × 10⁻¹³ m over 34 rows | 10⁻⁹ m | pass |
| Restart | 7 dam CSV files × 165 rows and the 17 rows of S match | identical | pass |
| Groundwater forcing | $`S_{\mathrm{total}}`$ at most 1.9 × 10⁻¹³ m in 34 rows; $`S_{\mathrm{grnd}}`$ 1.4035 × 10⁻³ m from the first step (difference 1.8 × 10⁻¹⁶ m) | 10⁻⁹ m | pass |
| Stop | all 9 settings stop with the expected message | − | pass |

| Quantity | Analytic (continuous time) | Computed (recorded rows of the CSV) |
|---|---|---|
| highest level of dam 1 | 103.729 m (132.0 min, 14916 m³) | 103.7290 m (132 min, 14916.0 m³) |
| dam 1 releasing 0.8 | 24.0–237.0 min | rows of 25–237 min (at the floor from the row at 238 min) |
| dam 2 at the cap 1.0 | 48.0–84.0 min | rows of 49–84 min |
| highest level of dam 2 | 103.585 m (148.0 min, 14340 m³) | 103.5850 m (147 and 148 min; 14340.0 m³ in the row at 148 min) |
| dam 2 back at the floor | 261.5 min | at the floor from the row at 262 min |
| release of dam 4 | 0.3667, 0.0095, 2.2582 and 1.9407 m³/s | the same values (rows of 61–140, 141–180, 241–285 and 286–330 min) |
| release work 7 at the cap 0.6 | 28.0–124.0 min | rows of 29–124 min (0.5999 in the row at 28 min) |
| lake 6 reaching the floor 100.5 m | 179.4 min | at the floor from the row at 180 min (100.5022 m in the row at 179 min) |
| final storage of lake 3 | 20020 m³ (105.0035 m) | 20019.85 m³ (105.0035 m) |
| volume of the closed system (330 min) | 132000 m³ | S × A = 132000.000 m³ |

The differences between the analytic values and the recorded rows come from the inflow entering the capture zones one step (1 s)
late, the time discretisation that accumulates discharges at the end time of each step, and the records being rows every minute; they
are within one row in time and under 1 m³ in storage.

In the groundwater-forcing setting, each lake passes 20 m³ to the groundwater in the first step, and the total water is the same
before and after. Counting the lake volume multiplied by gv would make the lakes lose only 0.5 × 20 + 0.8 × 20 = 26 m³ while the
groundwater gains 40 m³, shifting $`S_{\mathrm{total}}`$ by 14 m³ / 28500 m² = $`4.9 \times 10^{-4}`$ m. The groundwater-forcing
criterion detects this error.

## Limitations

- The case confirms only that the rules work as written (as the implemented formulas); it does not check how well the rules reproduce
  real dam operation. The mode-2 form represents the constant-rate constant-release method up to the peak and does not represent the
  constant release after the peak (after the peak the release keeps falling along the formula, storing more than the real rule).
  Dam 2 also lowers its release from 1.0 to 0.6 in 84–148 min as the inflow falls.
- The emergency-release ramp and the spill above the surcharge level are not exercised (the highest level is the 105.5 m target of
  dam 4, below the start of the emergency release at 110.8 m). Neither are the stop of drawdown at the minimum level 100 m (dead
  storage) and the case in mode 5 where the inflow is too small for the target rise and the release becomes 0 (the smallest release in
  this case is 0.0095 m³/s).
- The tolerance $`1.5 \times 10^{-4}`$ of the criteria is set by the CSV print (4 decimals); errors in the formulas smaller than that
  are not caught. The overall water volume is checked by the volume conservation of criterion 10 ($`10^{-9}`$ m).
- The HV is a single three-point polyline; the linear HV (when `dam_hv` is omitted) is not used. Mode 3 (natural regulation) and
  mode 6 (external operation; [test/bmi_dam](../../bmi_dam/en/README.md)) are outside this case.
- The inflow is put directly into isolated capture zones by internal sources, so the arrival of a river at a lake, wide capture sets of
  a lake surface and the flow around the cells that receive releases are not checked (only the volume of the pond is seen).
- The groundwater forcing is exercised only where the forced value is capped at the soil capacity and the groundwater of the lake
  cells fills in the first step. The proportional reduction when the lake storage cannot meet the demand, fixed-level lakes, the return
  from the groundwater to the lake (when the lake level falls below the groundwater head) and the combination with lateral flow (the
  lake cells are isolated) are not exercised.

## How to run

```
make
./Run.sh            # serial: regression + criteria 1-10 + restart + groundwater forcing + stop checks (main run about 11 s of CPU on one thread; under 1 minute in total)
./Run_MPI.sh 2      # MPI (2 ranks; ./Run_MPI.sh 4 for 4 ranks)
python3 Fig.py      # draws figures 1 and 2 into figs/ (python3 Fig.py en draws the English ones into en/figs/)
```

The reference is regenerated with `./Run.sh -u` only after a human has checked the results (absolute rule 1 in CLAUDE.md). The per-push
CI runs `./Run.sh` and `./Run_MPI.sh 2`, and the nightly CI runs the case serially, with MPI (np = 1, 2, 4) and in a `-fcheck=all`
build.

| File | Contents |
|---|---|
| `param.txt` | settings (five internal sources, seven dams and release works; `! @BAD@` is the line the stop checks replace) |
| `data_damops/` | domain mask, ground, target level of dam 4 and building porosity of the groundwater-forcing setting (`mask.txt`, `z.txt`, `level4.txt`, `gv_gw.txt`) |
| `make_data.py` | script that writes `data_damops/` (the data are committed) |
| `Run.sh`, `Run_MPI.sh` | run, comparison with the reference, checks, restart, groundwater-forcing and stop checks (`Run_MPI.sh` only the regression and criteria 1–10) |
| `Check_damops.py` | criteria 1–10 (`rules`), the restart agreement (`restart`) and the water balance of the groundwater forcing (`gwbal`) |
| `reference/` | `Log.txt`, the seven dam CSV files and `param.txt` to compare with, and the build record (`env/`) |
| `Fig.py` | figures 1 and 2 (the setup from `param.txt` and `data_damops/`, the results from `result/`) |
| `result/`, `result_rt1/`, `result_rt2/`, `result_gw/` | results of the straight run, the run saved at 165 min and stopped, the restarted continuation and the groundwater-forcing setting (`Log.txt`, dam CSV files in `dams/`) |
| `wrk_param_*.txt`, `wrk_save_rt/` | derived settings that `Run.sh` writes each time by string replacement in `param.txt`, and the saved state |

## Related documents

- [Internal hydraulic structures](../../../docs/en/users_guide/structure.md#dams-and-lakes-list_struct_dam) — dams and lakes (operating rules from practice, replaying operation records, multiple release works, parameters)
- [Hydraulics of structures and boundaries](../../../docs/en/users_guide/hydraulics.md#4-operation-of-dams-and-lakes) §4 — the rule formulas and their sources, what cannot be done
- [Internal hydraulic structures — forcing the groundwater head to the lake level](../../../docs/en/users_guide/structure.md#forcing-the-groundwater-head-to-the-lake-level-dam_gw) — how `dam_gw` works and its parameters
- developer.md §132 (extension of the operation rules; §132.4 is this verification), §22 (design of dams and lakes) and §188.3
  (fix of the groundwater-forcing volume and this setting)
- [test/damwq](../../damwq/en/README.md) (water quality of a mode-1 dam) and [test/bmi_dam](../../bmi_dam/en/README.md) (external operation in mode 6)

## References

[^mlit19]: Water and Disaster Management Bureau, Ministry of Land, Infrastructure, Transport and Tourism (2019): Technical Criteria for River Works, Planning, technical materials, Facility layout planning, Chapter 2, Chapter 2-1, Section 3 Reservoirs (dams), 3.1.2 Flood-control methods and 3.1.3 Flood-control capacity (March 2019 edition). https://www.mlit.go.jp/river/shishin_guideline/gijutsu/gijutsukijunn/keikaku/pdf/2-1-3_g.pdf (definitions of the constant-rate constant-release, constant-release, natural-regulation and variable-rate methods; the lower end of the flood-control capacity = the normal highest level or the flood-storage preparation level; release in advance when a flood is expected)
