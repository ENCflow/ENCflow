# test/rockinc — bedrock incision by flowing water (f_rockinc): self-cover, quasi-steady cover and steady long profiles under uplift

> English mirror of test/rockinc/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks bedrock incision by flowing water in the landform-change module (`f_rockinc = 1` in `&list_geomorph`). In a
channel one cell wide it checks the analytical self-cover solution of plucking (T2), the quasi-steady cover from plucked rock
and from abrasion (T3) and the steady long profiles under uplift (T8, T11), and it also looks at conservation in a closed box
(T4), byte identity of restarts (T5) and the bed shear stress of steep uniform flow and of sheet flow (T9, T10). There is no
reference; the case is judged by analytical and quasi-analytical solutions, conservation and byte identity. The mechanism is in
[the sediment and landform change chapter](../../../docs/en/users_guide/geomorph.md#bedrock-incision-by-flowing-water-f_rockinc),
and the equations and sources are in
[the explanation of sediment transport and hillslope processes](../../../docs/en/users_guide/sediment.md#bedrock-incision-by-flowing-water-f_rockinc).

The relative difference from the analytical self-cover solution is 4.1e-8 (tolerance 1e-5; the cover is 0.0961 m = 1.92 H* in
all 60 cells), and changing the update interval and the acceleration factor changes the cover by only 1.6e-10. The quasi-steady
cover agrees with the recurrence to 4.0e-4, the hump of abrasion agrees with the theory within 1.3e-4, and the solids in the
closed box close against the ledger within 4.0e-10. The steady slopes under uplift are gentler than the quasi-analytical
solution everywhere, with the largest difference from 2.2 % (no head supply) down to 0.5 % (supply ratio 0.8) (tolerance 5 %).
The τ_b of steep uniform flow matches the uniform-flow balance to 1.0000–1.0001 with the default `f_opening_dynamic = 3`, and
comes out 28 % too large at slope 0.2 when 2 is set explicitly.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of the channel one cell wide, layers and processes of a cell, cross-section of the steep channel, planes of the sheet flow, erodibility of the closed box](figs/setup.webp)

**Figure 1** Setup. (a) Plan of the channel one cell wide (north at the left; vertical scale stretched). Column 2, between dry
ground 2 m above the bed, is the channel; water enters by a section inflow at cell (2, 1) at the north end, and the south edge
is a free outflow. The arrows mark the rows judged for T8 and T11 (rows 15–58) and for the hump of abrasion (rows 21–50). In
T8 and T11 the outlet cell (black) neither uplifts nor erodes, as a fixed base level. (b) Sketch of the layers and processes of
a cell. (c) Cross-section of the steep channel five cells wide of T9. The middle column 4 and the column 2 at the wall are
judged. (d)(e) Planes of the sheet flow of T10 (0° along the grid axis and 45° along the diagonal). The dots are the cells
measured at flow lengths L = 10–50 m. (f) Erodibility multiplier of the closed box of T4: 0 (does not erode) in rows 45–55,
0.5 in the western half and 1 in the eastern half; the dashed circle is the extent of the initial water hump.

| Item | Value |
|---|---|
| Channel (T2, T3, T5, T7, T8, T11) | 3 × 60 cells, Δx = 1 m, slope 0.01 to the south, n = 0.04. The channel is column 2, one cell wide, with dry ground 2 m above the bed on both sides |
| Inflow and outflow | Section inflow Q = 0.336 m³/s at cell (2, 1) at the north end; the south edge is a free outflow (`f_bc_s = 1`). Uniform flow at the start (h = 0.3 m, V = 1.12 m/s) |
| Plucking | From bare rock (the zero soil-thickness file `sdzero.txt`). τ_c = 10 Pa, m = 1.5. k_p = 6 × 10⁻⁵ m/s (T2), 3 × 10⁻⁶ m/s (T3, T7), 6 × 10⁻⁶ m/s (T8, T11) |
| Abrasion and cover length | β = 0.005 1/m (hump of abrasion and r05a of T11; no abrasion elsewhere). H* = 0.05 m (T2, T8, T11), 0.01 m (T3, T7, hump of abrasion) |
| Gravel and transport formula | d50 = 0.05 m (T2; τ* = 0.036, immobile), 0.01 m (others; τ* ≈ 0.18). Ashida–Michiue formula, τ*c = 0.05, λ = 0.4, submerged specific gravity 1.65 |
| Landform updates | T2 uses dt_geomorph = 300 s (6 updates in 1800 s); the others update every step. morfac is 10 for T3 and the hump of abrasion, 50 for T8 and T11 |
| Time | Flow dt = 0.1 s. Flow time (landform time): T2 1800 s, T3 300 s (3000 s), hump of abrasion 600 s (6000 s), T8 1500 s (7.5 × 10⁴ s), T11 3000 s (1.5 × 10⁵ s) |
| Uplift (T8, T11) | Uniform uplift U = 1 × 10⁻⁵ m/s (uplift0 = 315576 mm/yr). Only the outlet cell neither uplifts nor erodes (`upmap.txt`, `rockmap_up.txt`) |
| Outputs used for judging | H, V, v, Z, Ri of the gridded output (bil = single precision), state.dat and geomorph_rockinc.dat of the save (double precision), the ledger on screen |

There are 34 configurations. T9 and T10 compute no landform change and look only at the hydraulics.

| Configuration | File | Content | Judged item |
|---|---|---|---|
| cover | `param_cover.txt` | Plucking only on bare rock with immobile gravel. The first update (t = 300 s) comes after the flow has become steady | T2 |
| cover_dtg, cover_mf | `param_cover_dtg.txt`, `param_cover_mf.txt` | cover with the update interval 600 s (3 updates) / with morfac = 2 (flow time 900 s) | T2/T7 |
| cover_rt1 → cover_rt2, cover_rt2_off | `param_cover_rt1.txt`, `param_cover_rt2.txt`, `param_cover_rt2_off.txt` | cover saved at t = 200 s before the first update (zero soil thickness everywhere) and continued to 1800 s. _off is the control that restores the same save without `f_rockinc` (it must stop) | T5 |
| pluck | `param_pluck.txt` | Plucking only on bare rock with mobile gravel and no supply | T3 |
| pluck_mf5, pluck_mf20 | `param_pluck_mf5.txt`, `param_pluck_mf20.txt` | pluck with morfac 5 (flow time 600 s) and 20 (150 s); the same landform time 3000 s | T7 |
| pluck_rt1 → pluck_rt2 | `param_pluck_rt1.txt`, `param_pluck_rt2.txt` | pluck saved at 150 s and continued to 300 s | T5 |
| hump_r02 … hump_r12 | `param_hump_r02.txt` … `param_hump_r12.txt` | Abrasion only. Constant supply q_in = r × 1.81 × 10⁻³ m²/s at the inflow cell at the north end (r = 0.2, 0.5, 0.8, 1.2) | Hump of abrasion |
| uplift | `param_uplift.txt` | Plucking only on bare rock under uniform uplift | T8 |
| t11_r02, t11_r05, t11_r08, t11_r05a | `param_t11_*.txt` | uplift with a constant head supply q_in = r × 1.81 × 10⁻³ m²/s (r = 0.2, 0.5, 0.8); r05a also has abrasion. Landform time 1.5 × 10⁵ s | T11 |
| box | `param_box.txt` | Closed box (note below) | T4 |
| steep_s001 … steep_s020, steep_s020_od0, steep_s001_od3 … steep_s020_od3 | `param_steep_*.txt` | Uniform flow in a channel five cells wide (note below). Unsuffixed files use `f_opening_dynamic = 2`, od0 uses 0, od3 the default 3 | T9 |
| sheet_d00, sheet_d45 and _od3 | `param_sheet_*.txt` | Sheet flow (note below). Unsuffixed files use `f_opening_dynamic = 2`, _od3 the default 3 | T10 |

The closed box (T4) has 101 × 101 cells (Δx = 1 m) with a flat floor (z = 0) and walls all round. A cosine water hump of
radius 15 m and height 1 m (`wave_hump`) at the centre of 0.5 m deep water spreads radially. n = 0.03, initial cover sd0 = 5 mm,
d50 = 1 mm, plucking (k_p = 1 × 10⁻⁵ m/s, τ_c = 2 Pa, m = 1) and abrasion (β = 0.05 1/m), H* = 0.01 m, morfac = 10, flow time
8 s (landform time 80 s). The steep channel (T9) has 7 × 60 cells; columns 2–6 are the channel and the columns on both sides are
banks 2 m high. The discharge of the 0.3 m normal depth at slopes 0.01, 0.05, 0.1 and 0.2 (n = 0.04) enters at the north end,
and the flow runs for 200 s with dt = 0.02 s. The sheet flow (T10) receives uniform rain of 100 mm/h for 1800 s on a plane of
slope 0.05: 60 × 12 cells at 0° (walls N, S and W, free outflow E) and 60 × 60 cells at 45° (walls N and W, free outflow E and S).

## Theory

**Plucking, abrasion and cover.** Plucking by the flow and abrasion by the transported gravel lower the bedrock surface
$`R = z - s_d`$, and the mobile layer $`H = s_d`$ suppresses the incision through the exposure $`e^{-H/H_*}`$.

```math
\tau_b = \frac{\rho_w g n^2 \lvert V\rvert^2}{h_e^{1/3}}\,\phi_s,\qquad
E_{p0} = f_r\,k_p \max\!\left(\frac{\tau_b}{\tau_c} - 1,\ 0\right)^{m},\qquad
E_{a0} = f_r\,\beta\,q_c\,F_s(H),\qquad
\frac{dR}{dt} = -(E_{p0} + E_{a0})\,e^{-H/H_*},\qquad \frac{dH}{dt} = E_{p0}\,e^{-H/H_*},\qquad F_s(H) = 1 - e^{-H/H_*}
```

$`\tau_b`$ uses the same cell-value Manning closure as bed load ($`h_e = \max(h, d_v)`$), and with the default
`f_gravity_correction = 2` it carries the factor of slope-parallel shear
$`\phi_s = (1 + (\hat{V}\cdot\nabla z)^2)(1 + \lvert\nabla z\rvert^2)^{1/6}`$ (this is $`(1 + S^2)^{7/6}`$ when the flow follows a
uniform slope $`S`$; derived for ENCflow; developer.md §93). The plucking term writes the excess-shear-stress form of the type
that expresses the erosion rate of bedrock channels by the bed shear stress[^howard83] in ratio form with
$`k_p = k_e \tau_c^m`$, so $`k_p`$ is the incision rate of bare rock at $`\tau_b = 2\tau_c`$. The linear form with the threshold
subtracted (the default $`m = 1`$) is the same as the bedrock channel incision of Tucker & Slingerland[^tucker97] (the source of
the form with the threshold subtracted inside the power for $`m \ne 1`$ has not been checked). Expressing the cover as an
exponential of the layer thickness is the same as in SPACE[^shobe17]. The plucked rock becomes a mobile layer of the same
thickness ($`z`$ is unchanged), and the abraded material leaves the system as fines ($`z`$ is lowered). The 1:1 conversion is a
simplification of ENCflow's own. $`q_c`$ is the bed-load capacity of the cell (solid transport rate per unit width; the
Ashida–Michiue formula[^ashida72]), and $`q_c F_s`$ is taken as the amount of gravel striking the bed.

