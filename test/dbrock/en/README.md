# test/dbrock — Self-cover, conservation and alternating runs of rock erosion by debris flows (rock_kdb)

> English mirror of test/dbrock/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks the erosion of rock by the flowing mixture in debris-flow event runs (`f_debris = 1`), the debris-flow
term `rock_kdb` of bedrock incision `f_rockinc`. In a steep channel carrying a steady mixture, the cover thickness of each
cell is compared with the analytical self-cover solution; a debris flow in a closed box checks the conservation of solids
and the ledger; an alternating chain flood → debris flow → flood and a restart from a mid-run save check that the
cumulative incision carries on. There is no reference: the case is judged by the analytical solution, conservation, bit
identity and the messages of the stops. The mechanism is described in the
[chapter on sediment and landform change](../../../docs/en/users_guide/geomorph.md#rock-erosion-by-debris-flows-rock_kdb),
and the equations and sources in the
[supplement on sediment transport, hillslope and long-term processes](../../../docs/en/users_guide/sediment.md#bedrock-incision-by-flowing-water-f_rockinc).

The largest relative difference from the analytical self-cover solution is 1.7e-15 (tolerance 1e-9; τ_d = 677.2 Pa), and
8.9e-16 over ±5 mm two-cell bumps as well. Crest rows erode 8 % more than trough rows, so the bumps of the rock surface
shrink. In the closed box the residual of all solids is 6.4e-14 m³ and the relative difference between the solids of the
mobile layer and the ledger is 2.0e-9 (the rounding of the nine digits printed for the ledger).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: channel plan, initial cover and erodibility multiplier by row, db8 bumps, db2 box, db5 chain](figs/setup.webp)

**Figure 1** Setup. (a) Channel plan (north at the left). Clear water and sediment enter a channel one cell wide
(column 2) between dry ground 2 m above the bed at the north cell (2, 1); the south edge is a free outflow. Yellow marks
rows 11–50, which are compared with the analytical solution. (b) Initial cover and (c) erodibility multiplier by row. The
cover has a 4-row period and the multiplier a 9-row period, so their combination varies over the 40 rows judged. Rows with
multiplier 0 do not erode. (d) db8 bumps (rows 18–27 enlarged). Even rows are crests; the downstream slope is 0.21 on
crests and 0.19 in troughs. (e) Long profile of the closed box of db2. The soil of the release zone is mobilised at
t = 1 s and runs down. (f) Alternating chain of db5 (top) and restart from a mid-run save of db2 (bottom).

| Item | Value |
|---|---|
| Channel (db1, db3, db5, db8) | 3 × 60 cells, Δx = 1 m. A channel one cell wide in column 2, with dry ground 2 m above the bed on both sides |
| Bed slope, roughness | 0.2 to the south, n = 0.05 |
| Inflow, outflow | Section inflow at the north cell (2, 1): clear water 0.5 m³/s with sediment h_s/h = 0.5 (C = 1/3). Free outflow at the south edge (`f_bc_s = 1`) |
| Mixture | No exchange (`f_dbed = 0`), Manning resistance (`f_dbres = 0`). Steady after about 60 s (h = 0.155 m, h_s = 0.077 m, velocity 3.26 m/s) |
| Debris-flow term | k_d = 1 × 10⁻³ m/s, τ_cd = 300 Pa, m_d = 1.5, H* = 0.05 m. db_cmin and db_vstop at their defaults (0.02, 0.05 m/s) |
| Initial cover, multiplier | Cover sd = 0.02 (j mod 4) m (0–0.06 m; `sd_db1.txt`), multiplier f_r = 0.25 ((i + 4j) mod 9) (0–2; `fr_db1.txt`) |
| Landform updates | db1, db3, db8: dt_geomorph = 100 s (first update at t = 100 s, after the flow has become steady; 6 updates up to 600 s). db1_dtg: 200 s (3 updates). db2, db5: every step |
| Box (db2, db5_rt) | 10 × 40 cells (Δx = 1 m), walls all round. Slope 0.4 for y < 25 m, flat beyond. n = 0.03. Cover 0.02 m; the release zone (rows 3–8) has 0.6 m of soil, of which 0.5 m is mobilised at t = 1 s (saturation 1). Takahashi-type E-D (`f_dbed = 1`), Coulomb + Manning (φ = 30°), slow-flow freezing. m_d at its default of 1 |
| Run time | db1, db3, db8: 600 s (dt = 0.05 s); db2: 20 s (dt = 0.02 s); db5 chain: 100 + 100 + 50 s |
| Output used for judging | state.dat of the save (h, z, sd, h_s; double precision), geomorph_rockinc.dat (cumulative incision Ri), the ledger in the screen output |

There are 16 configurations. The five DB7 configurations are db1 with an input error.

| Configuration | File | Content | Items judged |
|---|---|---|---|
| db1 | `param_db1.txt` | Only the debris-flow term acts on the steady mixture of the channel. Without exchange the product stays in place, and neither z nor the flow changes | DB1-1, DB1-3, DB1-4 |
| db1_dtg | `param_db1_dtg.txt` | db1 with twice the update interval (200 s) | DB1-2 |
| db3_cmin | `param_db3_cmin.txt` | db_cmin = 0.5 (larger than C = 1/3) | DB3 |
| db3_vstop | `param_db3_vstop.txt` | db_vstop = 10 m/s (larger than the steady velocity of 3.26 m/s) | DB3 |
| db8 | `param_db8.txt` | Channel and flow of db1 on bare rock with multiplier 1, and ±5 mm two-cell bumps on rows 11–50 | DB8-1, DB8-2 |
| db2 | `param_db2.txt` | Debris flow in a box with walls all round (with E-D). The rock erodes where the cover is thin, and the product enters the mobile layer | DB2-1 to DB2-4 |
| db5_rt1 → db5_rt2 | `param_db5_rt1.txt`, `param_db5_rt2.txt` | db2 saved at t = 10 s and restarted with `f_state_restore = 1` up to 20 s | DB5-0 |
| db5_f1 → db5_d → db5_f2 | `param_db5_f1.txt`, `param_db5_d.txt`, `param_db5_f2.txt` | In the channel, a flood of 100 s (`f_fluvial` and plucking by flowing water; k_p = 1 × 10⁻⁴ m/s, τ_c = 100 Pa) → a debris flow of 100 s (the flow of db1) → a flood of 50 s, chained with `f_state_restore = 2` | DB5-1 to DB5-4 |
| db7_kp and four others | `param_db7_*.txt` | Input errors (table in Pass criteria) | DB7 |

## Theory

**Driving stress and lowering rate.** When the quasi-static driving stress $`\tau_d`$ of the flowing mixture exceeds a
threshold, bare rock erodes at a power of the excess stress. The cover (thickness $`H`$ = sd of the mobile layer) shields
the rock by the exposure $`e^{-H/H_*}`$, and the eroded rock becomes mobile layer of the same thickness.

```math
\tau_d = \rho_w\,(1 + sC)\,g_e\,h_t \tan\theta_f,\qquad
E_{d0} = f_r\,k_d \max\!\left(\frac{\tau_d}{\tau_{cd}} - 1,\ 0\right)^{m_d},\qquad
\frac{dR}{dt} = -E_{d0}\,e^{-H/H_*},\qquad \frac{dH}{dt} = E_{d0}\,e^{-H/H_*}
```

$`\theta_f`$ is the bed slope in the flow direction, taken as the one-sided difference to the downstream neighbour in the
flow direction (developer.md §89.24, in Japanese). The effective gravity is that of the momentum equation,
$`g_e = g/(1 + \lvert\nabla z\rvert^2)`$, where $`\lvert\nabla z\rvert`$ is the ground slope of the cell (the minmod of the
differences to the two neighbours along each axis; developer.md §91). Only cells where a dense mixture ($`C \ge`$
`db_cmin`) is moving (velocity ≥ `db_vstop`) erode. The excess form of the quasi-static stress belongs to the same class
as erosion laws in flow depth and slope[^mcguire23]; the form and the combination of coefficients are ENCflow's own. The
impacts of the bouldery front, which carry the erosion in observations[^stock06], are not resolved separately by the
single-layer mixture and are included in the coefficients. The exponential cover is the form of SPACE[^shobe17], and the
observation that a deposit about 5 cm thick shields the bed from impacts[^mccoy13] guides $`H_*`$. Turning the eroded rock
1:1 into mobile layer of the same thickness is ENCflow's own simplification.

In the uniform channel $`\lvert\nabla z\rvert = \tan\theta_f`$ = 0.2, so for the steady flow ($`h_t`$ = 0.232 m,
$`C`$ = 1/3)

```math
\tau_d = 1000 \times \Bigl(1 + \frac{1.65}{3}\Bigr) \times \frac{9.8}{1 + 0.2^2} \times 0.232 \times 0.2 = 677\ \mathrm{Pa},
\qquad
E_{d0} = f_r \times 10^{-3} \times \Bigl(\frac{677}{300} - 1\Bigr)^{1.5} = 1.41 \times 10^{-3}\,f_r\ \mathrm{m/s}
```

applies.

**Analytical self-cover solution.** In steady flow without exchange $`E_{d0}`$ does not change in time, so the equation
for $`H`$ is linear in $`e^{H/H_*}`$ and integrates exactly. The time integration is the propagator of the exact solution
with the hydraulics frozen at the start of each update, so it does not depend on the update interval.

```math
\frac{d}{dt}\,e^{H/H_*} = \frac{E_{d0}}{H_*}
\quad\Longrightarrow\quad
e^{H/H_*} - e^{H_0/H_*} = \frac{E_{d0}\,T}{H_*},
\qquad
H^{n+1} = H^n + H_*\ln\!\left(1 + \frac{E_{d0}\,\Delta t_s}{H_*}\,e^{-H^n/H_*}\right)
```

$`T`$ = 600 s is the elapsed landform time (6 updates of 100 s). The product enters the mobile layer, so
$`z = R + H`$ does not change and the cumulative incision $`R_i`$ equals $`H - H_0`$. Rows with multiplier 0 have
$`E_{d0}`$ = 0 and do not erode.

**Slopes over bumps.** The ground of db8 is $`z_j = z^{(1)}_j + \varepsilon(-1)^j`$ ($`\varepsilon`$ = 5 mm). The slope
in the flow direction is the one-sided downstream difference, so it is $`0.2 + 2\varepsilon/\Delta x`$ = 0.21 on crest rows
(even $`j`$) and 0.19 on trough rows, while the minmod of the ground slope takes the gentler difference, 0.19, on every row.
Crest rows have the larger $`\tau_d`$ even though their flow is shallower, so crests erode more and the bumps of the rock
surface shrink. With a central difference every row would have 0.2, and the shallow crest rows would be left uneroded, so
the bumps would grow (developer.md §89.23). $`E_{d0}`$ does not change in time on any row, so the analytical solution with
$`H_0`$ = 0 holds on each row.

**Conservation in a closed box.** No solids enter or leave a box with walls all round. Rock erosion does not change
$`z`$, and erosion and deposition only move solids between the flow and the bed, so all solids are conserved. The solids
of the mobile layer and the flow grow by the solid part of the bulk volume of eroded rock $`V_d`$ (the ledger). The rock
surface $`R = z - \mathrm{sd}`$ drops by the rock erosion.

```math
\sum h_s A + (1-\lambda)\sum (z - z_0) A = 0,\qquad
\sum h_s A + (1-\lambda)\sum (\mathrm{sd} - \mathrm{sd}_0) A = (1-\lambda)\,V_d,\qquad
(\mathrm{sd} - \mathrm{sd}_0) - (z - z_0) = R_i
```

**Carrying on in alternating runs.** When stages are chained with `f_state_restore = 2`, the cumulative incision
$`R_i`$ is restored as well and carries on. The sum of the increments of a stage, $`\sum \Delta R_i A`$, equals the ledger of
that stage (the bulk volume of rock eroded, by plucking in a flood and by the debris-flow term in a debris flow). When a
flood stage, which has no process that carries the sediment $`h_s`$ of the flow, restores the save after a debris flow
($`h_s > 0`$), the initialisation deposits $`h_s`$ on the bed in place (raising $`z`$ and sd by $`h_s/(1-\lambda)`$, with
$`h_s`$ = 0; developer.md §89.20). Exchange, bed load and this deposition move $`z`$ and sd by the same amount, so each stage
has $`\Delta R + \Delta R_i = 0`$.

| Symbol | Meaning | Unit |
|---|---|---|
| $`\tau_d`$, $`\tau_{cd}`$ | Quasi-static driving stress, threshold (`rock_taucdb`) | Pa |
| $`\rho_w`$, $`s`$ | Density of water (1000), submerged specific gravity of sediment (`fluv_sgrav` = 1.65) | kg/m³, — |
| $`h`$, $`h_s`$, $`h_t`$ | Water depth, column of sediment in the flow, mixture depth $`h + h_s`$ | m |
| $`C`$ | Volumetric concentration of the mixture $`h_s/h_t`$ | — |
| $`g`$, $`g_e`$ | Gravitational acceleration (9.8), effective gravity | m/s² |
| $`\theta_f`$ | Angle of the bed slope in the flow direction | — |
| $`E_{d0}`$ | Lowering rate of bare rock | m/s |
| $`f_r`$, $`k_d`$, $`m_d`$ | Erodibility multiplier (`fn_rock`), rate coefficient (`rock_kdb`), exponent (`rock_mdb`) | —, m/s, — |
| $`H`$ = sd, $`H_0`$, $`H_*`$ | Thickness of the mobile layer (cover), its initial value, cover length (`rock_hstar`) | m |
| $`R`$, $`R_i`$ | Rock surface $`z`$ − sd, cumulative incision (`Ri`) | m |
| $`T`$, $`\Delta t_s`$ | Elapsed landform time, update interval | s |
| $`\lambda`$, $`A`$ | Porosity (`fluv_porosity` = 0.4), cell area | —, m² |
| $`V_d`$ | Ledger: bulk volume of rock eroded (screen output at the end) | m³ |
| $`\varepsilon`$ | Amplitude of the db8 bumps (0.005) | m |

## Pass criteria

`Run.sh` runs `Check_dbrock.py` (DB1, DB3, DB2, DB5, DB8), checks DB5-0 with cmp and DB7 by the messages of the stops.
There is no comparison with a reference. `Check_dbrock.py` recomputes $`E_{d0}`$ from $`h`$, $`h_s`$ and $`z`$ of the save
with the equations above.

**DB1 (db1, db1_dtg).** On the 35 rows of rows 11–50 whose multiplier is not 0, with $`H`$ = sd (save_db1) and
$`T`$ = 600 s,

```math
\text{(DB1-1)}\ \max_j\left\lvert\frac{e^{H_j/H_*} - e^{H_{0,j}/H_*}}{E_{d0,j}\,T/H_*} - 1\right\rvert < 10^{-9},
\qquad
\text{(DB1-2)}\ \max_j\frac{\lvert \mathrm{sd}_j^{\,\mathrm{dtg}} - \mathrm{sd}_j\rvert}{\mathrm{sd}_j} < 10^{-12}
```

(DB1-3) On the rows of rows 11–50 with multiplier 0 (5 rows; there must be at least one),
$`\max(\lvert R_i\rvert, \lvert \mathrm{sd} - \mathrm{sd}_0\rvert)`$ = 0 exactly.
(DB1-4) On all 60 rows of the channel, $`\max\lvert z - z_0\rvert < 10^{-12}`$ m.

**DB3 (db3_cmin, db3_vstop).** On all cells, $`\max\lvert R_i\rvert`$ = 0 and $`\max\lvert \mathrm{sd} - \mathrm{sd}_0\rvert`$ = 0 exactly.

**DB2 (db2).** With sums over all 400 cells of the box ($`A`$ = 1 m²) and the ledger $`V_d`$ of the screen output,

```math
\text{(DB2-1)}\ \Bigl\lvert \sum h_s A + (1-\lambda)\sum (z - z_0)A \Bigr\rvert < 10^{-10}\max\Bigl(1,\ \sum h_s A\Bigr),
\qquad
\text{(DB2-2)}\ \left\lvert \frac{\sum h_s A + (1-\lambda)\sum (\mathrm{sd} - \mathrm{sd}_0)A}{(1-\lambda)\,V_d} - 1\right\rvert < 10^{-7}
```

Both sides of DB2-1 are in m³, and the right-hand side is 9.1e-10 m³ in this configuration (`Check_dbrock.py` also prints the
tolerance after the multiplication by $`\max(1, \sum h_s A)`$).
(DB2-3) $`\max\lvert(\mathrm{sd} - \mathrm{sd}_0) - (z - z_0) - R_i\rvert < 10^{-12}`$ m and $`\lvert\sum R_i A / V_d - 1\rvert < 10^{-7}`$.
(DB2-4) $`V_d > 10^{-3}`$ m³ and $`\max\lvert z - z_0\rvert > 10^{-3}`$ m (rock erosion and E-D were active).

**DB5 (db5_rt, db5_f1 → db5_d → db5_f2).** (DB5-0) state.dat and geomorph_rockinc.dat of save_db5_rt and save_db2 are
bit-identical (cmp). With the ledger $`V_k`$ of stage $`k`$ = 1, 2, 3 of the chain (the plucked message for a flood and the
eroded message for the debris flow) and $`\Delta`$ the difference between the saves at the ends of the stages,

```math
\text{(DB5-1)}\ \max_k\left\lvert\frac{\sum \Delta R_i A}{V_k} - 1\right\rvert < 10^{-7},
\qquad
\text{(DB5-2)}\ \left\lvert\frac{V_{\mathrm{dep}}}{\sum h_s A} - 1\right\rvert < 10^{-7},
\qquad
\text{(DB5-4)}\ \max\,\lvert \Delta R + \Delta R_i\rvert < 10^{-12}\ \mathrm{m}
```

DB5-1 also requires the smallest $`\Delta R_i`$ of stages 2 and 3 to be 0 or more, and $`\min_k V_k > 10^{-3}`$ m³. In DB5-2,
$`V_{\mathrm{dep}}`$ is the message of the initialisation of stage 3 (deposited … m3 (solid)) and $`\sum h_s A`$ is the value of
the save of the debris-flow stage, which must also exceed $`10^{-3}`$ m³. (DB5-3) $`\max\lvert h_s\rvert`$ = 0 exactly at the
end of stage 3. DB5-4 is taken over all cells of stages 2 and 3.

**DB7 (input errors).** Each configuration stops with a non-zero exit code, and its screen output contains the following
message (`grep -F`).

| Configuration | Error | Expected message |
|---|---|---|
| db7_kp | Plucking by flowing water in a debris-flow configuration (`rock_kp = 1e-5`) | `f_rockinc uses only the debris-flow term` |
| db7_tauc | No `rock_taucdb` | `requires rock_taucdb > 0` |
| db7_cmin | `db_cmin = 0` | `requires db_cmin in (0, C*)` |
| db7_nodb | `rock_kdb` in a bed-load configuration without `f_debris` | `rock_kdb > 0 requires f_debris=1` |
| db7_none | No process that erodes rock (`f_fluvial`, `f_debris`) | `requires f_fluvial=1 (bed load carries the plucked rock) or f_debris=1` |

**DB8 (db8).** On the 40 rows 11–50,

```math
\text{(DB8-1)}\ \max_j\left\lvert\frac{e^{H_j/H_*} - 1}{E_{d0,j}\,T/H_*} - 1\right\rvert < 10^{-9},
\qquad
\text{(DB8-2)}\ \frac{\sum_{j=11}^{50} (-1)^j R_{i,j}}{\sum_{j=11}^{50} R_{i,j}} > 0
```

## Results

![Results: comparison with the analytical self-cover solution, incision over the bumps, incision of the alternating runs, incision in the box, judged values and tolerances](figs/result.webp)

**Figure 2** Results. (a) Cover of db1 after 600 s. Grey bars are the initial cover, horizontal ticks the analytical
solution and dots the run; "0" marks rows with multiplier 0. (b) Cumulative incision over the db8 bumps. Crest rows (even)
erode more than trough rows. (c) Long profiles of the cumulative incision after each stage of db5. (d) Cumulative incision in
the box of db2 at 20 s (north at the left; the dashed frame is the release zone). (e) Ratio of the judged value to the
tolerance (log scale; above 1 fails. The tolerance of DB2-1 is 9.1e-10 m³).

| Item | Value | Tolerance |
|---|---|---|
| DB1-1 analytical solution | 1.67e-15 (τ_d = 677.2 Pa, C = 1/3) | 1e-9 |
| DB1-2 update interval | 1.92e-16 | 1e-12 |
| DB1-3 multiplier 0 | 0 on 5 rows | 0 |
| DB1-4 z unchanged | 3.55e-15 m | 1e-12 m |
| DB3 concentration and velocity gates | Changes of Ri and sd are 0 in both configurations | 0 |
| DB2-1 all solids | −6.39e-14 m³ | 9.1e-10 m³ |
| DB2-2 solids of the mobile layer | 0.7467921795 m³ against (1 − λ) × ledger 0.7467921780 m³ (relative 2.0e-9) | 1e-7 |
| DB2-3 cumulative incision | 3.07e-14 m; ΣRi A / ledger − 1 = 1.99e-9 | 1e-12 m; 1e-7 |
| DB2-4 activity | Ledger 1.245 m³; largest absolute z − z0 0.475 m | above 1e-3 m³ and 1e-3 m |
| DB5-0 restart | state.dat and geomorph_rockinc.dat both bit-identical | bit identity |
| DB5-1 incision carries on | 2.88e-9 (ledgers 1.2034, 3.0457, 0.38155 m³); smallest increment 0 | 1e-7; 0 or more |
| DB5-2 deposition of the residual sediment | Message 4.651320300 m³, Σh_s A 4.651320305 m³ (relative 1.0e-9) | 1e-7 |
| DB5-3 h_s = 0 | 0 | 0 |
| DB5-4 rock surface | 8.22e-14 m | 1e-12 m |
| DB7 input errors | All 5 configurations stop with the expected message | — |
| DB8-1 analytical solution | 8.88e-16 (τ_d = 648.3–710.5 Pa) | 1e-9 |
| DB8-2 crests erode more | +0.0385 | above 0 |

- **Self-cover (DB1).** The steady mixture has h = 0.155 m and h_s = 0.077 m, and the lowering rate of bare rock with
  multiplier 1 is 1.41 × 10⁻³ m/s (derived). After 600 s the cover is 0–18.1 cm. The largest increase of the cover in one
  update is 1.89 times H* (max increment per update / H* in the screen output; first update of row 24, bare rock with
  multiplier 2), but the propagator is exact, so doubling the update interval changes sd by a relative 1.9e-16. Rows 2–10
  and 51–59, outside the judged rows, also match the analytical solution to 1.2e-15 (derived). Rows 1 (inflow) and 60
  (outflow) are not judged.
- **Gates (DB3).** Outside the concentration and velocity gates the changes of Ri and sd are exactly 0.
- **Closed box (DB2).** In 20 s the released sediment runs down the slope, and the rock erodes in 240 of the 400 cells
  (derived). The ledger is 1.245 m³ and the largest Ri, 14.5 mm, lies in row 9 (columns 5 and 6), just downstream of the release
  zone (derived). E-D changes the bed by up to 0.47 m. The residual of all solids is at the level of rounding errors, and the
  relative difference of 2.0e-9 between the solids of the mobile layer and the ledger is at the level of the rounding of the
  printed ledger (nine digits).
- **Restart (DB5-0).** The run restarted from the save at 10 s is bit-identical to the straight run, and the ledgers of
  the two halves (0.963604632 + 0.281049001 m³) add up to the ledger of the straight run, 1.24465363 m³, to the printed digits.
- **Alternating runs (DB5).** The ledgers of the stages are 1.203 m³ (flood), 3.046 m³ (debris flow) and 0.382 m³
  (flood), and the largest increments of the cumulative incision are 5.07 cm (row 6), 9.38 cm (row 24) and 2.27 cm (row 6)
  (derived). The save after the debris flow holds 4.651 m³ of solids in the flow; the initialisation of stage 3 deposits
  them in place, and h_s is 0 at the end. Both flood stages print a note that the thin-layer drainage rate × update interval
  exceeds 0.5 (0.549, 0.563). The note says that the cover dynamics of the flood stages depend on the update interval; it
  does not affect the DB5 criteria (agreement with the ledgers and the relation of the rock surface).
- **Bumps (DB8).** τ_d is 695–711 Pa on crest rows and 648–651 Pa on trough rows; the mean Ri is 15.0 cm on crest rows
  and 13.9 cm on trough rows (8.0 % more; derived). The crest row with τ_d = 695 Pa is row 50, whose downstream row 51 has
  no bump.
- **Sensitivity of the criteria (runs not in Run.sh; developer.md §89.24 and §91).** An executable that takes the bed
  slope in the flow direction as a central difference gives DB8-1 = 0.14 and DB8-2 = −0.0050 (trough rows erode more and
  the bumps grow), and fails both. An executable that takes the effective gravity from the slope in the flow direction as
  g cos²θ_f (g_e 0.8 % smaller on crest rows) gives DB8-1 = 2.0e-2 and fails.
- **Margins.** The judged values are at most 9 % of their tolerances (the largest is DB5-4, 8.22e-14 m). DB2-2, DB5-1
  and DB5-2 compare with the ledger printed on the screen (nine digits), so they come out around 1e-9.

## Limitations

- The erosion law (the excess form of the quasi-static driving stress) and its combination of coefficients are
  ENCflow's own, and `rock_kdb` and `rock_taucdb` have no standard values in the literature. This case checks that the
  implementation follows the equations (`Check_dbrock.py` recomputes $`E_{d0}`$ with the same equations) and that the time
  integration is exact, conserves and carries on; it does not check that the erosion rate matches the field.
- The analytical solution covers only steady flow in a uniform channel ($`E_{d0}`$ constant over all updates). For the
  unsteady debris flow (db2) only conservation and the ledger are checked; the distribution and amount of erosion are not
  compared with an independent solution. $`\tau_d`$ is recomputed from the computed hydraulics, so the correctness of the
  steady flow depth is left to the debris-flow case ([test/debris](../../debris/en/README.md)).
- The channel flows down the steepest slope. $`g_e`$ and $`\tau_d`$ for cells where the flow crosses a slope obliquely
  ($`\theta_f < \theta`$) are not checked here (developer.md §91). The bumps of db8 lie only along the flow (direction j).
- Impact erosion concentrated at the bouldery front is not resolved separately by the single-layer mixture and is
  included in the calibrated coefficients.
- The first 100 s of DB1 (while the flow becomes steady) have no landform update. Bit identity under the band
  decomposition of MPI is checked by `Run_MPI.sh`.
- Bedrock incision by flowing water is covered by [test/rockinc](../../rockinc/en/README.md), and the erosion of one debris
  flow along a valley profile and its comparison with a clear-water flood by the example
  [examples/debris_bedrock](../../../examples/debris_bedrock/en/README.md).

## How to run

```bash
make
python3 make_init.py   # regenerate the inputs (bundled; only when you change them)
./Run.sh               # serial; about 1 minute or less on one thread
./Run_MPI.sh 2         # MPI (after Run.sh; byte comparison with save_*_serial)
python3 Fig.py         # figures (figs/; python3 Fig.py en → en/figs/ for English)
```

The pass or fail is decided by `Check_dbrock.py` (DB1, DB2, DB3, DB5, DB8), the cmp in `Run.sh` (DB5-0) and the check of
the messages of the stops (DB7); there is no comparison with a reference. `Run_MPI.sh` runs the same checks under MPI and
compares state.dat and geomorph_rockinc.dat of the saves byte by byte with the serial `save_*_serial/`.

| File | Content |
|---|---|
| `make_init.py` | Inputs for the ground of the channel, the db8 bumps and the box, the initial cover, the erodibility multiplier and the release depth (constants maintained in pairs with `param*.txt` and `Check_dbrock.py`) |
| `param_*.txt` | The 16 configurations (table of configurations) |
| `Check_dbrock.py db1 / db3 / db2 LOG / db5 / db8` | The checks (state.dat and geomorph_rockinc.dat read in double precision; ledgers from the screen output) |
| `Run.sh` / `Run_MPI.sh N` | Runs and checks of all configurations. Copies the save after each stage of the chain to `save_db5_<stage>/` and duplicates all saves to `save_*_serial/` |
| `Screen_*.log` | Screen output of each configuration (ledgers, messages of the stops) |
| `save_*/` | state.dat and geomorph_rockinc.dat used by the checks |
| `Fig.py` | Figures 1 and 2 (drawn from the double-precision values of the saves) |

## Related documents

- [Chapter on sediment and landform change](../../../docs/en/users_guide/geomorph.md#rock-erosion-by-debris-flows-rock_kdb) —
  use and parameters of rock erosion by debris flows, alternating runs with floods
- [Supplement on sediment transport, hillslope and long-term processes](../../../docs/en/users_guide/sediment.md#bedrock-incision-by-flowing-water-f_rockinc) — equations and sources
- [Supplement on debris flow, slope failure and moving bed layer](../../../docs/en/users_guide/massflow.md) — single-layer mixture, resistance laws, erosion and deposition laws
- [Suspend and restart](../../../docs/en/users_guide/restart.md) — `f_state_restore` = 1, 2
- developer.md §89.18 (decisions), §89.19 (implementation), §89.20 (residual sediment in alternating runs), §89.23 and
  §89.24 (two-cell bumps and one-sided difference), §91 (effective gravity) (in Japanese)
- [test/rockinc](../../rockinc/en/README.md), [test/debris](../../debris/en/README.md), [examples/debris_bedrock](../../../examples/debris_bedrock/en/README.md)

## References

[^stock06]: Stock, J. D. and Dietrich, W. E. (2006): Erosion of steepland valleys by debris flows. *Geol. Soc. Am. Bull.*, 118(9/10), 1125–1148. doi:10.1130/B25902.1 (inertial normal stress eqs. (5) and (11); erosion law eqs. (14), (15) and (18))
[^mcguire23]: McGuire, L. A., McCoy, S. W., Marc, O., Struble, W. and Barnhart, K. R. (2023): Steady-state forms of channel profiles shaped by debris flow and fluvial processes. *Earth Surf. Dynam.*, 11(6), 1117–1143. doi:10.5194/esurf-11-1117-2023 (checked against the abstract: a family of erosion laws in flow depth and slope)
[^shobe17]: Shobe, C. M., Tucker, G. E. and Barnhart, K. R. (2017): The SPACE 1.0 model. *Geosci. Model Dev.*, 10, 4577–4604. doi:10.5194/gmd-10-4577-2017 (the exponential cover form checked in the Landlab source)
[^mccoy13]: McCoy, S. W., Tucker, G. E., Kean, J. W. and Coe, J. A. (2013): Field measurement of basal forces generated by erosive debris flows. *J. Geophys. Res. Earth Surf.*, 118, 589–602. doi:10.1002/jgrf.20041 (checked against the abstract: the bedrock floor was lowered by 36 to 64 mm over the observation period; a deposit about 5 cm thick shields the bed from impacts)
