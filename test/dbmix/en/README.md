# test/dbmix — debris flow with mixed grain sizes (f_debris + f_bedmix): limits, compositions and balances

> English mirror of test/dbmix/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks the computation that carries the sediment of a debris flow as one column per size class and follows the
composition of what the flow exchanges with the bed (one exchange layer and one substrate)
([the debris-flow supplement, "Coupling with mixed grain sizes"](../../../docs/en/users_guide/massflow.md#coupling-with-mixed-grain-sizes-f_bedmix)).
It compares the limit with all classes at one grain size against single-size runs; compares with formulas the compositions of
fluidisation and boundary inflow, and the surface fraction and one-step erosion of `f_dbsel`, which limits erosion to the
classes the flow can move; and checks that the balance of each class closes. It runs 35 configurations (4 of them stop at
initialisation) on a 20 × 60-cell slope with a break in gradient.

An equal-size mixture with uniform composition agrees with the single-size run to 1.8e-15 m (bed change 2.86e-3 m), and with
different classes in the exchange layer and the substrate it still agrees to 1.8e-15 m under first-order upwind (under MUSCL the
difference is 0.29 % of the bed change). The equal-size run also agrees with the single-size run to 1.8e-15 m while a released
soil mass is still flowing down (2.5 s). At 20 s, when the flow has stopped, the two differ by 1.3e-14 m, but the difference
grows to as much as 6.5e-6 m with other builds and settings, so it is not judged. The compositions of fluidisation and boundary
inflow agree with the formula and the input within 5.1e-15, the surface fraction of `f_dbsel` agrees with the formula to
1.1e-13, and the one-step erosion agrees with $`K_3^2`$ and $`K_3`$ times the size-blind erosion to 4.1e-17 m. The residuals of the class ledgers are
1.3e-12 m³ or less.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The north edge (y = 0) is the upstream end; the flow runs in the j direction (southward) and
crosses the interfaces of the MPI bands. The hatched area is the release area of template r (12 × 12 cells). Only template b
has inflow, through 6 cells on the north edge, with free outflow through the south edge; the others are closed. (b) Profile.
(c) Soil depth of each template (column through the release area; cells without soil are bedrock). (d) Schematic of how one
cell holds sediment and exchanges it (colours are size classes; compositions are those of the "graded" bed).

| Item | Value |
|---|---|
| Domain, grid | 20 m × 60 m, 20 × 60 cells (Δx = 1 m), Manning's n = 0.03 |
| Topography | gradient 0.4 for y < 40 m, flat downstream (z_slope.txt). Template b has gradient 0.1 downstream (z_out.txt) |
| Debris flow | f_debris = 1, internal friction angle 35° (template r: 30°), erosion and deposition coefficients δe = 0.0007 and δd = 0.05, Coulomb + Manning resistance (f_dbres = 1), low-speed stopping (f_dbstop = 1, 0.05 m/s), gravity correction for steep slopes (f_gravity_correction = 2) |
| Takahashi–Nakagawa laws (TK below) | f_dbed = 3, f_dbres = 3, db_d50 = 1 cm, δe = 0.005, δd = 0.5 |
| Bed load | Ashida–Michiue formula (f_qbform = 1), porosity λ = 0.4, grain size of the single-size configurations 2 mm |
| Time | Δt = 0.02 s (template s: 0.05 s). Bed update every step (template s: every 1 s). End times in the table below |

| Template | How the debris flow starts | Soil | Boundary, time |
|---|---|---|---|
| e (param_e.txt) | sheet flow from 200 mm/h of rain erodes the soil of the slope | uniform 0.3 m | closed, 30 s |
| r (param_r.txt) | the soil of the release area is fluidised at the start of the run (fn_dbinit; the released mass is saturated) | 1 m in the release area only, bedrock elsewhere | closed, no rain, 20 s |
| s (param_s.txt) | infiltration of 500 mm/h of rain (Green–Ampt) saturates the soil, and the slope-stability test (f_slide; c = 0, φ = 25°) fluidises it down to 0.2 m below the surface | uniform 0.5 m | closed, 400 s |
| b (param_b.txt) | sediment-laden flow (3 m³/s, volume concentration 0.3) enters through 6 cells on the north edge | none (only deposited sediment becomes soil) | free outflow through the south edge, 30 s |

param_e.txt and param_r.txt are the single-size configurations e1 and r1 as they stand; make_init.py writes every other
configuration to p_<config>.txt by replacing lines of a template (replaced and added lines carry a comment). The mixed-size bed
has 3 size classes: "equal size" is 2, 2 and 2 mm (the grain size of the single-size configurations); "graded" is 0.5, 2 and
8 mm with exchange-layer composition 0.2, 0.5, 0.3, substrate 0.5, 0.3, 0.2 and exchange-layer thickness $`L_a`$ = 4 mm. The
`f_dbsel` configurations keep the compositions and $`L_a`$ of the graded bed and use the grain sizes "boulder" 0.5 mm, 2 mm and
1 m, or "sand" 0.2, 0.5 and 1 mm. In the table below, commas join configurations run side by side (the single-size or size-blind
one first) and "→" marks a continuation from a save.

| Configurations | Template | Bed (grain sizes, exchange-layer and substrate compositions, $`L_a`$) | Key settings | Check |
|---|---|---|---|---|
| e1, e3 | e | single 2 mm, and equal size (0.3, 0.4, 0.3; substrate the same; default 4 mm) | — | 1 |
| u1, u3 | e | single, and equal size (exchange layer 1, 0, 0; substrate 0, 1, 0; 2 mm) | first-order upwind (f_scalar_scheme = 1) | 2 |
| e1, m3 | e | single, and the bed of u3 | MUSCL (default) | 3 |
| w3, tk3 | e | graded | tk3 uses TK | 4 |
| s3 | s | graded | — | 4 |
| tkb3 | e | graded | TK; soil on the slope only (bedrock on the flat part) | 11 |
| r1, r3 | r | single, and equal size (exchange layer A = 0.6, 0.3, 0.1; substrate B = 0.1, 0.3, 0.6; 5 cm) | fluidisation of the whole layer (1 m) | 5 |
| r1e, r3e | r | as r1, r3 | ends at 2.5 s (97 % of the released solids are still flowing) | 5 |
| rp3 | r | as r3 | release depth 0.5 m (top half), 1 step | 6 |
| film3 | r | equal size (0.4, 0.3, 0.3; substrate 0.3, 0.3, 0.4; 5 cm) | the soil of the release area is a film of 4.6e-308 m and its top half is fluidised; 1 step | 10 |
| b3 | b | equal size (0.3, 0.4, 0.3) | composition of the inflowing sediment inflow_csfrac = 0.2, 0.3, 0.5 | 7 |
| bt3 | b | graded | time series of the composition fn_inflow_csfrac (1, 0, 0 at 0 s; 0, 0, 1 from 20 s; linear in between) | 8 |
| rt1 → rt2 | e | graded | w3 saved at 24 s and restarted | restart |
| rt1 → alt2, alt3 | e | graded | the save of rt1 (sediment left in the flow) is the initial condition of configurations without debris flow, run for 1 s (f_state_restore = 2); alt3 has suspended load | 9 |
| sel3, sel3b | e | boulder | TK, f_dbsel = 1, 2; starts with 2 cm of water | 12 |
| selp0, selp1, selp2 | e | boulder | TK, 1 step from 2 cm of water, f_dbsel = 0, 1, 2 | 13 |
| sela0, sela1 | e | sand | TK, f_dbsel = 0, 1 (db_seltan = 0 = flow-depth criterion everywhere) | 14 |
| selb0, selb1 | e | graded | TK, critical Shields number 1e-30, f_dbsel = 0, 2 (db_seltan = 10 = shear criterion everywhere) | 15 |
| selc3 | e | graded | TK, critical Shields number 1e30, f_dbsel = 2, db_seltan = 10 | 16 |
| bstop1, bstop2, selstop1, selstop2 | b, b, e, e | — | inflow without a sediment composition; a composition without debris flow; f_dbsel = 1 with a non-TK erosion law; f_dbsel = 2 with a single size | stop |

## Theory

**Columns of the flow sediment per class.** The flow keeps its sediment $`h_s`$ (as an equivalent thickness of solids) as one
column $`h_{s,k}`$ per size class, and the shallow-water flow carries each column with the same transport equation as $`h_s`$.
The exchange with the bed $`E_k`$ enters at the time of the bed update, and its sum $`E`$ is the exchange of the single-size
debris-flow laws (equilibrium concentration, resistance and the erosion and deposition rates stay single size with the
representative grain size `db_d50`; ENCflow's choice).

```math
\sum_k h_{s,k} = h_s,\qquad \frac{\partial h_{s,k}}{\partial t} + \nabla\cdot(\mathbf{u}\,h_{s,k}) = E_k,\qquad \sum_k E_k = E
```

**Size-blind exchange (default).** The exchange $`\Delta h_s`$ of one update is split into classes from the top of the column
for erosion and with the composition of the flow for deposition. This follows the treatment in which the erosion of a steep
sediment bed does not select grain sizes but strips all particles down to some depth[^tnh90][^tny91].

```math
\Delta h_{s,k} = C_*\,(t_1 F_k + t_2 f_k)\quad(\Delta h_s > 0),\qquad t_1 = \min(e,\ L_e),\quad t_2 = e - t_1,\quad e = \frac{\Delta h_s}{C_*}
```

```math
\Delta h_{s,k} = \frac{h_{s,k}}{h_s}\,\Delta h_s\quad(\Delta h_s < 0),\qquad
\Delta h_{s,k} = C_*\{L_e A_k + (D - L_e) B_k\}\quad(\text{fluidisation to depth } D)
```

Erosion is not capped by the exchange-layer thickness (as for a collapse; ENCflow's choice). Deposition enters the exchange
layer and moves to the substrate by the interface rule of Hirano[^hirano71]. Because $`\sum_k \Delta h_{s,k} = \Delta h_s`$, the
single-size procedures move the ground elevation $`z`$, the soil depth $`s_d`$ and the total $`h_s`$ unchanged.

**Equal-size limit (checks 1 to 3).** With all classes at the same grain size the bed load is $`q_k = F_k q`$, and the
debris-flow laws stay single size. What remains is the transport: the one-step transport operator $`\mathcal{A}`$ (first-order
upwind or MUSCL) is homogeneous of degree 1, so with uniform composition ($`h_{s,k} = \phi_k h_s`$) the sum of the classes
equals the result of carrying one column (e3 = e1; the same holds for the full-depth release, r3e = r1e). First-order upwind
$`\mathcal{A}_{\rm up}`$ is linear, so they agree even where the composition varies in space (u3 = u1).

```math
\mathcal{A}(\phi_k h_s) = \phi_k\,\mathcal{A}(h_s),\qquad \sum_k \mathcal{A}_{\rm up}(h_{s,k}) = \mathcal{A}_{\rm up}\Bigl(\sum_k h_{s,k}\Bigr)
```

The MUSCL limiter (van Leer) is not linear, so where the composition varies in space the sum of m3 differs from e1, which
carries one column. There is no theoretical value for the size of the difference; the check bounds it by 2 % of the bed change.

**Composition of fluidisation (checks 5 and 6).** A soil with exchange-layer composition $`A_k`$ and substrate composition
$`B_k`$ fluidised down to depth $`D`$ gives a column with composition

```math
\phi_k = \frac{L_a A_k + (D - L_a) B_k}{D}
```

For r3 ($`D`$ = 1 m, $`L_a`$ = 5 cm) this is 0.125, 0.300, 0.575. The whole soil of the release area becomes flow and the rest
is bedrock, so the flow and the deposit have this composition everywhere. The columns of rp3 ($`D`$ = 0.5 m) are
$`C_* D \phi_k`$ = 0.045, 0.09, 0.165 m, and the exchange layer of the remaining soil also becomes $`B`$.

**Sediment entering through a boundary (checks 7 and 8).** The inflowing solids are split into classes with the fractions
$`p_k`$ at the time at the end of each step.

```math
V_{\rm in} = Q\,c_s\,T,\qquad V_{{\rm in},k} = Q\,c_s\sum_{n=1}^{T/\Delta t} p_k(t_n)\,\Delta t,\qquad t_n = n\,\Delta t
```

For b3, $`V_{\rm in}`$ = 3 × 0.3 × 30 = 27 m³. For bt3, $`p_1 = 1 - \min(t/T_1, 1)`$ and $`p_3 = \min(t/T_1, 1)`$
($`T_1`$ = 20 s), so $`V_{{\rm in},1}`$ = 8.991 m³ and $`V_{{\rm in},3}`$ = 18.009 m³.

**Alternating runs (check 9).** When the save of a debris-flow run is restored into a configuration without debris flow
([Suspend and Restart](../../../docs/en/users_guide/restart.md)), the flow columns enter the bed with their composition (alt2;
initial bed inventory = bed of rt1 + flow). In alt3, with suspended load, class 1 stays in the flow as suspended load. The total
of each class stays at its initial value.

**Limiting erosion to the movable classes (checks 12 to 16).** The TK erosion is limited to the set $`\mathcal{M}`$ of classes the
flow can move[^tinis00][^tnsk01]. In cells where the slope of the flow surface exceeds `db_seltan` (default 0.03) these are the
classes with $`d_k \le h + h_s`$; in the other cells, the classes with $`\tau_{*k} > \tau_{*c}\,\xi_k`$ (using the same criterion
as the bed load is ENCflow's adaptation).

```math
K_3 = \sum_{k\in\mathcal{M}} F_k,\qquad
\Delta h_{s,k} = K_3 F_k\,\Delta h_s\ \ (f_{\rm dbsel} = 1),\qquad \Delta h_{s,k} = F_k\,\Delta h_s\ \ (f_{\rm dbsel} = 2)
```

Immobile classes get 0, and the bulk erosion is $`K_3^2\,\Delta h_s`$ and $`K_3\,\Delta h_s`$. Option 1 follows the equations as
printed in the sources; option 2 matches the bulk erosion rate in their text (the recommended form). On the boulder bed class 3
(1 m) cannot move and $`K_3 = F_1 + F_2`$ = 0.7, so one step erodes 0.49 and 0.7 times the size-blind amount. After one step
the exchange layer has lost the movable classes in proportion to their fractions and taken in substrate over the drop $`e`$:
$`F_3' = (L_a F_3 + e f_3)/L_a`$ and $`F_1' = (L_a F_1 - e F_1/K_3 + e f_1)/L_a`$. The immobile class does not leave, and each
drop of the exchange layer adds it from the substrate with fraction $`f_3`$, so in cells that only erode

```math
L_a\frac{dF_3}{d\Delta} = f_3\ \Rightarrow\ F_3 = F_3(0) + \frac{f_3\,\Delta}{L_a},\qquad
\Delta \le \Delta_{\max} = \frac{(1 - F_3(0))\,L_a}{f_3} = \frac{0.7 \times 0.004}{0.2} = 0.014\ {\rm m}
```

With the bulk erosion rate $`i K_3^{\,m}`$ ($`m`$ = 2 for $`f_{\rm dbsel}`$ = 1, $`m`$ = 1 for 2), $`\Delta_{\max}`$ is approached
as $`dK_3/dt = -(f_3 i/L_a) K_3^{\,m}`$: $`K_3`$ decays exponentially for 2 and algebraically for 1 ($`K_3 \propto 1/t`$ for
constant $`i`$) (ENCflow's own analysis for the test). The two limits of the criteria are sela1, whose classes are all sand at or
below the threshold depth of 1 mm (the smallest depth at which water moves) with `db_seltan = 0` ($`K_3 = 1`$, the same as the
size-blind computation), and selb1 and selc3, with the bed-load regime everywhere and critical Shields numbers of 1e-30 and 1e30
(all classes movable, nothing movable).

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$, $`h_s`$, $`h_{s,k}`$ | depth, flow sediment (equivalent thickness of solids), its column for class $`k`$ | m |
| $`\mathbf{u}`$, $`\mathcal{A}`$ | velocity, one-step transport operator | m/s, — |
| $`E_k`$, $`\Delta h_{s,k}`$ | rate of exchange with the bed, exchange of one update (positive into the flow) | m/s, m |
| $`F_k`$, $`f_k`$ | fraction of class $`k`$ in the exchange layer and the substrate | — |
| $`L_a`$, $`L_e`$ | exchange-layer thickness (given), actual thickness $`\min(L_a, s_d)`$ | m |
| $`C_*`$ | solid concentration of the bed $`1 - \lambda`$ (0.6) | — |
| $`e`$, $`t_1`$, $`t_2`$ | eroded thickness, the parts taken from the exchange layer and the substrate | m |
| $`D`$, $`A_k`$, $`B_k`$, $`\phi_k`$ | fluidisation depth, exchange-layer and substrate compositions, composition of the fluidised column | m, — |
| $`Q`$, $`c_s`$, $`T`$, $`p_k`$ | inflow discharge, volume concentration of sediment, inflow duration, class fraction of the inflowing sediment | m³/s, —, s, — |
| $`\mathcal{M}`$, $`K_3`$ | set of movable classes, sum of their exchange-layer fractions | — |
| $`d_k`$, $`\tau_{*k}`$, $`\tau_{*c}`$, $`\xi_k`$ | grain size, Shields number, its critical value, hiding function | m, — |
| $`\Delta`$, $`\Delta_{\max}`$ | erosion depth, its bound | m |
| $`i`$, $`m`$ | bulk erosion rate of the size-blind law, power of $`K_3`$ | m/s, — |

## Pass criteria

The checks of Check_dbmix.py (numbered as Check prints them). $`\delta`$ is the largest difference between the values of two
configurations (over all cells), $`R`$ the largest residual of the class ledgers (bed and flow), $`G`$ the largest difference
between the total of each class counted from the saves (solids in the bed + flow columns) and the initial total, and
$`\epsilon_F`$ the largest deviation of a composition from its target (exchange layer: cells with soil; substrate: cells with
soil thicker than the exchange layer; flow: cells with $`h_s > 10^{-9}`$ m).

| No. | Configurations | Condition to pass |
|---|---|---|
| 1 | e3, e1 | $`\delta`$ ($`h`$, $`z`$, $`s_d`$, $`h_s`$) < 1e-12 m, $`\epsilon_F`$ from the composition 0.3, 0.4, 0.3 < 1e-11, largest $`h_s`$ of e1 > 1e-4 m |
| 2 | u3, u1 | $`\delta`$ < 1e-12 m, largest share of the smaller of the two labels in the flow > 0.05 (cells with $`h_s > 10^{-6}`$ m), final inventory of class 3 (bed + flow) < 1e-12 m³ |
| 3 | m3, e1 | $`\delta z < 0.02\,\max\lvert z_{\rm e1} - z_0\rvert`$, $`R`$ of m3 < 1e-9 m³ |
| 4 | w3, tk3, s3 | $`R`$ < 1e-9 m³, difference between the exchange counted on the bed side and on the flow side < 1e-9 m³, $`G`$ < 1e-9 m³, $`\lvert\sum_k h_{s,k} - h_s\rvert < 10^{-12}`$ m, $`\lvert\sum_k F_k - 1\rvert < 10^{-11}`$ and $`F_k \ge 0`$, sum of the absolute exchange of the classes > 1e-2 m³. For s3 also largest rise of the ground > 1e-3 m and fluidised cells > 0 |
| 5 | r3, r3e, r1e | r3: $`\epsilon_F`$ from $`\phi`$ < 1e-11, totals minus $`C_* D \phi_k`$ × 144 cells < 1e-9 m³. r3e and r1e (2.5 s): $`\delta`$ ($`h`$, $`z`$, $`s_d`$, $`h_s`$) < 1e-10 m, and at that time more than 90 % of the solids are in the flow and the largest change of the ground outside the release area > 1e-2 m |
| 6 | rp3 | in the release area $`\lvert h_{s,k} - C_*\{L_a A_k + (D - L_a)B_k\}\rvert < 10^{-12}`$ m, exchange-layer and substrate compositions minus $`B`$ < 1e-11, $`s_d`$ and $`z`$ drop by the release depth (difference < 1e-12 m), columns outside the release area 0 |
| 7 | b3 | $`\lvert V_{\rm in} - Q c_s T\rvert < 10^{-9}`$ m³ ($`V_{\rm in}`$ = initial inventory of the flow + inflow; the inflow of the one step before the first update is in the initial inventory), class shares minus $`p_k`$ < 1e-11, outflow > 1e-3 m³ with $`\lvert V_{{\rm out},k} - p_k V_{\rm out}\rvert < 10^{-9}`$ m³, $`\epsilon_F`$ of the deposit and the flow < 1e-11 (cells with deposit > 0), $`R`$ < 1e-9 m³ |
| 8 | bt3 | for each class $`\lvert V_{{\rm in},k} - Q c_s \sum p_k(t_n)\Delta t\rvert < 10^{-6}`$ m³, $`R`$ < 1e-9 m³ |
| 9 | rt1, alt2, alt3 | sediment in the flow of the rt1 save > 1e-2 m³. For alt2, initial bed inventory minus (bed + flow of rt1) < 1e-6 m³ (10-digit screen output), the message that the columns entered the bed with their composition, and $`h_s`$ = 0. For alt3, the same difference for classes 2 and 3 in the bed and class 1 in the suspended load < 1e-6 m³. Neither save has columns, and $`G`$ < 1e-9 m³ (alt3 counts the suspended load as class 1) |
| 10 | film3 | $`0 < s_d \le 4.6 \times 10^{-308}`$ m in the 144 cells of the release area, $`\lvert\sum_k F_k - 1\rvert`$ and $`\lvert\sum_k f_k - 1\rvert < 10^{-11}`$ in all cells, minimum $`\ge 0`$ |
| 11 | tkb3 | $`R`$ < 1e-9 m³, $`G`$ (initially the 800 cells of the slope) < 1e-9 m³, cells with deposit on the bedrock of the flat part > 0, and the run ends normally |
| 12 | sel3, sel3b | the conditions of 4 and deposit > 1e-3 m. Exchange of class 3 to the flow, its flow inventory and its columns 0; exchange of classes 1 and 2 > 1e-2 m³; change of the bulk thickness of class 3 < 1e-12 m (all cells). More than 400 cells that only erode (change of the substrate composition < 1e-15), with $`\lvert F_3 - F_3(0) - f_3\Delta/L_a\rvert < 10^{-11}`$. Largest erosion depth $`\le \Delta_{\max}(1 + 10^{-9})`$, and more than 400 cells with $`F_3`$ > 0.9 (sel3) or 0.99 (sel3b). The thickest deposit exceeds $`10 L_a`$ and its surface has $`F_3 < 10^{-3}`$. Erosion reduced at least once |
| 13 | selp0, selp1, selp2 | selp0: erosion > 1e-5 m in rows 2 to 38 of the slope, class 3 columns > 1e-6 m, erosion on the flat part > 0. selp1, selp2: on the slope (rows 1 to 40) $`\lvert e - K_3^{\,m} e_0\rvert < 10^{-12}`$ m, columns of classes 1 and 2 minus $`K_3`$ and 1 times those of selp0 < 1e-12 m, class 3 columns 0, $`F_3'`$ and $`F_1'`$ minus the formulas < 1e-11, no erosion on the flat part |
| 14 | sela1, sela0 | the saves (flow, bed, compositions, columns) are all equal, erosion reduced 0 times, erosion > 1e-2 m³ |
| 15 | selb1, selb0 | $`\delta`$ (columns included) < 1e-12 m, compositions differ by < 1e-11, erosion reduced fewer times than 1 % of selc3, erosion > 1e-2 m³ |
| 16 | selc3 | exchange to the flow, $`h_s`$ and change of soil depth all 0, change of composition < 1e-11, erosion reduced at least once |

Run.sh also checks that the 4 stop configurations stop at initialisation with fixed messages (for example, that the composition
of the inflowing sediment is an input and has no default), and with cmp that the final saves of the restarted rt2 (state.dat,
geomorph_bedmix.dat, swflow_enc.dat) are bit-identical to w3. There is no reference.

## Results

![Comparison of f_dbsel with the formulas](figs/result_select.webp)

**Figure 2** Comparison of `f_dbsel` with the formulas. (a) Erosion depth and class-3 fraction of the exchange layer in the cells
of sel3 and sel3b that only erode, at 30 s. Solid line: formula; dashed line: the bound $`\Delta_{\max}`$; the upper left enlarges
12.9 to 14.1 mm. (b) One-step erosion depth of selp1 and selp2 against the size-blind selp0 in the 800 cells of the slope. In
both panels many cells fall on the same values.

![Maps](figs/result_maps.webp)

**Figure 3** Bed change and the difference from the single-size runs. (a) Bed change of e1 at 30 s. (b) m3 − e1 (the circle
marks the cell with the largest absolute difference). (c) Bed change of r1 at 20 s (the square is the release area). (d) r3 − r1
at 20 s (a difference that is not judged). The dashed lines mark the break in gradient.

![Values of the checks](figs/result_checks.webp)

**Figure 4** Values of the checks (only the pairs Check judges). (a) Largest difference between two configurations; (12) is the
change of the amount of the immobile class and (13) the difference between the bulk erosion and the formula. Differences of 0
and values below 1e-22 are drawn at the bottom with their values written. The short black lines are the tolerances; that of (3)
is 2 % of the bed change. (b) Largest deviation from the target composition or difference from the formula. (c) Residuals of
the class ledgers (the larger of bed and flow) and differences of the totals counted from the saves.

| Check | Value | Tolerance |
|---|---|---|
| 1 | 1.8e-15 m (bed change 2.86e-3 m), compositions 4.3e-15, 3.8e-15, 4.5e-15, largest $`h_s`$ 1.63e-3 m | 1e-12 m, 1e-11 |
| 2 | 4.4e-16 m, share of the smaller label 0.48, class 3 is 0 | 1e-12 m |
| 3 | 8.37e-6 m (0.29 % of the bed change), residual 8.2e-14 m³ | 2 %, 1e-9 m³ |
| 4 | residuals 1.1e-13, 2.4e-14, 1.8e-13 m³; difference between the two sides of the exchange 0; differences of the totals 7.2e-13, 8.4e-13, 1.4e-13 m³ (totals 216.0, 216.0, 360.0 m³); column sums 4.3e-19, 1.1e-19, 1.4e-17 m; fraction sums 2.2e-16; exchange 1.165, 0.396, 13.342 m³. s3: rise 1.0589 m, 6120 fluidised cell-updates in total | 1e-9 m³ |
| 5 | deviations from the composition 0.125, 0.300, 0.575: 4.3e-15, 4.9e-15, 5.1e-15 (844 cells with deposit), difference of the totals 4.3e-14 m³ (86.4 m³). Difference between r3e and r1e at 2.5 s 1.8e-15 m (84.0 m³ of solids in the flow, ground change outside the release area 2.1e-2 m) | 1e-11, 1e-9 m³, 1e-10 m |
| 6 | columns 0 m, compositions 1.4e-17, 1.4e-17, soil depth and elevation 1.8e-15 m, 0 outside the release area | 1e-12 m |
| 7 | inflow 27.000000 m³, shares 2.8e-17, outflow 0.0857 m³ (share difference 5.0e-12 m³), compositions 3.7e-15, 3.2e-15, 4.9e-15 (442 cells with deposit), residual 1.3e-12 m³ | 1e-9 m³, 1e-11 |
| 8 | inflow 8.9910, 0.0000, 18.0090 m³ (difference from the formula 1.0e-9 m³), residual 3.2e-13 m³ | 1e-6 m³ |
| 9 | sediment in the flow of rt1 0.8616 m³. alt2: 9.2e-9 m³, difference of the totals 9.1e-13 m³; alt3: bed 4.2e-9 and suspended 0 m³, difference of the totals 6.0e-13 m³ | 1e-6 m³, 1e-9 m³ |
| 10 | film in 144 cells, difference of the fraction sums 0, minimum 0.30 | 1e-11 |
| 11 | residual 2.0e-14 m³, difference of the totals 1.1e-13 m³ (144.0 m³), deposit on the bedrock of the flat part in 20 cells | 1e-9 m³ |
| 12 | for sel3 and sel3b: residuals 7.1e-14 and 3.2e-14 m³, differences of the totals 7.1e-13 and 6.3e-13 m³, amount of class 3 8.4e-16 and 9.2e-16 m, difference from the formula 1.1e-13 and 1.0e-13 (800 and 780 cells), largest erosion depth 13.313 and 14.000 mm (bound 14.000 mm), 720 and 760 cells with $`F_3`$ > 0.9 and 0.99, thickest deposit 0.067 and 0.081 m (surface $`F_3`$ 2.0e-8 and 5.4e-10), erosion reduced 1,603,902 and 1,613,848 times | 1e-12 m, 1e-11 |
| 13 | selp0: slope erosion 1.2e-4 m or more, class 3 columns 2.21e-5 m, flat part 8.3e-11 m. selp1, selp2: bulk 4.1e-17 and 3.3e-17 m, columns of classes 1 and 2 3.4e-21 and 6.8e-21 m (0.70 and 1.00 times), compositions 1.4e-15 and 1.1e-15, flat part 0 | 1e-12 m, 1e-11 |
| 14 | all values equal, erosion reduced 0 times, erosion 0.397 m³ | identical |
| 15 | 0 m, compositions 0, erosion reduced 0 times (0 % of selc3), erosion 0.396 m³ | 1e-12 m, 1 % |
| 16 | 0 to the flow, bed change 0, erosion reduced 549,068 times | 0 |

All checks pass, the 4 stop configurations stop, and the 3 restart files are bit-identical.

- **The bed changes of template e are small**: in 30 s e1 lowers the slope (rows 2 to 39) by 1.4 to 2.9 mm and deposits up to
  2.13e-3 m in rows 40 to 42 at the break in gradient (Figure 3a; values computed from the results). The flow sediment reaches
  1.63e-3 m. Checks 1 to 3 are made on these small changes.
- **The MUSCL difference appears near the break in gradient and at the top of the slope**: m3 − e1 is largest, 8.37e-6 m, at
  row 41, column 1 (next to the west wall), with 8.1e-6 and 4.1e-6 m in rows 40 and 3 (Figure 3b). This is about 1/7 of the
  tolerance (2 % of the bed change = 5.7e-5 m). No correction aligns the sum with one-column transport, because it would break
  the conservation of each class (developer.md §139.9).
- **Agreement with the single-size run is checked while the mass is flowing**: at 2.5 s, 84.0 m³ of the 86.4 m³ of released solids
  are still in the flow, and the ground outside the release area has changed by up to 2.1 cm. At this time r3e and r1e differ by
  1.8e-15 m. The difference stayed within 3.6e-15 m in 12 combinations of the build (default, optimised with `OPT = fast` in
  `make.inc`, and with bounds checking) and of `f_overfall` and `fluv_stepcap` set to 0 and 1 (computations not in Run.sh).
- **Run until the flow stops, the difference between r3 and r1 depends on the build and settings**: the bed differs by up to
  1.3e-14 m at 20 s (row 40, column 3; Figure 3d), and by up to 6.5e-6 m in the 12 combinations above. This is a rounding
  difference that grows in the flow computation, not an effect of the size classes: even r1 alone, which should be symmetric about
  the centre line, differs by 6.5e-6 m between its two halves at 20 s. When the bed load is distributed by the geometric pass
  widths (`fluv_route = 0`), the growth is much larger: r3 and r1 differ by 1.0 mm, and the two halves of r1 by 1.6 cm. In a dry
  cell at the front of the debris flow, the fraction that sets the width of an edge (blocking height ÷ depth) then jumps from 0
  to 1 for a ground difference of 1e-9 m. The difference is only shown, not judged (developer.md §152.10, §201.11).
- **sel3 does not cover the surface in 30 s**: in sel3, whose bulk erosion is proportional to $`K_3^2`$, the largest $`F_3`$ is
  0.966 (500 of the 800 cells at erosion depths of 13.2 to 13.35 mm), while in sel3b, proportional to $`K_3`$, 760 cells have
  $`F_3`$ > 0.99 (720 cells at erosion depths of 13.99 mm or more; values computed from the results). This is why the "covered"
  thresholds of the check differ (0.9 and 0.99).
- **Whether selb1 is bit-identical depends on the build**: in the default build the erosion is reduced 0 times and the save of
  selb1 has the same values as that of selb0. In the `-Ofast` build (`OPT = fast` in `make.inc`), in cells at the front of the
  starting flow where the speed is below 1e-15 m/s, the Shields number (proportional to the square of the speed) falls below
  1e-30 and the classes become immobile. The size-blind law still erodes a tiny amount there, so the criterion acts 1812 times
  and the ground elevation differs by 9.1e-123 m (check 15 passes as agreement within round-off; developer.md §143.8, §170.7).
- **Supply-limiter messages**: at the end of r3, s3, b3 and bt3, "class supply limiter" is reported 887,211, 61,666, 17,958 and
  17,353 times in total (cells × classes), and the mobile-layer limiter of the single-size r1 295,371 times. The checks pass,
  but the cause has not been examined. On the graded and boulder beds the exchange layer of 4 mm is thinner than the largest
  grain size (8 mm, 1 m), and a warning is printed at run time (a choice for the test).
- **The outflow of b3 is 0.3 % of the inflow**: of 27 m³, 0.0857 m³ leaves through the south edge; the rest deposits downstream
  of the break in gradient (full width of rows 40 to 60) and in 24 cells on both sides of the flow spreading from the inlet
  (1.3 mm or less; values computed from the results). The outflow shares are compared as volume differences (because of
  round-off at the front, according to a comment in Check).
- **MPI**: Run_MPI.sh with np = 1, 2 and 4 passes all 92 checks, and the 56 saved files are byte-identical to the serial run
  (computations not in Run.sh).

## Limitations

- These are tests of limits, formulas and balances: they check that the implementation follows its equations, not whether the
  debris flow or the grain sizes of the deposit match experiments or the field. For a comparison with a flume experiment see
  [examples/debris_fan_flume](../../../examples/debris_fan_flume/en/README.md) (with `f_dbsel` the erosion of the thick part of
  the fan is weaker than in the experiment); for a landslide-dam breach see
  [examples/debris_dam](../../../examples/debris_dam/en/breach.md).
- The debris-flow laws stay single size with `db_d50`. They do not represent using the mean grain size of the flow for
  resistance and exchange rates, the rise of concentration when fines become interstitial fluid, or sorting within the flow
  (boulders gathering at the front)
  ([the debris-flow supplement](../../../docs/en/users_guide/massflow.md#coupling-with-mixed-grain-sizes-f_bedmix)).
- Agreement with the single-size run until the debris flow stops is shown but not judged (how far rounding differences grow
  depends on the build and settings; see the results). The
  process up to the stop is checked only through the composition and the totals.
- There is one substrate layer, and a thick deposit mixes uniformly with the substrate apart from the exchange-layer thickness.
  No configuration checks how it mixes (the deposits of r3 and b3 have uniform composition).
- `f_dbsel` is checked with idealised grain sizes (1 m boulders, sand of 1 mm or less) and an exchange layer of 4 mm, thinner
  than the largest grain. The dependence of the results on $`L_a`$ and `db_seltan`, and whether the bed-load-regime criterion
  (ENCflow's adaptation) matches the sources, are not tested (selb1 and selc3 only test the two limits of the criterion).
- The counting of the exchange in cells with building porosity $`g_v < 1`$ (developer.md §139.9) is not in this test. The flow
  composition is kept only in the saves; there is no map output.
- MPI has been checked only with np = 1, 2 and 4.

## How to run

```
make
./Run.sh            # serial; about 2 minutes or less on 1 thread; checks + 4 stop configurations + restart cmp
./Run_MPI.sh 2      # MPI (N ranks; default 2); checks + restart cmp + byte comparison with the serial saves (when Run.sh ran first)
python3 Fig.py      # figures (English figures: python3 Fig.py en)
```

The nightly CI (rest-serial in `nightly.yml`) runs `Run.sh` (not `Run_MPI.sh`).

| File | Contents |
|---|---|
| make_init.py | writes the inputs (z_slope.txt, z_out.txt, sd_*.txt, dbinit*.txt, csfrac.txt) and the configuration files p_<config>.txt (called by Run.sh; the files it writes are not tracked) |
| param_e.txt, param_r.txt, param_s.txt, param_b.txt | the 4 templates |
| Check_dbmix.py | checks |
| Fig.py | Figures 1 to 4 (figs/setup.webp, result_select.webp, result_maps.webp, result_checks.webp) |
| result_*/, save_*/, screen_*.log | results of the runs (save_*_serial are the serial copies whose state.dat and geomorph_bedmix.dat Run_MPI.sh compares for all configurations) |

## Related documents

- [The debris-flow supplement, "Coupling with mixed grain sizes"](../../../docs/en/users_guide/massflow.md#coupling-with-mixed-grain-sizes-f_bedmix)
  (sources and limitations of `f_dbsel`), [the sediment supplement, "Mixed grain sizes"](../../../docs/en/users_guide/sediment.md#mixed-grain-sizes-f_bedmix)
  (exchange equations), [Boundary conditions](../../../docs/en/users_guide/boundary.md) (inflow_csfrac),
  [Suspend and Restart](../../../docs/en/users_guide/restart.md)
- developer.md §139 (implementation and tests of the coupling; §139.7 is the bug in which all fractions became 0 under an
  extremely thin deposit, and film3 guards against its return), §142 (the bug in which the TK deposition law overflowed at a
  subnormal concentration, and tkb3 guards against its return), §143 (`f_dbsel`)
- docs/mixed_sediment_plan.md §12 and §13 (design), docs/handoff/00ae.md (remaining work)
- [test/bedmix](../../bedmix/en/README.md) (limits, theoretical values and balances of mixed grain sizes)

## References

[^tnh90]: Takahashi, T., Nakagawa, H. and Harada, T. (1990): Prediction of debris flow generated by erosion of steep well-graded sediment mixture bed. *Annuals, Disaster Prevention Research Institute, Kyoto University*, 33 B-2, 443–456 (in Japanese). <https://repository.kulib.kyoto-u.ac.jp/dspace/handle/2433/72271> (The erosion of a steep sediment bed does not select grain sizes, §1; fine particles raise the density of the interstitial fluid and thereby the equilibrium concentration, eq. (11); the division into fine and coarse particles, eqs. (12) to (18).)
[^tny91]: Takahashi, T., Nakagawa, H. and Yamashiki, Y. (1991): Formation and erosion of debris fan that is composed of sediment mixtures. *Annuals, Disaster Prevention Research Institute, Kyoto University*, 34 B-2, 355–372 (in Japanese). <https://repository.kulib.kyoto-u.ac.jp/dspace/handle/2433/72336> (Derivation of the unsaturated-bed erosion formula, eqs. (8) to (11); equilibrium concentration of the bedload-like collective flow, eq. (12); the cap 0.9c*; δe = 0.0007; resistance of the bedload-like collective flow, eq. (31); continuity equation of the coarse particles, eq. (6); erosion and deposition velocities and resistance with the mean grain size over the whole flow depth d_L, eqs. (16) to (18) and (29); grain-size sorting with the flow depth divided into layers, eqs. (23) to (26).)
[^hirano71]: Hirano, M. (1971): River-bed degradation with armoring. *Proc. JSCE*, 195, 55–65 (in Japanese; the Japanese title begins with the word "Armoring"). doi:10.2208/jscej1969.1971.195_55 (the exchange-layer concept and the continuity equations per class; uses an exchange-layer thickness of 1 cm, about the largest grain size)
[^tinis00]: Takahashi, T., Inoue, M., Nakagawa, H. and Satofuka, Y. (2000): Prediction of sediment runoff from a mountain watershed. *Annual Journal of Hydraulic Engineering, JSCE*, 44, 717–722 (in Japanese). doi:10.2208/prohe.44.717 (Erosion rate by size class: the coarse gravel of the bed is eroded only when the water depth exceeds its grain size; the ratio of movable coarse particles K3, eq. (19); "i_sb0 K3 is the bulk erosion velocity"; the erosion rate of each class i_sbk = i_sb0 K3 f_bLk C*L, eq. (21); the change of the grain-size distribution of the bed surface, eqs. (26) and (28).)
[^tnsk01]: Takahashi, T., Nakagawa, H., Satofuka, Y. and Kawaike, K. (2001): Flood and sediment disasters triggered by 1999 rainfall in Venezuela; A river restoration plan for an alluvial fan. *Journal of Natural Disaster Science*, 23(2), 65–82. <https://jsnds.sakura.ne.jp/jnds/23_2_2.pdf> (Flow regimes by the water-surface slope, eqs. (10) to (12); critical shear stress of the modified Egiazaroff formula for the bed-load regime, eqs. (13) to (17); "in debris flow and immature debris flow types, the largest particle that can be moved has a diameter that is the same as the depth of flow" and the erosion rate of each class, eq. (26); the bulk erosion rate, eq. (31); the composition of the bed surface, eqs. (39) and (40).)