**Thin-layer transport and quasi-steady cover.** The bed-load flux of each edge is multiplied by the availability $`F_s`$ of
the supplying cell, so in a steady state with constant capacity $`q_c`$ and transport rate $`q_s`$, $`F_s = q_s/q_c`$ and the
exposure is $`1 - q_s/q_c`$, which is the cover written in the supply ratio[^sklar04][^turowski07]. The incision rate by
abrasion is the "tools and cover" hump (largest at $`q_s/q_c = 1/2`$, zero with full cover at 1 and above).

```math
E = \beta\,q_c F_s\,(1 - F_s) = \beta\,q_s\left(1 - \frac{q_s}{q_c}\right)
```

The steady state in which the plucked rock joins the transport downstream (T3) is found by solving the following in each row
from $`q_0 = 0`$ at the north end ($`q_{c,j}`$ is the capacity of the southern edge of row $`j`$). The bed load sees the thickness
$`H_j + B_p`$ just after plucking. This recurrence, combined with the closure that uses the same $`H_*`$ for exposure and
availability, is ENCflow's own (docs/mountain_stream_plan.md §4.3).

```math
q_j = q_{j-1} + a_j\left(1 - \frac{q_j}{q_{c,j}}\right) \;\Leftrightarrow\; q_j = \frac{q_{j-1} + a_j}{1 + a_j/q_{c,j}},\qquad
a_j = (1 - \lambda)\,\Delta y\,E_{p0,j},\qquad F_s(H_j + B_p) = \frac{q_j}{q_{c,j}}
```

