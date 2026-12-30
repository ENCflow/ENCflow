# test/saltledger — Salt-water ledger of the fresh/salt two-layer model: closure of the balance and analytical values for each path

> English mirror of test/saltledger/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A check that the ledger of salt-water volume `salt.csv` of the [fresh/salt two-layer model](../../../docs/en/users_guide/salt.md)
closes, and that, in 13 small setups that each narrow the paths of salt water down to one or two, the ledger columns and the
salt-water distribution match the analytical value of each path. The paths are inflow from and outflow to the sea, a salt
layer shrinking by evaporation, transfer of the surface salt layer by structures `f_salt_struct`, the hand-over between the
surface and the subsurface, the subsurface sea boundary and well pumping, and salt water flowing along the bed through cells
with a building porosity or a subgrid channel width (developer.md §146, §148.7–§148.9, §266). The two setups of the bottom
flow (lockgv, lockwf) are also run in the earlier form (`f_salt_current = 0`) and judged in the same way. There is no
reference; `Check_saltledger.py` judges the results.

The residual of the ledger balance is at most 5.2e-8 of the largest term over all cases and all recorded rows (within the
8 digits of the CSV). Evaporation, pumps, the transfer inside the domain and the split of infiltration match the analytical
values to the digits of the CSV, and the salt water from the sea that disappears in the consistency clamp is at most
4.3e-15 of the inflow (the size of rounding). The spreading of the salt water along the bed and the volume pumped by the
well are judged by a lower bound and a range, and seepage (exout) and the subsurface sea boundary (gwsea) only by the
amounts being positive.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: sections and plans of the 13 cases](figs/setup.webp)

**Figure 1** Setup (values in the table below). (a)–(c) sea, sea2d: the sea in the westernmost column floods the dry land
and recedes (the vertical dashed lines in (b) are the times of the distributions that are judged). (d) evap: evaporation of
still water that is entirely salt. (e) pump0–2: a pump drawing from all cells to outside the domain. (f) xfer: a pump from
the western pond over a ridge to the eastern pond. (g) exin, exingv: infiltration into an empty aquifer. (h) lockgv: salt
water spreading along the bed of a box that mixes cells of different porosity. (i) lockwf: salt water spreading along the
bed of a channel of varying width. (j) exout: seepage in a depression at the foot of a slope. (k) gwsea: seawater intruding into an aquifer next to the sea,
and a well.

| Item | Value |
|---|---|
| Grid | ENC grid. All four sides are closed walls (in sea, sea2d and gwsea the westernmost column is the sea-area mask `fn_sw`) |
| Fresh/salt two-layer model | `fn_salt = '-'`. Density, interface roughness and the advected fraction are the defaults ($`\rho_f`$ = 1000, $`\rho_s`$ = 1025 kg/m³, `salt_ni` = 0.01, `salt_alpha` = 1). The salt flow along the bed is the form with inertia (`f_salt_current = 1`, the default); lockgv and lockwf are also run in the earlier form (`f_salt_current = 0`, `salt_ni` = 0.025). The surface salt layer `f_salt_surf` and the subsurface salt zone `f_salt_gw` are set per case |
| Transfer by structures | `f_salt_struct` = 0 (pump0; the default), 1 (pump1, xfer), 2 (pump2) |
| Hand-over between the surface and the subsurface | `f_salt_exch` = 1 (the default: infiltration takes the salt water at the bottom first, seepage the fresh water above first) |
| Output | Ledger `result_<case>/salt.csv` (every recording interval), distributions H, Hss, Hg, Hgs as .bil, weight A0000.bil (building porosity × plan-area ratio of the channel; exingv, lockgv, lockwf) |