**Time integration and the analytical self-cover solution.** The hydraulics are frozen at the start of each update and the
exposure is integrated exactly. When only plucking acts with a constant $`E_{p0}`$ from bare rock ($`H(0) = 0`$), the cover
grows logarithmically (T2). The sum of the $`B_p`$ reproduces this solution exactly, so it does not depend on the update
interval or on `morfac`.

```math
B_p = H_*\ln\!\left(1 + \frac{E_{p0}\,\Delta t_s}{H_*}\,e^{-H^n/H_*}\right),\qquad
e^{H(t)/H_*} = 1 + \frac{E_{p0}\,t}{H_*}
```

**Steady long profile under uplift.** In the steady state where uplift $`U`$ and incision balance, the slope $`S_j`$ of each
row is fixed by the following (T8 has $`\beta = 0`$ and $`q_0 = 0`$, and since all uplifted rock is carried away,
$`q_j = (1-\lambda)\,U\,\Delta y\,j`$). The hydraulics are the uniform flow of the default 2 (Manning law with the bed-normal
depth[^chow59]), and the residual, monotonic in $`S`$, is solved by bisection from the north end. This quasi-analytical solution
is ENCflow's own (developer.md §89.6, §89.14). The view that the supply steepens the steady slope through cover and transport
follows Sklar & Dietrich[^sklar06].

```math
\bigl(E_{p0}(S_j) + \beta q_j\bigr)\left(1 - \frac{q_j}{q_c(S_j)}\right) = U,\qquad
q_j = \frac{q_{j-1} + a_j}{1 + a_j/q_c(S_j)},\qquad q_0 = q_{in},\qquad
h = \frac{1}{\cos\theta}\left(\frac{q\,n}{\sqrt{\sin\theta}}\right)^{0.6},\quad V = \frac{q}{h}
```

**Sediment budget.** Plucking does not move $`z`$; abrasion and the outflow through open boundaries take solids out of the
system. In T11 uplift and the head supply are added ($`N_{up}`$ = 179 is the number of uplifted cells and $`V_{out}`$ the ledger
of bed load through open boundaries; developer.md §89.12). In the closed box (T4) the three sums below close against the ledger's
abraded volume $`V_a`$ and plucked volume $`V_p`$.

```math
\sum (z - z_0)\,A = U\,T\,N_{up}\,A - V_a + \frac{q_{in}\,T - V_{out}}{1 - \lambda}\quad(\mathrm{T11}),\qquad
\sum (z - z_0)\,A = -V_a,\quad \sum (s_d - s_{d0})\,A = V_p,\quad \sum R_i\,A = V_p + V_a\quad(\mathrm{T4})
```

**Steep uniform flow and sheet flow.** In uniform flow on a slope with the default 2,
$`\tau_b = \rho_w g h_n \sin\theta = \rho_w g h \cos\theta\sin\theta`$ (developer.md §93). T9 looks at the ratio of the cell-value
$`\tau_b`$ to this balance. The old ratio, which compares $`\tau_b`$ without the factor with $`\rho_w g h\tan\theta`$, becomes
$`\cos^{13/3}\theta`$ in uniform flow with the default 2 (derived for ENCflow). T10 compares $`\tau_b`$ at points at flow length
$`L`$ of the sheet flow with uniform sheet flow under rain $`r`$ ($`q = rL`$) and with the local balance.

```math
\frac{\tau_b}{\rho_w g h \cos\theta\sin\theta}\quad(\mathrm{T9}),\qquad
\frac{\tau_b}{\rho_w g h_u S},\quad h_u = \left(\frac{r L n}{\sqrt{S}}\right)^{0.6},\qquad
\frac{\tau_b}{\rho_w g h S}\quad(\mathrm{T10})
```

| Symbol | Meaning |
|---|---|
| $`R`$, $`H`$, $`H_*`$, $`f_r`$ | Elevation of the bedrock surface (z − sd), thickness sd of the mobile layer (cover), cover length (`rock_hstar`), erodibility multiplier (`fn_rock`) |
| $`\tau_c`$, $`k_p`$, $`m`$, $`\beta`$ | Threshold, rate coefficient and exponent of plucking (`rock_tauc`, `rock_kp`, `rock_m`), abrasion coefficient (`rock_beta`) |
| $`q_c`$, $`q_s`$, $`F_s`$ | Bed-load capacity and transport rate (solid, per unit width), availability |
| $`E_{p0}`$, $`E_{a0}`$, $`B_p`$, $`\Delta t_s`$ | Plucking and abrasion rates of bare rock, plucked thickness of one update, landform time of one update (update interval × morfac) |
| $`\lambda`$, $`\Delta y`$, $`U`$, $`T`$ | Porosity 0.4, row length 1 m, uplift rate, landform time |
| $`\theta`$, $`S`$, $`h_n`$ | Slope angle of the ground, slope tanθ, bed-normal depth h cosθ |
| $`\rho_w`$, $`g`$, $`n`$ | Water density 1000 kg/m³, gravity 9.8 m/s², Manning roughness coefficient |

## Pass criteria

`Check_rockinc.py` judges as follows. The hydraulics (h, |V|, v) are read from the gridded output (single precision), and
H = sd, z and Ri from the save (double precision).

**T2 (self-cover).** In all 60 cells with depth above dd = 0.001 m, against $`E_{p0}`$ from h and V at the final time and the
analytical solution $`H_a = H_*\ln(1 + E_{p0}T/H_*)`$ for $`T`$ = 1800 s, $`\lvert H/H_a - 1\rvert < 10^{-5}`$. For cover_dtg and
cover_mf, $`\lvert \Delta H/H\rvert < 10^{-9}`$ against cover in the cells with positive cover (T2/T7).