| Case | Grid | Topography, aquifer | Initial state | Path, forcing | Time | Criteria |
|---|---|---|---|---|---|---|
| sea | 24 × 8, Δx = 10 m | Land z = 1 m | Land dry | Tide level (uniform) 0 → 2 m (5 min) → 2 m (15 min) → 1.3 m (20–30 min), `hsea0` = 1 m | dt 0.2 s, 1800 s | 1, 2, 10 |
| sea2d | 24 × 16, Δx = 10 m | Land z = 0.8–1.2 m (`z_sea2d.txt`) | Same | Same as sea | Same | 1, 2, 10 |
| evap | 10 × 10, Δx = 10 m | Flat z = 0 | Depth 0.5 m, entirely salt | Constant evaporation 2400 mm/day = 0.1 m/h | dt 10 s, 2 h | 1, 3, 10 |
| pump0, 1, 2 | 4 × 8, Δx = 10 m | Flat z = 0 | Depth 1 m, the bottom 0.3 m salt | 3.2 m³/s from all 32 cells to outside the domain (no outlet) | dt 1 s, 800 s | 1, 4, 10 |
| xfer | 9 × 8, Δx = 10 m | Column 5 is a ridge at z = 5 m | West (columns 1–4) depth 1 m with the bottom 0.3 m salt; east (columns 6–9) fresh 0.2 m | 3.2 m³/s from the 32 western cells to the 32 eastern cells | dt 1 s, 500 s | 1, 5, 10 |
| exin | 8 × 8, Δx = 10 m | Soil thickness 1.5 m, $`s_y`$ = 0.2 (capacity 0.3 m), Green-Ampt $`K_{sv}`$ = 3600 mm/h, $`\psi_f`$ = 0 | Depth 1 m with the bottom 0.4 m salt; aquifer empty | Infiltration (surface → ground) | dt 1 s, 600 s | 1, 6, 10 |
| exingv | Same | Same, building porosity 0.8 (uniform) | Same | Same | Same | 1, 6, 10 |
| lockgv | 16 × 8, Δx = 10 m | Flat z = 0, building porosity 0.4, 0.7, 1.0 (`gv_lock.txt`) | Still water 1 m deep with a 0.5 m salt layer at the bottom of the western half (columns 1–8) | Salt flow along the bed only (the water does not move) | dt 1 s, 600 s | 1, 7, 10 |
| lockwf | 8 × 16, Δx = 10 m | Column 4 is a channel (bed 0 m, width 10, 5, 2 m row by row); the rest is dry floodplain at z = 2 m | Depth 1 m in the channel, with a 0.5 m salt layer at the bottom of the channel in the southern half (rows 9–16) | Same | dt 1 s, 600 s | 1, 7, 10 |
| exout | 20 × 8, Δx = 2 m | Slope z = 1 → 0 m (columns 1–17) and depression z = −0.5 m (columns 18–20), aquifer base −1 m, $`K_{sv}`$ = 360 mm/h, lateral $`K_{sh}`$ = 0.01 m/s | Surface dry; aquifer entirely salt up to 80 % of its capacity | Seepage (ground → surface) and re-infiltration | dt 0.5 s, 3600 s | 1, 8, 10 |
| gwsea | 12 × 8, Δx = 2 m | Land z = 1 m, soil thickness 3 m (base −2 m), $`K_{sh}`$ = 0.01 m/s | Land dry, aquifer empty | Tide level fixed at 0.5 m, well (column 8, row 4) 2e-5 m³/s | dt 0.25 s, 10,000 s | 1, 8, 9, 10 |

## Theory