**T3 (quasi-steady cover) and T7.** From the hydraulics at the final time (300 s), $`E_{p0}`$ of each row and the edge
capacity (mean hydraulics with the southern neighbour; the cell's own at the outlet) are computed and compared with $`q_j`$ of the
recurrence: $`\lvert F_s(H_j + B_p)/(q_j/q_{c,j}) - 1\rvert < 5\times10^{-3}`$ in rows 1–60 ($`\Delta t_s`$ = 1 s), and the outlet
$`q/q_c > 0.1`$. For T7, the relative difference of the cumulative incision z − z0 from pluck is below $`2\times10^{-3}`$ (mf5)
and $`4\times10^{-3}`$ (mf20) in all rows.

**Hump of abrasion.** In rows 21–50, the incision rate $`E`$ comes from the increment of Ri over the last output interval (flow
500–600 s = landform 1000 s), and the supply ratio is $`f = q_{in}/q_c`$ (edge capacity). If $`f < 1`$ in all rows,
$`\lvert E/E_{th} - 1\rvert < 5\times10^{-3}`$ ($`E_{th} = \beta q_{c,\mathrm{cell}} f(1 - f)`$) and $`\lvert F_s(H)/f - 1\rvert < 5\times10^{-3}`$.
Otherwise, as full cover, the row mean of $`E`$ is below 0.05 times the largest row mean of the four configurations.

**T8, T11 (under uplift).** In rows 15–58, the slope is the central difference $`S_j = (z_{j-1} - z_{j+1})/(2\Delta y)`$.
Steadiness is $`\max\lvert dz/dt\rvert/U < 0.02`$ from the difference of the last two outputs (output interval in landform time
1.5 × 10⁴ s for T8 and 3 × 10⁴ s for T11), and the slope satisfies $`\max\lvert S_j/S_{a,j} - 1\rvert < 0.05`$ against the
quasi-analytical $`S_a`$. T8 also checks the local balance $`\max\lvert B_p/(U\Delta t_s) - 1\rvert < 0.02`$ ($`\Delta t_s`$ = 5 s)
and the trend $`\lvert (S_{58}/S_{15})/(S_{a,58}/S_{a,15}) - 1\rvert < 0.02`$, and T11 the relative difference of the two sides of
the sediment budget $`< 10^{-8}`$ ($`T`$ = 1.5 × 10⁵ s; $`V_a`$ and $`V_{out}`$ from the ledger on screen).

**T4 (closed box).** Against the ledger,

```math
\left\lvert \frac{\sum (z - z_0)A}{V_a} + 1\right\rvert,\quad
\left\lvert \frac{\sum (s_d - s_{d0})A}{V_p} - 1\right\rvert,\quad
\left\lvert \frac{\sum R_i A}{V_p + V_a} - 1\right\rvert \;<\; 10^{-7}
```

plus activity ($`V_p`$ and $`V_a`$ above $`10^{-3}`$ m³ and the largest absolute z − z0 above $`10^{-4}`$ m), and Ri exactly 0 in
the cells with multiplier 0 with some Ri > 0 in the cells with a positive multiplier (T4-5).

**T5 (restart).** state.dat and geomorph_rockinc.dat of the continued runs of pluck and cover are byte-identical to the straight
runs (`cmp`). For the save with zero soil thickness everywhere, cover_rt2 accepts it and prints "restored soil depth is zero
everywhere", and cover_rt2_off without `f_rockinc` stops with the message "has no soil depth".

**T9 (steep uniform flow).** Averaged over rows 20–40, the four od3 configurations must satisfy
$`\lvert \tau_b/(\rho_w g h\cos\theta\sin\theta) - 1\rvert < 0.005`$ in both the middle column 4 and the column 2 at the wall.
The configurations 2 and 0 are recorded. **T10** is a record only and passes when the values are finite.

## Results

![Results: quasi-steady cover, hump of abrasion, steady slopes under uplift and their relative difference, cumulative incision in the closed box, judged values and tolerances](figs/result.webp)

**Figure 2** Results. (a) Cover fraction of T3. The line is q_j/q_c of the recurrence and the dots are F_s(H + B_p) of the run.
(b) Hump of abrasion. The horizontal axis is the supply ratio averaged over rows 21–50, the vertical axis the incision rate
divided by β q_c, and the line the theory f(1 − f). (c) Steady slopes in rows 15–58 of T8 and T11 (solid) and the
quasi-analytical solutions (dashed). (d) Their relative difference (grey: tolerance ±5 %). (e) Cumulative incision in the closed
box of T4 after 8 s (north at the top). The dashed lines are the borders of the erodibility multiplier. (f) Ratio of the judged
value to the tolerance (logarithmic; above 1 fails). T11 shows the largest of the four configurations.

![Results: ratio of the bed shear stress of steep uniform flow, and ratios of the bed shear stress and the unit discharge of sheet flow](figs/result_steep.webp)

**Figure 3** Steep uniform flow and sheet flow. (a) Ratio of τ_b to the uniform-flow balance in T9 (grey: tolerance 1 ± 0.005
for od3). (b) Ratio of τ_b to the local balance ρ g h S in T10. (c) Ratio of the unit discharge hV from depth and velocity to
r L from the rain in T10 (a derived quantity not printed by the check).

| Criterion | Value | Tolerance |
|---|---|---|
| T2 analytical solution | 4.13e-8 (60 cells, H = 0.0961 m) | 1e-5 |
| T2/T7 update interval 600 s, morfac = 2 | 1.59e-10, 1.59e-10 | 1e-9 |
| T3 quasi-steady cover | 3.97e-4 (cover fraction at the outlet 0.1474) | 5e-3 (outlet cover fraction above 0.1) |
| T7 pluck_mf5, pluck_mf20 | 5.60e-4, 1.11e-3 | 2e-3, 4e-3 |
| Hump of abrasion r = 0.2, 0.5, 0.8 | incision rate 4.37e-6, 5.50e-7, 1.28e-4; cover fraction 5.69e-6, 2.36e-5, 4.54e-5 | 5e-3 |
| Hump of abrasion r = 1.2 (full cover) | incision rate 0.013 times the top of the hump | below 0.05 times |
| T8 steadiness, local balance, trend | 4.35e-3, 2.54e-3, 1.62e-3 | 0.02 |
| T8 slope | 2.17e-2 (S = 0.00768–0.00861, quasi-analytical 0.00785–0.00879) | 0.05 |
| T11 steadiness (r02, r05, r08, r05a) | 3.18e-6, 2.23e-5, 3.18e-5, 3.18e-6 | 0.02 |
| T11 slope | 1.45e-2, 8.15e-3, 5.27e-3, 7.69e-3 | 0.05 |
| T11 sediment budget | 1.1e-10, 2.4e-10, 3.2e-10, 4.7e-10 | 1e-8 |
| T4-1 all solids | Σ(z − z0)A = −0.2358348112 m³, ledger abraded volume 0.2358348110 m³ (relative 7.0e-10) | 1e-7 |
| T4-2, T4-3 mobile layer, cumulative incision | Σ(sd − sd0)A = 0.6926243416 m³ vs plucked 0.6926243420 m³ (6.1e-10); ΣRi A = 0.9284591527 m³ vs plucked + abraded 0.9284591530 m³ (2.7e-10) | 1e-7 |
| T4-4 activity | plucked 0.693 m³, abraded 0.236 m³, largest absolute z − z0 5.21 mm | above 1e-3 m³ and 0.1 mm |
| T4-5 rows with multiplier 0 | Ri = 0 (including the band interface j = 51; the largest Ri is 1.78 mm with multiplier 1 and 0.90 mm with 0.5) | 0 |
| T5 restart, zero-soil save | byte-identical for pluck and cover; cover_rt2 accepts, cover_rt2_off prints the stop message | byte identity, messages |
| T9 od3 | middle 1.0000–1.0001, column at the wall 0.9999 | 1 ± 0.005 |

- **Self-cover (T2).** The uniform-flow τ_b is 29.40 Pa and the plucking rate of bare rock $`E_{p0}`$ is 1.621 × 10⁻⁴ m/s, and
  the cover after 1800 s is 0.0961 m (1.92 H*) in all 60 cells (derived quantities). The increment of one update is large, 0.68
  H* at the first update of cover and 1.08 H* in cover_dtg and cover_mf (max increment per update / H* on screen), yet the cover
  differs by only 1.6e-10. The difference is largest in the outlet row 60, decreases upstream and is at most 7.7e-12 in rows
  1–30 (derived). The 4.1e-8 from the analytical solution is the level of rounding in computing $`E_{p0}`$ from the single-precision hydraulic output.
- **Quasi-steady cover (T3, T7).** The plucking rate is 8.0 × 10⁻⁶ m/s in all rows, and the cumulative incision over 3000 s is
  24.0 mm in row 1 and 19.1 mm in row 60. The plucked rock is carried downstream and the cover grows, to 1.59 mm (0.16 H*) at
  the outlet (all derived). The differences in cumulative incision with morfac are 5.6e-4 (mf5) and 1.11e-3 (mf20), roughly
  proportional to the landform time of one update (first order). In pluck_mf20 the thin-layer drainage rate × dts is 0.61, above
  the guideline 0.5 of the user's guide (on screen), but the difference is 28 % of the tolerance.
- **Hump of abrasion.** At supply ratios f = 0.198, 0.496 and 0.792, the incision rate / β q_c is 0.159, 0.250 and 0.165 (in
  agreement with the theory f(1 − f)). r = 1.2 gives f = 1.04 and full cover, with an incision rate of 2.97 × 10⁻⁸ m/s. The
  cover is thinner only in the inflow cell: for r = 0.8 it is 14.1 mm in the inflow cell and uniform at 15.7 mm from row 2
  (derived). The cover of r = 1.2 does not become steady and keeps thickening from the inflow side: 94.7 mm in the inflow cell,
  51.5–74.8 mm in the judged rows and 44.7 mm at the outlet (derived).
- **Under uplift (T8, T11).** The steady slopes (rows 15–58) are 0.00902–0.00990, 0.01088–0.01169 and 0.01261–0.01338 for
  r = 0.2, 0.5 and 0.8, and 0.00998–0.01055 for r = 0.5 with abrasion. They are gentler everywhere, T8 included, than the
  quasi-analytical solutions (0.00915–0.01003, 0.01097–0.01179, 0.01267–0.01345, 0.01005–0.01063 in the same order), with the
  largest differences 2.2 %, 1.5 %, 0.82 %, 0.53 % and 0.77 % in order from T8. A larger supply steepens the slope through cover,
  and adding abrasion makes it gentler for the same supply. The profile is smooth right from below the inflow cell, with second
  differences of at most 0.23 mm in rows 2–58 (derived). In t11_r08 the thin-layer drainage rate × dts is 0.51, slightly above the guideline 0.5 (on screen; it passes).
- **Steep uniform flow (T9).** With the default 3 the middle V / V_eq is also 1.0000 at slopes 0.01–0.2. With 2 the ratios grow
  with the slope: 1.0136, 1.0697, 1.1406 and 1.2832 in the middle and 1.0056, 1.0293, 1.0594 and 1.1202 in the column at the wall.
  Without the dynamic reassignment, od0 (slope 0.2) gives 1.0293 in the middle, but the column at the wall drops to 0.6610 (loss
  of conveyance). The last printed column (old ratio; record) is 0.9998, 0.9947, 0.9787 and 0.9186 for od3, matching
  $`\cos^{13/3}\theta`$ = 0.9998, 0.9946, 0.9787 and 0.9185 (derived).
- **Sheet flow (T10; record).** τ_b / uniform-flow τ and τ_b / ρ g h S at L = 10–50 m are, at 0°, 1.247–1.265 and 1.337–1.379
  with 2 and 0.987–0.996 and 0.957–0.987 with 3, and at 45°, 1.128–1.176 and 1.289–1.335 with 2 and 0.911–0.951 and 0.952–0.986
  with 3. With 3 they are close to the local balance in both orientations, and τ_b / uniform-flow τ at 45° is below 1 because the unit discharge hV is 0.906–0.933 of r L (1.006–1.028 at 0°; derived).
- **Computations outside Run.sh (records in developer.md §89.4, §89.6, §89.10).** Computing T8 with half the landform time step
  (morfac 50 → 25) changes the slope by only 1e-4, and with Δx = 0.5 m the difference from the quasi-analytical solution stays at
  2.14 %. With a T3 channel five cells wide, bed differences grow across the channel and the velocity keeps rising from 1.19 to
  1.26 m/s without reaching a quasi-steady state. With `fluv_route = 0`, which distributes the bedload on the geometric
  passage widths, `fluv_diagratio = 0` in the one-cell pluck makes the axial capacity 2.41 times larger, and a recurrence with 2.414
  times the capacity agrees to 8.6e-4 (59 % off without the factor). With the default (`fluv_route = 1`), which follows the water
  discharge, `fluv_diagratio = 0` does not change the results (developer.md §152.10).

## Limitations

- The quasi-analytical solution applies uniform-flow hydraulics to each row. In the gradually varied flow whose slope grows
  downstream the depth is shallower and the velocity faster than in uniform flow, so the steady slope is up to 2.2 % gentler than the quasi-analytical one, and the difference does not shrink with the time step or the grid spacing (developer.md §89.6, §89.10). The 5 % tolerance includes this difference.
- The quasi-steady cover and the long profiles are checked only in the one-dimensional chain of a channel one cell wide. Bed
  differences growing across wider channels are not tested. The combination with `fluv_diagratio` different from the water's `p_diagratio` (capacity 2.41 times larger with `fluv_route = 0`) is not judged either.
- τ_b is the Manning closure with the cell velocity. With `f_opening_dynamic = 2` set explicitly it comes out large on steep
  slopes (28 % at slope 0.2), and in sheet flow it also depends on the grid orientation (why the unit discharge at 45° is 7–9 %
  below r L is not known). Calibrate k_p and τ_c on the target grid and orientation.
- The cover in the inflow cell is thinner than downstream, and only rows away from the influence of the inflow and the outlet
  are judged. The full cover of r = 1.2 does not become steady; only the small incision rate is checked.
- Thin-layer drainage is explicit. pluck_mf20 and t11_r08 pass with drainage rate × dts above the guideline 0.5, but the
  dependence on the update interval beyond the guideline is checked only within the differences of these two configurations.
- k_p, β and U are test values (U = 1 × 10⁻⁵ m/s is 315576 mm/yr); real terrain needs calibration. MPI results are not shown here.

## How to run

```bash
make                                  # create the links to the executables
python3 make_init.py z > zinit.txt    # example of regenerating an input (bundled; only when changed)
./Run.sh                              # serial; about 6 minutes or less with one thread
./Run_MPI.sh 2                        # MPI (after Run.sh; byte comparison with save_*_serial and result_*_serial)
python3 Fig.py                        # draw the figures into figs/ (python3 Fig.py en draws the English ones into en/figs/)
```

| File | Content |
|---|---|
| `param_*.txt` | Settings of the 34 configurations |
| `make_init.py` | Generates the terrain, initial depth, bare-rock file, steep channels, sheet-flow planes, erodibility and uplift multipliers (constants maintained together with `param*.txt` and `Check_rockinc.py`) |
| `zinit.txt`, `hinit.txt`, `sdzero.txt`, `upmap.txt`, `rockmap_up.txt`, `rockmap_box.txt`, `zsteep_s*.txt`, `hsteep.txt`, `z_sheet_d*.txt` | Inputs (output of `make_init.py`; bundled) |
| `Check_rockinc.py` | Judging (`cover`, `pluck`, `hump`, `uplift`, `t11`, `box LOG`, `steep`, `sheet`) |
| `Run.sh`, `Run_MPI.sh` | Run and judge all configurations. Run_MPI.sh compares byte by byte with the serial saves and the outputs of two od3 configurations |
| `Fig.py` | Figures 1–3 (`figs/setup.webp`, `figs/result.webp`, `figs/result_steep.webp`) |

## Related documents

- [Sediment and landform change: bedrock incision by flowing water](../../../docs/en/users_guide/geomorph.md#bedrock-incision-by-flowing-water-f_rockinc)
- [Sediment transport, hillslope and long-term processes: bedrock incision by flowing water](../../../docs/en/users_guide/sediment.md#bedrock-incision-by-flowing-water-f_rockinc)
- [Passage-width adjustment](../../../docs/en/users_guide/passage_width.md) (§5.3 compares 2 and 3 in T9 and T10)
- [Steep-slope gravity correction](../../../docs/en/users_guide/steep_slope.md) (slope-parallel shear and uniform flow)
- developer.md §89.2, §89.4, §89.5, §89.6, §89.7, §89.10, §89.12, §89.14, §89.25 (implementation and checks of bedrock
  incision), §68.41 (`f_opening_dynamic = 3`), §93 (`f_gravity_correction = 2`) (in Japanese)
- [test/dbrock](../../dbrock/en/README.md) (rock erosion by debris flows), examples [examples/bedrock_cover](../../../examples/bedrock_cover/en/README.md),
  [examples/mountain_valley](../../../examples/mountain_valley/en/README.md)

## References

[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
[^howard83]: Howard, A. D. and Kerby, G. (1983): Channel changes in badlands. *Geol. Soc. Am. Bull.*, 94, 739–752. (Erosion rate of bedrock channels expressed by the bed shear stress during floods; checked against the abstract)
[^tucker97]: Tucker, G. E. and Slingerland, R. (1997): Drainage basin responses to climate change. *Water Resour. Res.*, 33(8), 2031–2047. doi:10.1029/97WR00409 (bedrock channel incision $`\partial h_b/\partial t = -k_t(\tau - \tau_c)`$ = equation (15), page 2035. The paper credits the idea that incision is proportional to the bed shear stress (or some power thereof) to Howard & Kerby (1983) and Howard (1994), and takes the linear dependence from Howard & Kerby (1983); checked in the text of the published version)
[^shobe17]: Shobe, C. M., Tucker, G. E. and Barnhart, K. R. (2017): The SPACE 1.0 model. *Geosci. Model Dev.*, 10, 4577–4604. doi:10.5194/gmd-10-4577-2017 (the exponential cover form checked in the Landlab source)
[^sklar04]: Sklar, L. S. and Dietrich, W. E. (2004): A mechanistic model for river incision into bedrock by saltating bed load. *Water Resour. Res.*, 40, W06301. doi:10.1029/2003WR002496 (saltation–abrasion model eqs. (1) and (24a), linear cover assumption eq. (7), rock strength coefficient k_v Table 4, reference site values Table 3)
[^sklar06]: Sklar, L. S. and Dietrich, W. E. (2006): The role of sediment in controlling steady-state bedrock channel slope: Implications of the saltation–abrasion incision model. *Geomorphology*, 82, 58–83. doi:10.1016/j.geomorph.2005.08.019 (saltation–abrasion model eq. (1), model classification eq. (20) and Table 2, components of steady-state slope eqs. (32)–(34), intermittency eqs. (13)–(19))
[^turowski07]: Turowski, J. M., Lague, D. and Hovius, N. (2007): Cover effect in bedrock abrasion. *J. Geophys. Res.*, 112, F04006. doi:10.1029/2006JF000697
[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (uniform flow in steep channels: Manning law with the bed-normal depth and the sine of the slope; p. 33 as cited by Maranzoni & Tomirotti)