**Ledger.** The surface salt-water volume $`V_s`$ and the subsurface salt-water volume $`V_g`$ close with the cumulative
inflows and outflows as follows (explanation §10, [the chapter's ledger](../../../docs/en/users_guide/salt.md#ledger-saltcsv)).

```math
V_s = \sum_i h_{ss,i}\,g_{v,i}\,w_{f,i}\,A,
\qquad
V_g = \sum_i h_{gs,i}\,A
```

```math
\begin{aligned}
V_s(t) &= V_s(0) + I_{sea} - O_{sea} + I_{edge} - O_{edge} - O_{stage} - F_{in} + F_{seep} - O_{st} - L_s\\
V_g(t) &= V_g(0) + F_{in} - F_{seep} + G_{adj} + I_{sea,g} - O_{sea,g} - O_{pump} - L_g
\end{aligned}
```

Salt water is a part of the total, so when the total falls below the salt water, the salt water is reduced (consistency
clamp $`h_{ss} \le h`$, $`h_{gs} \le h_g`$). The volume removed is $`L_s`$, $`L_g`$; it arises in processes regarded as
removing only fresh water, such as evapotranspiration and water intake. The ledger and the rules for splitting each process
are ENCflow's own simplification (explanation §7, §9), and the analytical values of this check are the values that follow
from those rules and the volume balance.

**Salt water entering from the sea (sea, sea2d).** A sea cell is entirely salt. The salt water passing an edge is the water
discharge times the upstream concentration $`h_{ss}/h`$ and the advected fraction $`\alpha`$ (explanation §4); with
$`\alpha = 1`$, water that is entirely salt carries as much salt water as water. The salt flow along the bed cannot enter
beyond the free capacity $`h - h_{ss}`$ of the receiving cell (counted as the total entering from several edges at once;
developer.md §146.5. With a limit per edge only, the part of the total exceeding the free capacity disappears in the
consistency clamp). The water on land is only salt water that entered from the sea, so $`h_{ss} = h`$ holds in every land
cell, $`V_s = \sum h\,A`$ (the volume of water on land), and $`L_s = 0`$.

**Evaporation (evap).** Evaporation removes only water, so in water that is entirely salt the salt layer shrinks with the
depth. Evapotranspiration acts after the salt-water processing, so the clamp lags by one step. With the evaporation rate
$`E`$ and the time step $`\Delta t`$,

```math
L_s(t) = E\,(t - \Delta t)\,A_{\mathrm{tot}},
\qquad
V_s(t) = \left(h_{ss}^{0} - E\,(t - \Delta t)\right) A_{\mathrm{tot}}
```

With $`E`$ = 0.1 m/h, $`\Delta t`$ = 10 s and $`T`$ = 7200 s, $`L_s`$ = 1997.2222 m³ and $`V_s`$ = 3002.7778 m³.

**Structures (pump0–2).** Let the pumped depth be $`d(t) = q\,t / A_{\mathrm{tot}}`$ (no flow occurs, and the level falls
uniformly). `f_salt_struct` = 0 carries no salt water; 1 carries as salt water the part of the pumped depth up to the
thickness of the salt layer (bottom first); 2 carries only the salt fraction $`h_{ss}/h`$ of the pumped water (mixing ratio;
explanation §9). With 2, $`dh_{ss}/dh = h_{ss}/h`$, so the fraction stays at the initial $`h_{ss}^{0}/h^{0}`$. With the
default 0, all pumped water is treated as fresh and the salt water stays on the intake side, so specify 1 for runs that
drain seawater through pumping stations or sluices.

```math
\begin{aligned}
f = 0:&\quad V_s = \min\left(h_{ss}^{0},\ h^{0} - d\right) A_{\mathrm{tot}},\quad L_s = \max\left(0,\ h_{ss}^{0} - h^{0} + d\right) A_{\mathrm{tot}},\quad O_{st} = 0\\
f = 1:&\quad O_{st} = \min\left(d,\ h_{ss}^{0}\right) A_{\mathrm{tot}},\quad V_s = h_{ss}^{0}A_{\mathrm{tot}} - O_{st},\quad L_s = 0\\
f = 2:&\quad O_{st} = \frac{h_{ss}^{0}}{h^{0}}\,d\,A_{\mathrm{tot}},\quad V_s = \frac{h_{ss}^{0}}{h^{0}}\left(h^{0} - d\right) A_{\mathrm{tot}},\quad L_s = 0
\end{aligned}
```

At 800 s ($`d`$ = 0.8 m), $`(V_s, O_{st}, L_s)`$ is (640, 0, 320) for pump0, (0, 960, 0) for pump1 and (192, 768, 0) m³
for pump2.

**Transfer inside the domain (xfer).** A depth of 0.5 m is pumped from the western pond bottom first, so all 0.3 m of the
western salt water moves east. The final state is a depth of 0.5 m with $`h_{ss}`$ = 0 in the west and a depth of 0.7 m with
$`h_{ss}`$ = 0.3 m in the east; since the transfer stays inside the domain, $`V_s`$ stays at 960 m³ and $`O_{st}`$ = 0.

**Split of infiltration (exin, exingv).** Infiltration moves the salt water at the bottom underground first (explanation §7).
The capacity of the aquifer is $`C = s_d\,s_y`$ = 0.3 m (per cell area). In a cell with a building porosity $`g_v`$ the
surface depth is a column in the voids between the buildings, so filling the capacity takes a surface depth of $`C/g_v`$
(developer.md §148.7).

```math
F_{in} = V_g = C\,A_{\mathrm{tot}},
\qquad
V_s = \left(h_{ss}^{0} - \frac{C}{g_v}\right) g_v\,A_{\mathrm{tot}},
\qquad
G_{adj} = 0
```

exin ($`g_v`$ = 1) has $`F_{in}`$ = 1920 m³ and $`V_s`$ = 640 m³, and exingv ($`g_v`$ = 0.8) 1920 m³ and 128 m³.

**Salt water flowing through cells with a building porosity or a channel width (lockgv, lockwf).** As for the water, the edge
discharge $`Q_k`$ of the salt flow along the bed is multiplied by the edge passage ratio (the harmonic mean of the porosities
of the two cells) and by the width cap of edges between channel cells, and the change in salt-layer thickness is counted on
the void column and on the channel's plan area (developer.md §148.8, §148.9).

```math
\Delta h_{ss,i} = \frac{Q_k\,\Delta t}{A\,g_{v,i}\,w_{f,i}}
\quad\Rightarrow\quad
V_s = \sum_i h_{ss,i}\,g_{v,i}\,w_{f,i}\,A = \mathrm{const}
```

The bed is flat and the water is still, so the salt layer at rest has a uniform thickness. The share of salt water on the
side it spreads to is then the ratio of weights $`\sum_{\mathrm{side}} g_v w_f / \sum g_v w_f`$: 0.503 for the east of
lockgv and 0.518 for the north of lockwf (from the weights A0000.bil of the cells with water; in lockwf the end rows have a
channel length of half a cell, hence a plan-area ratio of 0.5). The salt flow has inertia, so it overshoots this share and
comes to rest while travelling to and fro. 600 s is on the way, and the check looks only at a lower bound of the spreading.

**Seepage (exout).** Seepage brings the fresh water above to the surface first (`f_salt_exch` = 1). The aquifer is entirely
salt, so the water seeping out into the depression is salt, and part of it infiltrates again through the floor of the
depression (the same setup as the schematic experiment C2 of test/salt). There is no analytical value for the amounts; the
check confirms that $`F_{seep}`$ and $`F_{in}`$ are positive (that the paths work) and that the ledger closes.

**Subsurface sea boundary and well (gwsea).** A sea cell is a prescribed head with water level = tide level, entirely salt,
and salt water enters and leaves with the head difference between the sea and the land (explanation §6). The aquifer, which
holds no fresh water, fills with salt water, and without the well it comes to rest at
$`h_g = h_{gs} = s_y\,(\eta_{sea} - z_b)`$ = 0.5 m, $`V_g`$ = 176 m³. The well pumps after the lateral flow and before the
salt-water transport, so at the time of pumping it is not yet decided whether the water that flowed in is fresh or salt.
The ledger counts the part that salt water fills after pumping as pumping $`O_{pump}`$ (developer.md §146.1). The well cannot
pump until salt water reaches it, so $`O_{pump}`$ is at most the demand $`q\,T`$ = 0.2 m³.

| Symbol | Meaning (column of salt.csv) | Unit |
|---|---|---|
| $`V_s`$, $`V_g`$ | Surface and subsurface salt-water volume (`vol_surf_m3`, `vol_gw_m3`) | m³ |
| $`I_{sea}`$, $`O_{sea}`$ | Volume entering the surface from the sea, volume leaving the surface to the sea (`in_sea_m3`, `out_sea_m3`) | m³ |
| $`I_{edge}`$, $`O_{edge}`$, $`O_{stage}`$ | Inflow and outflow at open edges, outflow to water-level-prescribed cells (`in_edge_m3`, `out_edge_m3`, `out_stage_m3`) | m³ |
| $`F_{in}`$, $`F_{seep}`$ | Volume moved by the split of infiltration and of seepage (`infil_m3`, `seep_m3`) | m³ |
| $`I_{sea,g}`$, $`O_{sea,g}`$ | Inflow and outflow at the subsurface sea boundary (`in_sea_gw_m3`, `out_sea_gw_m3`) | m³ |
| $`O_{pump}`$, $`O_{st}`$ | Salt water pumped by wells, salt water carried out of the system by structures (`out_pump_m3`, `out_struct_m3`) | m³ |
| $`L_s`$, $`L_g`$ | Volume removed by the surface and subsurface consistency clamps (`lost_surf_m3`, `lost_gw_m3`) | m³ |
| $`G_{adj}`$ | Difference arising on the subsurface side from the conversion in the hand-over (`gvadj_m3`) | m³ |
| $`h`$, $`h_{ss}`$ | Depth, thickness of the surface salt layer (H, Hss) | m |
| $`h_g`$, $`h_{gs}`$ | Subsurface storage and the salt water within it (as a water column; Hg, Hgs) | m |
| $`g_v`$, $`w_f`$ | Building porosity, plan-area ratio of the channel (output A = $`g_v w_f`$) | — |
| $`A`$, $`A_{\mathrm{tot}}`$ | Cell area, domain area | m² |
| $`E`$, $`q`$, $`d`$ | Evaporation rate, discharge of the pump and of the well, pumped depth | m/s, m³/s, m |
| $`s_d`$, $`s_y`$, $`C`$ | Soil thickness, specific yield, aquifer capacity | m, —, m |
| $`\eta_{sea}`$, $`z_b`$ | Tide level, aquifer base | m |

## Pass criteria

`Check_cases.sh` calls `Check_saltledger.py` with the arguments of each case. $`k`$ is a row of the ledger (all recorded
rows), and quantities without a superscript are the values of the last row.

**1. Closure of the ledger** (13 cases). Writing the difference between the left and right sides of the two ledger equations
of the theory, with the values of row $`k`$, as $`R_s^{k}`$ and $`R_g^{k}`$,

```math
\max_k \lvert R_s^{k} \rvert \le 2 \times 10^{-6}\,S,
\qquad
\max_k \lvert R_g^{k} \rvert \le 2 \times 10^{-6}\,S
```

$`S`$ is the largest of $`V_s`$, $`V_g`$, $`I_{sea}`$, $`I_{sea,g}`$, $`F_{in}`$ and $`F_{seep}`$ over all rows.

**2. Inflow from and outflow to the sea** (distribution 1 for sea; distributions 1 and 3 for sea2d). $`I_{sea} > 0`$,
$`O_{sea} > 0`$, and

```math
\max_k L_s^{k} \le 10^{-6}\,I_{sea},
\qquad
\max_{\mathrm{land}} \lvert h_{ss} - h \rvert \le 10^{-6} \max_{\mathrm{land}} h,
\qquad
\left\lvert V_s(t_N) - \sum_{\mathrm{land}} h\,A \right\rvert \le 10^{-5} \sum_{\mathrm{land}} h\,A
```

Land is every cell except the sea column; $`h`$ and $`h_{ss}`$ are H and Hss of distribution $`N`$ (600 s, 1800 s); $`t_N`$
is the ledger row at the time of distribution $`N`$ ($`N`$ × `dt_file` = 600 N s). The check fails if there is no row at that
time.

**3. Evaporation (evap).** In the row at $`T`$ = 7200 s,

```math
\left\lvert L_s - E\,(T - \Delta t)\,A_{\mathrm{tot}} \right\rvert \le 2 \times 10^{-6}\,E\,(T - \Delta t)\,A_{\mathrm{tot}},
\qquad
\left\lvert V_s - \left(h_{ss}^{0} - E\,(T - \Delta t)\right) A_{\mathrm{tot}} \right\rvert \le 2 \times 10^{-6} \left(h_{ss}^{0} - E\,(T - \Delta t)\right) A_{\mathrm{tot}}
```

**4. Pumps (pump0–2).** In the row at 800 s, $`V_s`$, $`O_{st}`$ and $`L_s`$ each lie within
$`2 \times 10^{-6} \times 0.3\,A_{\mathrm{tot}}`$ = 1.92e-3 m³ of the theoretical values at 800 s.

**5. Transfer inside the domain (xfer).** 

```math
\max_k \lvert V_s^{k} - 960 \rvert \le 2 \times 10^{-6} \times 960,
\quad
O_{st} = 0,
\quad
\lvert L_s \rvert \le 2 \times 10^{-6} \times 960,
\quad
\max_{\mathrm{W}} \lvert h_{ss} \rvert \le 10^{-6},
\quad
\max_{\mathrm{E}} \lvert h_{ss} - 0.3 \rvert \le 10^{-6}
```

W is the western pond (columns 1–4), E the eastern pond (columns 6–9), and $`h_{ss}`$ is Hss at 500 s (m).

**6. Split of infiltration (exin, exingv).** In the row at 600 s, $`F_{in}`$ and $`V_g`$ are 1920 m³ and $`V_s`$ is 640 m³ for
exin and 128 m³ for exingv, each within a relative $`2 \times 10^{-6}`$. $`\lvert G_{adj} \rvert \le 2 \times 10^{-6} \times 1920`$ m³.

**7. Salt flow along the bed (lockgv, lockwf, and lockgv_f0, lockwf_f0 run in the earlier form).**

```math
\max_k \lvert V_s^{k} - V_s^{0} \rvert \le 2 \times 10^{-6}\,V_s^{0},
\quad
\lvert L_s \rvert \le 2 \times 10^{-6}\,V_s^{0},
\quad
\left\lvert \sum_i h_{ss,i}\,a_i\,A - V_s \right\rvert \le 10^{-5}\,V_s^{0},
\quad
\frac{\sum_{\mathrm{side}} h_{ss}\,a\,A}{\sum h_{ss}\,a\,A} \ge f_{\min}
```

$`a`$ is the weight in the output A0000.bil ($`g_v w_f`$), and $`h_{ss}`$ is Hss at 600 s. The side spread to and the lower
bound $`f_{\min}`$ are the east (columns 9–16) and 0.2 for lockgv, and the north (the top 8 rows) and 0.1 for lockwf.

**8. The paths work** (last row). $`F_{seep} > 0`$ and $`F_{in} > 0`$ in exout, $`I_{sea,g} > 0`$ in gwsea.

**9. Well (gwsea).** Against the demand $`q\,T`$ = 2e-5 m³/s × 10,000 s = 0.2 m³,

```math
0.9\,q\,T \le O_{pump} \le \left(1 + 10^{-6}\right) q\,T,
\qquad
\lvert L_g \rvert \le 10^{-6}\,I_{sea,g}
```

**10. MPI (`Run_MPI.sh N`).** The 13 cases are run on N ranks and on 1 rank (the same executable); Log.txt, salt.csv and the
last distributions Hss9998.bil and Hgs9998.bil (those the case writes) must match byte for byte, and the N-rank results must
pass criteria 1–9. This checks that the aggregation of row partial sums in the ledger does not depend on the number of
ranks, and that the receiving-side limit of the salt flow along the bed and the transfer by structures take the same values
across band boundaries (in sea2d the ground elevation varies in both x and y, and the flow direction changes across the
band boundaries).

`Run.sh` returns exit code 1 if any of criteria 1–9 fails.

## Results

![Results: closure of the ledger, and the sea, evaporation and structure paths](figs/result.webp)

**Figure 2** (a) Residual of the ledger closure of the 13 cases (divided by the largest term $`S`$; grey is the tolerance,
and the dotted line marks the 8 significant digits of the CSV). Open markers are residuals of 0. (b) Inflow, outflow and
surface volume of sea (dotted) and sea2d (solid), and the volume of water on land counted from the H distribution
(circles). (c) Surface volume and removed volume of evap; the dashed lines are the analytical values. (d) Surface salt-water
volume of pump0–2 and the analytical values. (e) Salt-water volume of each pond of xfer (from the Hss distribution).

![Results: hand-over between the surface and the subsurface, the well, and the spreading of salt water along the bed](figs/result_exch.webp)

**Figure 3** (a) Surface and subsurface salt-water volumes of exin and exingv (0 s and 600 s). The dashed lines are the
analytical values. (b) Seepage, re-infiltration and surface volume of exout. (c) Salt water pumped by the well of gwsea and
the demand. Grey is the tolerance range at 10,000 s. (d) Salt layer of lockgv at 600 s (8 rows and the volume-weighted
mean). (e) Salt layer in the channel of lockwf, and the plan-area ratio of each row. (f) Share of salt water on the side it
spreads to, with its lower bound and the share at rest. Open circles are the runs in the earlier form.

| Case | Quantity judged | Computed | Tolerance | Verdict |
|---|---|---|---|---|
| 13 cases | Closure residual ÷ S (surface, subsurface) | Largest 2.8e-8 (surface of sea), 5.2e-8 (subsurface of gwsea); both 0 in 6 cases | ≤ 2e-6 | Pass |
| sea | Inflow, outflow; removed ÷ inflow | 28845.59, 23128.06 m³; 4.3e-15 | > 0; ≤ 1e-6 | Pass |
| sea | Distribution 1: largest land difference; volume | 0 (largest depth 0.978 m); 15883.81 m³ = ledger | ≤ 1e-6; relative 1e-5 | Pass |
| sea2d | Inflow, outflow; removed ÷ inflow | 55375.46, 44241.51 m³; 4.2e-15 | > 0; ≤ 1e-6 | Pass |
| sea2d | Distributions 1, 3: largest land difference; volume | 0, 0 (largest depth 1.156, 0.500 m); 32497.06, 11133.95 m³ = ledger | ≤ 1e-6; relative 1e-5 | Pass |
| evap | $`L_s`$, $`V_s`$ | 1997.2222 m³, 3002.7778 m³ (8 digits equal to the analytical values) | Relative 2e-6 | Pass |
| pump0 | $`V_s`$, $`O_{st}`$, $`L_s`$ | 640, 0, 320 m³ | 1.92e-3 m³ | Pass |
| pump1 | Same | 0, 960, 0 m³ | Same | Pass |
| pump2 | Same | 192, 768, 0 m³ | Same | Pass |
| xfer | Largest difference of $`V_s`$; $`O_{st}`$, $`L_s`$; Hss west, east | 0; 0, 0; 0, 1.19e-8 m | 1.92e-3 m³; 0, 1.92e-3 m³; 1e-6 m | Pass |
| exin | $`F_{in}`$, $`V_s`$, $`V_g`$, $`G_{adj}`$ | 1920, 640, 1920, 0 m³ | Relative 2e-6 | Pass |
| exingv | Same | 1920, 128, 1920, 0 m³ | Relative 2e-6 | Pass |
| lockgv | Largest volume difference, $`L_s`$; volume of the distribution; share in the east | 0, 0; 2225.0 m³ = ledger; 0.653 | 2e-6; 1e-5; ≥ 0.2 | Pass |
| lockwf | Same (share in the north) | 0, 0; 205.0 m³ = ledger; 0.430 | 2e-6; 1e-5; ≥ 0.1 | Pass |
| lockgv_f0, lockwf_f0 | Same (earlier form; shares in the east and in the north) | 0, 0; 2225.0, 205.0 m³ = ledger; 0.299, 0.185 | Same (≥ 0.2, 0.1) | Pass |
| exout | $`F_{seep}`$, $`F_{in}`$ | 16.77 m³, 0.888 m³ | > 0 | Pass |
| gwsea | $`I_{sea,g}`$; $`O_{pump}`$ ÷ demand; $`L_g`$ | 175.27 m³; 0.960; 3.2e-12 m³ | > 0; 0.9–1; ≤ 1e-6 × inflow | Pass |

- The size of the closure residual is set by the 8 significant digits of the CSV, and pump1, pump2, xfer, exin, lockgv
  and lockwf are 0 for both the surface and the subsurface.
- In sea and sea2d the water on land has Hss = H in every cell both at high tide (600 s) and after the tide has receded
  (1800 s) (difference 0 in the float32 output). Eight tenths (0.80) of the inflow return to the sea, and the surface volume
  of the ledger agrees with the volume of water on land counted from the H distribution within a relative 3e-8 (rounding of
  the float32 output and of the CSV).
- evap, pump0–2, xfer, exin and exingv match the analytical values to the digits of the CSV. In the distribution of evap at
  7200 s, Hss = 0.300278 m against H = 0.300000 m, which shows the one-step lag (2.8e-4 m). The difference of 1.19e-8 m
  between Hss of the eastern pond of xfer and 0.3 m is the rounding of the float32 output.
- In lockgv and lockwf the surface salt-water volume does not change in any row while the salt water flows between cells of
  different porosity or channel width, and the consistency clamp does not act. At 600 s the salt water of lockgv has run
  against the eastern wall and gathered on that side, and its share in the east, 0.653, exceeds the 0.503 at rest. In lockwf
  it has not yet reached the northern end, and the share in the north, 0.430, is eight tenths of the 0.518 at rest. In the
  earlier form the shares are 0.299 and 0.185, both still spreading. The check is only a lower bound and does not compare the
  speed of spreading with theory here (for the speed see [test/saltwedge](../../saltwedge/en/README.md)). The 8 rows of
  lockgv differ by 0.01–0.12 m with the different arrangement of porosities (Figure 3 (d); the largest at the eastern end).
- exout is judged only by the amounts being positive. In 60 minutes 16.77 m³ seeps out and 0.888 m³ infiltrates again from
  the depression, and the subsurface salt water decreases from 138.24 to 122.35 m³. The surface consistency clamp removes
  1.7e-3 m³ (1.0e-4 of the seepage) within the first 30 minutes, and this amount is not judged (the same phenomenon as C2 of
  test/salt). Hss/H of the water in the depression is 0.99989.
- The well of gwsea cannot pump until salt water reaches the well cell, and the volume pumped over 10,000 s is 0.960 of the
  demand. The 0.0079 m³ it could not pump (396 s of demand) all arises by the record at 1000 s. The subsurface salt water is
  175.1 m³, approaching the 176 m³ at rest without the well. The outflow to the sea $`O_{sea,g}`$ is 0 throughout.

The values in this section that do not appear in the log (outflow ÷ inflow of sea and sea2d, relative difference between
the ledger and the volume of water on land, volumes and times of exout and gwsea, shares at rest, distribution values of
evap) are counted from salt.csv and the distributions in `result_<case>/`.

## Limitations

- Of the ledger columns, inflow and outflow at open edges $`I_{edge}`$, $`O_{edge}`$, outflow to water-level-prescribed
  cells $`O_{stage}`$ and the subsurface outflow to the sea $`O_{sea,g}`$ are 0 in all 13 cases, so the closure check does
  not exercise these columns.
- Transfer by structures is checked with pumps only. Transfer by culverts, diversions and the sinks of internal sources, and
  the split with `f_salt_exch` = 2 and 0, are not part of this check (the split of the exchange is C1–C4 of
  [test/salt](../../salt/en/README.md)).
- Salt water has only a volume. Salt water concentrated by evaporation and precipitated salt cannot be represented; only the
  volume appears in `lost_surf_m3`. Salinity and precipitation are followed with
  [water quality](../../../docs/en/users_guide/wq.md) ([test/wqsalt](../../wqsalt/en/README.md)).
- The limit on the stock of the sending side in the earlier form (`f_salt_current = 0`) and the limit on the lateral flow of
  the subsurface salt zone are per edge, and it is known that they can exceed the stock when salt water leaves through several
  edges at once (the ledger still closes; [handoff 00aq](../../../docs/handoff/00aq.md), in Japanese. The default form counts
  the total per cell and scales it down). The combination of cells with a σ cross-section and the fresh/salt two-layer model
  is not part of this check.
- The amounts of exout and gwsea and the speed of spreading along the bed are not compared with analytical values here. The
  Ghyben–Herzberg relation of the subsurface sea boundary and its response to the tide are checked in
  [test/freshlens](../../freshlens/en/README.md) and [test/gwtide](../../gwtide/en/README.md), and the speed of salt water
  advancing along the bed in [test/saltwedge](../../saltwedge/en/README.md).
- The cumulative values of the ledger start again from 0 after a restart (this check does not include restarts). Criterion 10
  for MPI is agreement between N ranks and 1 rank, not agreement with the serial run.

## How to run

```
make
./Run.sh          # 13 cases and 2 in the earlier form → Check_cases.sh (criteria 1–9). About 30 s on 1 thread
./Run_MPI.sh 2    # the same runs on 2 ranks and on 1 rank, compares the bytes, then criteria 1–9 (criterion 10)
python3 Fig.py    # draws Figures 1–3 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

Pass or fail is judged by `Check_saltledger.py` and becomes the exit status of `Run.sh` and `Run_MPI.sh`. There is no
reference. The CI runs `./Run.sh` (serial) and `./Run_MPI.sh 2` on every push. `Fig.py` reads the results of `Run.sh`
(salt.csv and the distributions in `result_<case>/`).

| File | Contents |
|---|---|
| `Run.sh` | Runs the 13 cases, and lockgv and lockwf in the earlier form, serially and judges them with `Check_cases.sh` (screen output in Screen.log) |
| `Run_MPI.sh N` | The same runs on N ranks and on 1 rank, compares the bytes and judges them (N ≤ 4) |
| `make_f0.sh` | Makes the parameter files `wrk_param_<case>_f0.txt` that run lockgv and lockwf in the earlier form (called by `Run.sh` and `Run_MPI.sh`) |
| `Check_cases.sh` | Calls `Check_saltledger.py` with the arguments of each case |
| `Check_saltledger.py` | The checks themselves (Python standard library only) |
| `param_<case>.txt` | The 13 configurations |
| `data_saltledger/`, `make_data.py` | Inputs (sea mask, ground elevation, depth, salt layer, soil thickness, building porosity, channel width and channel mask, intake and outlet cells) and the script that regenerates them |
| `Fig.py` | Figures 1–3 |

## Related documents

- [Fresh/salt two-layer model](../../../docs/en/users_guide/salt.md) (transfer of salt water by structures, ledger
  salt.csv, notes on use) and [its explanation](../../../docs/en/users_guide/salt_models.md) (§4 surface salt layer,
  §6 subsurface sea boundary, §7 exchange between the surface and the subsurface, §9 transfer by structures, §10 keeping the
  salt-water volume and the part that disappears), [structures](../../../docs/en/users_guide/structure.md)
- developer.md §146 (§146.1 ledger, §146.2 `f_salt_struct`, §146.3 fresh/salt split of evapotranspiration, §146.5
  receiving-side limit of the bottom gravity current, §146.9 gvadj), §148.7 (area basis of the subsurface storage), §148.8
  (building porosity and the gravity current), §148.9 (channel width and the gravity current), §266 (the form of the bottom
  flow with inertia) (in Japanese), [handoff 00aq](../../../docs/handoff/00aq.md) (in Japanese)
- [test/salt](../../salt/en/README.md) (basic rules of the fresh/salt two-layer model),
  [test/saltwedge](../../saltwedge/en/README.md) (compares the bottom salt flow with theory),
  [test/wqsalt](../../wqsalt/en/README.md),
  example [coastal_salinity_recovery](../../../examples/coastal_salinity_recovery/en/README.md) (`f_salt_struct = 1` at a
  drainage pumping station, and well pumping)
