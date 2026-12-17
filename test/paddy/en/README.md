# test/paddy — device laws of the outlets of paddy tanks and plots, water conservation, and combination with water quality and sediment

> English mirror of test/paddy/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case verifies [paddy-field storage and paddy-field dams](../../../docs/en/users_guide/paddy.md) (`fn_paddy`). The
mean ponding depths in the ledger `paddy.csv` of the model are compared with the exact solutions of the ordinary
differential equation of the water balance of a single plot and with reference solutions that `Check_paddy.py` computes
after rewriting the device laws independently. For both the tanks on the area fraction of a cell (representation A; one-way
and two-way) and representation B, which resolves the plots on a 5 m grid (`fn_pd_plot`), the case checks drainage,
backflow, overflow and water conservation, and it checks the combination with water quality (`fn_wq`), sediment
(`fn_geomorph`) and the catchment fraction (`fn_pd_catch`), save → restart, and 33 stops.

The water-level board and the V-notch agree with the exact solutions to relative 9.2×10⁻⁵ and 1.3×10⁻⁴ (the error of the
explicit scheme with dt = 2 s) and with the reference solutions of the same explicit scheme to the order of 10⁻¹⁵; the
circular and rectangular holes and the separated type agree with the reference solutions by direct quadrature within
relative 3.2×10⁻⁸. Water is conserved in the closed domain to 6.7×10⁻¹⁵ m. The drainage of a 3000 m² plot of
representation B agrees with the exact solution of the weir to relative 8.65×10⁻⁴ (43 % of the tolerance 2×10⁻³), the
check with the smallest margin of all.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: schematic of the tanks, cross-section of the two-way mode, outlet devices and the plots of representation B](figs/setup.webp)

**Figure 1** Setup. (a) The tanks of representation A. The paddy fields of a cell are divided into class 1 with normal
outlets and class 2 with paddy-field dams; the outlets are pipes under the levee that discharge to the surface (the shallow
water flow on the non-paddy part of the cell). Water above the levee height moves to the surface at once, and the decrease
in depth leaves the system. (b) The step-shaped cross-section of the two-way mode. Below the levee, the surface water lies
only on the non-paddy area f. In tw_back, surface water 0.15 m deep flows back into the empty paddy fields and the levels
even out at 0.06 m; in tw_fill, water 0.50 m deep above the levee fills the paddy fields in the first step and becomes
0.338 m. (c) The outlet devices (blue is the water surface at a ponding depth of 0.25 m). (d)–(f) The plots of
representation B (colours), levees (thick lines on the plot boundaries) and outlets (arrows). (d) In b_drain, two plots
drain into the drain on the east; b_rw and b_rwc make the dashed column into channel cells 1 m wide. (e) b_tight has 5
plots without outlets; the hatched cells start with a depth of 0.2 m. (f) b_back and b_ext are closed domains where the
water outside the plots enters through the outlets (in b_ext also over the levees).

| Item | Value |
|---|---|
| Domain (representation A) | 10 × 8 cells (Δx = Δy = 10 m, 8000 m²), flat ground (z = 0). Two rows per rank even with np = 4 |
| Domain (representation B) | Δx = Δy = 5 m; 16 × 32 (b_drain, b_rw, b_rwc), 20 × 16 (b_tight), 20 × 20 (b_back and others) and 20 × 12 (b_chain) cells |
| Boundaries | the device-law configurations (base, open, sep, steady, spill, dflt) have free outflow on all four sides, and the drained water leaves the domain at once. The surface water depth is at most 1.6 cm (spill), so the outlets are not submerged. The configurations that check conservation are closed domains |
| Paddy fields (A) | area fraction 1 (maps in mix, wash, splash, tw_flood and catch_sp; 0.6 in tw_back, tw_fill and tw_drain; 0.5 in catch), levee height 0.30 m, representative plot area 3000 m² (500 m² in open and sep; 300 m² in mix, tw_back, tw_fill and tw_flood) |
| Outlets | Figure 1 (c). Discharge coefficient C = 0.6, g = 9.8 m/s² |
| Time | dt = 2 s for A (1 s for splash, tw_flood, sed_tw and wq_kd), 0.5 s for B. Ledger `paddy.csv` every 600 s |
| Input | maps in `data_paddy/`. The inputs of B (plot numbers, outlets, classes, ground, initial depths) are made in `data_paddy/b_*.txt` by `make_plots.py` before the runs of B in `Run.sh` and `Run_MPI.sh` (ignored by git) |

There are 54 runs (not counting the checks of stops). Each is named after `param_<name>.txt` (`param.txt` for base) or is
a variant that `Run.sh` makes with sed ("variant" in the table below).

| Configuration | Contents | Check |
|---|---|---|
| base | drainage over a water-level board only (type 0; crest 0.03 m, width 0.30 m) for 12 h, from a ponding depth of 0.25 m, no decrease in depth | 1, 2 |
| open | adoption ratio 0.5. Class 1 = V-notch 60°, class 2 = circular hole φ0.05 (both type 2; board crest 0.29 m), 24 h | 2 |
| sep | class 1 = rectangular hole 0.12 × 0.05 m (bottom 0.03 m), class 2 = separated type (crest of the outflow control plate 0.20 m), 24 h | 2 |
| steady | constant rain of 20 mm/h for 48 h, adoption ratio 0.5 (class 2 is the separated type without overflow of the outflow control plate), decrease in depth 5 mm/d | 3 |
| spill | 80 mm/h for 6 h, then no rain for 6 h. All default class 2 (separated type), no decrease in depth | 3 |
| mix, mix_nopd | maps that change the area fraction, adoption ratio and void ratio of buildings by column, walls on all four sides, 10 mm/h for 2 h. mix_nopd is a variant without `fn_paddy` | 4 |
| dflt, dflt_explicit | minimal input with the paddy area fraction only, 1 h. dflt_explicit is a variant that gives the 10 values equal to the defaults explicitly | 4 |
| wash | a box with walls on all four sides and water 0.05 m deep, 50 mm/h for 1 h. Only the raindrop term of wet-slope erosion (`wash_kr` = 0.01). Area fraction as in mix | 5 |
| splash | a box that stays dry because the infiltration capacity (Green-Ampt 72 mm/h) exceeds the rain of 30 mm/h, with dry-slope erosion only (`spl_kr` = 0.003, morfac = 5) | 5 |
| tw_back | two-way (`f_pd_exchange = 1`). Walls on all four sides, area fraction 0.6, surface water depth 0.15 m, empty paddy fields, 4 h | 6 |
| tw_fill | two-way. Surface water depth 0.50 m (above the levee), ponding depth 0.03 m, 600 s | 6 |
| tw_flood | two-way. Maps of area fraction 0–0.9 and adoption ratio, flood water of 1.0 m³/s from the west column for 2 h | 6 |
| tw_drain, tw_save, tw_restart | two-way. From surface water depth 0.50 m and full paddy fields (area fraction 0.6, adoption ratio 0.5), the flood recedes through free outflow for 12 h. Save at 6 h → restart | 6, 12 |
| b_drain | representation B. Two plots of 10 × 12 cells (3000 m²; class 1 = water-level board, class 2 = circular hole φ0.05 and board crest 0.29 m) drain into the drain on the east (ground −0.5 m, free outflow on the east side) for 12 h. Ponding depth before the run 0.25 m | 7 |
| b_rw, b_rwc | the column that the outlets of b_drain point to becomes channel cells 1 m wide (subgrid width, no bank). b_rwc is a closed variant with high ground east of it, 6 h | 7 |
| b_tight | 5 plots without outlets (a diagonal staircase boundary, pools touching at a checkerboard corner, two cells on a diagonal inside another plot), 20 mm/h for 1 h | 7 |
| b_over | 60 mm/h for 1 h on a plot in a closed domain (ponding depth before the run 0.28 m; overflow of the levees), decrease in depth 5 mm/d, 2 h | 7 |
| b_back, b_save, b_restart | closed domain. Water level outside the plot 0.20 m (below the crest), backflow through the outlet into the plot from 0.05 m for 12 h. Save at 6 h → restart | 7, 12 |
| b_ext | water level outside the plot 0.40 m (above the crest), 2 h | 7 |
| b_bank | a channel east of the plot (bank crest = ground + 0.1 m), outside level 0.20 m, 1 h | 7 |
| b_chain | the outlet of plot A (depth 0.25 m) points to the neighbouring plot B of the same area (depth 0) (drainage from plot to plot), 6 h | 7 |
| wq_a, wq_save, wq_restart | base with a concentration of the ponding before the run of 10 mg/L, half-life 6 h, decrease in depth 5 mm/d. Save at 6 h → restart | 8, 12 |
| wq_rain, catch_wq | steady with a rain concentration of 2 mg/L. catch_wq is a variant with the area fraction set to 0.5 and a catchment fraction of 0.3 | 8 |
| wq_tw | tw_back with an initial concentration `wq_c0` = 5 mg/L of the surface water | 8 |
| wq_b | b_over with a concentration of the ponding before the run of 10 mg/L and a rain concentration of 2 mg/L | 8 |
| wq_vs | a closed box where the ponding depth stays at 0.10 m (class 1) and 0.20 m (class 2), settling velocity `wq_vs` = 0.05 m/d only, 24 h | 8 |
| sed_tw, sed_cont, sed_save, sed_restart | tw_flood with suspended sediment at a volume concentration of 0.002 in the flood water (no entrainment, practically no settling). Save at 1 h → restart with a landform step of 7 s | 9, 12 |
| b_sed | b_ext with bed load (d50 1 mm, soil depth 1 m) | 9 |
| b_taueff, b_bmix | b_sed with the effective shear `f_taupart = 2` added, and with mixed grain sizes `f_bedmix = 1` (0.5 mm and 2 mm, half each) | 9 |
| wq_kd, wq_kd_off | sed_tw with a substance of 2 mg/L in the flood water, `wq_kd` = 200 L/kg, the tanks start empty. _off is a variant without `wq_kd` | 10 |
| wq_bkd, wq_bkd_off | flood water of 1.0 m³/s (substance 2 mg/L, suspended sediment 0.002) from the west edge into the terrain of b_back for 2 h, `wq_kd` = 200 L/kg, decrease in depth 100 mm/d, the plot starts empty | 10 |
| catch, catch_tw | closed box, area fraction a = 0.5, catchment fraction c = 0.3, rain of 20 mm/h for 2 h (no outlet flow, no decrease in depth). _tw is the two-way variant | 11 |
| catch_zero, catch_zero_tw | variants of steady and tw_drain given a catchment fraction map of 0 | 11 |
| catch_sp, catch_sp_tw | closed box with the area fraction, adoption ratio and catchment fraction varying from place to place (across the band boundaries), rain of 20 mm/h for 2 h, ponding before the run 0.01 m, rain concentration 2 mg/L | 11 |
| rs_cont, rs_save, rs_restart | continuous run of steady for 12 h, and save at 6 h → restart | 12 |

There are 33 checks of stops (item 13). Inputs and restart of A: paddy fields on a channel cell (rw), area fraction > void
ratio (overgv), adoption ratio out of range (adoptbad), an outflow control plate for type 0 (plate0), the area fraction
given twice (twofrac), ponding depth before the run > levee height (h0big), restart with the paddy fields disabled while
the saved file remains (orphan). Two-way: restart with a different exchange mode from the saved state (tw_mode), non-paddy
share < 0.01 (tw_smin), a pond cell (tw_pond), debris flows (tw_db), the non-hydrostatic correction (tw_nh), suspended
sediment with mixed grain sizes (tw_bmix). Catchment fraction: out of range (catch_range), a cell without paddy fields
(catch_nopd), area fraction + catchment fraction > void ratio (catch_gv), raindrop erosion (catch_ero). Input errors of B:
a plot cell on the outer rows and columns (b_ring), an outlet pointing to its own plot (b_self), an outlet on a cell that
is not a plot cell (b_noplot), different classes within a plot (b_class), a non-integer plot number (b_id), an outlet
pointing to a cell whose ground is not below the crest (b_up), outlets facing each other (b_face). B with inputs of A only:
b_frac, b_exch, b_catch, b_aonly. Combinations with B: the non-hydrostatic correction (b_nh), debris flows (b_db),
restart with a different representation (b_mode).
Restart with water quality or suspended sediment enabled differently from the saved state (wq_mode, sed_mode).

## Theory

**Water balance of a tank.** The paddy area fraction a of a cell is split by the adoption ratio r into class 1 (normal
outlets; $`a_1 = a(1 - r)`$) and class 2 (paddy-field dams; $`a_2 = ar`$), and the paddy fields of class c share the same
ponding depth $`H_c`$. There is one outlet per representative plot area A, and the outflow per paddy area is $`Q_c/A`$
(the same form as an earlier study that represented paddy fields on a coarse grid as tanks on the area fraction of the
cell[^nihei2024]).

```math
\frac{dH_c}{dt} = R - \frac{Q_c(H_c,\ h_D)}{A} - p, \qquad H_c \le h_{\mathrm{lev}}
```

Water above the levee height moves to the surface at once[^maff2026]. The model is explicit and advances rain → outlet
flow → overflow → decrease in depth in this order in each step (the water moved in one step is capped by the storage
above the height where the flow starts). If all cells are the same, it reduces to the ordinary differential equation of a
single plot $`A\,dH/dt = -Q(H)`$ (without rain or decrease in depth).

**Device laws (free outflow).** The discharge of one outlet[^maff2026]. z is the height of the crest, of the apex of the
notch or of the bottom of the hole.

```math
Q_{\mathrm{w}} = \tfrac{2}{3}C\sqrt{2g}\,B\,(H - z)^{3/2}, \qquad
Q_{\mathrm{V}} = \tfrac{8}{15}C\tan\tfrac{\theta}{2}\sqrt{2g}\,(H - z)^{5/2}, \qquad
Q_{\mathrm{r}} = \tfrac{2}{3}C\sqrt{2g}\,b\left[(H - z)^{3/2} - \max(H - z - e,\ 0)^{3/2}\right]
```

The circular hole is written with G, the integral of the chord width that holds even at low heads where only part of the
hole is submerged[^yoshikawa2010][^miyazu2012], made dimensionless by the diameter.

```math
Q_{\mathrm{c}} = C\sqrt{2g}\,d^{5/2}\,G\!\left(\frac{H - z}{d}\right), \qquad
G(\eta) = \int_0^{\min(\eta,\,1)} 2\sqrt{u\,(1 - u)}\,\sqrt{\eta - u}\;du
```

Type 1 (separated type) is $`\min(Q_{\mathrm{w}}^{\mathrm{board}},\ Q_{\mathrm{c}} + Q_{\mathrm{w}}^{\mathrm{plate}})`$ and type 2
(integrated type) is the sum of the hole and the overflow of the crest of the water-level board. There are also
submerged formulas for the downstream depth $`h_D`$, but they have no effect in the device-law configurations of this case.

**Exact solutions.** The weir and the V-notch (z = 0) are solved by separation of variables.

```math
(H - z)^{-1/2} = (H_0 - z)^{-1/2} + \frac{k}{2A}\,t,\quad k = \tfrac{2}{3}C\sqrt{2g}\,B; \qquad
H^{-3/2} = H_0^{-3/2} + \frac{3}{2}\,\frac{k_V}{A}\,t,\quad k_V = \tfrac{8}{15}C\tan\tfrac{\theta}{2}\sqrt{2g}
```

The equilibrium $`H^*`$ under constant rain R and decrease in depth p is set by $`Q(H^*)/A = R - p`$. At the fixed point of
the explicit scheme, "the depth after the rain is added" takes this value. The outflow of the hole of class 2 is 3.28 mm/h
(per paddy area) even at the levee height, smaller than the rain, so the paddy fields become full, and this sets the rate
of overflow ($`A_2`$ is the paddy area of class 2 and $`Q_2`$ the device law of class 2).

```math
H^* = z + \left(\frac{(R - p)\,A}{k}\right)^{2/3} = 0.128778\ \mathrm{m}, \qquad
\dot V_{\mathrm{spill}} = A_2\left[(R - p) - \frac{Q_2\!\left(h_{\mathrm{lev}} + (R - p)\,\Delta t\right)}{A}\right]
```

**Reference solutions.** `Check_paddy.py` writes the device laws independently and solves a single plot with an explicit
scheme in the same order as the model. G is computed directly by 48-point Gauss–Legendre quadrature after the substitution
$`u = (1 - \cos\vartheta)/2`$, $`\vartheta = \vartheta_m(1 - v^2)`$, which removes the singularities at the end points (the
model uses a table and an expansion). The plots of representation B are compared with $`A\,dH/dt = -Q(H)`$ solved by the
classical Runge–Kutta method (RK4, step 2 s).

**Step-shaped cross-section of the two-way mode.** Below the levee, the volume of the surface water on a paddy cell (per
cell area) lies only on the non-paddy share f. The water of the surface and the tanks is $`S = v(h) + aH`$, without double
counting.

```math
v(h) = \begin{cases} f\,h & (0 \le h \le h_{\mathrm{lev}}) \\ h - (1 - f)\,h_{\mathrm{lev}} & (h > h_{\mathrm{lev}}) \end{cases}, \qquad f = 1 - \frac{a}{g_v}
```

In tw_back (a = 0.6, $`g_v`$ = 1), $`S = 0.4 \times 0.15 = 0.06`$ m is conserved, and the levels of both even out where
$`(f + a)\,h = h = 0.06`$ m. The reference solution solves the device law in both directions and the cap on the transfer
in one step (half the level difference) in the same order as the model. In tw_fill, the water above the levee fills the
paddy fields in the first step; the surface water depth becomes $`0.50 - 0.6\,(0.30 - 0.03) = 0.338`$ m and the inflow
over the levee $`0.6 \times 8000 \times 0.27 = 1296`$ m³. In tw_flood, the flood water $`1.0 \times 7200/8000 = 0.9`$ m
goes into the increase of S and the decrease in depth.

**Water level of representation B.** When the levels even out in a closed domain, the level is set by volume
conservation. The plot is 1/4 of the domain, so $`e_{\mathrm{eq}} = 0.75\,e_0 + 0.25 \times 0.05`$ m (b_back 0.1625 m,
b_ext 0.3125 m), and b_chain, with two plots of the same area, gives 0.125 m. The depth of a channel cell of b_rwc is the
depth within the width, so the volume is counted with the plan fraction $`a_p`$ (width × length of the channel in the
cell / cell area; 1 × 5/25 = 0.2 in the middle of the column, 0.1 for the two cells at the ends, 1 elsewhere).

```math
V = \sum_n h_n\,a_{p,n}\,\Delta x^2 = 2 \times 3000 \times 0.25 = 1500\ \mathrm{m^3}
```

**Water quality.** The tank is fully mixed, and outlet flow, overflow and the decrease in depth leave at the tank
concentration $`c_t`$, so they do not change the concentration. First-order decay gives $`c_t = 10 \cdot 2^{-t/T_{1/2}}`$
($`T_{1/2}`$ = 6 h). Settling is divided by the ponding depth h of the tank, and the difference between the solution of the
discrete formula $`c^{n+1} = c^n(1 - x)`$ ($`x = v_s\Delta t/h`$) and the continuous solution is the time-discretisation
error.

```math
c_t(t) = 10\,(1 - x)^{n},\quad n = \frac{t}{\Delta t}, \qquad
\frac{10\,e^{-nx} - c_t}{10\,e^{-nx}} \approx \frac{n x^2}{2} = \frac{v_s^2\,t\,\Delta t}{2h^2}
```

The concentration of a tank that receives only rain at 2 mg/L approaches 2 mg/L. In wq_tw, the water that enters by
backflow has the initial surface concentration $`M_0/((1 - 0.6) \times 0.15 \times 8000)`$. The initial surface mass is set
as `wq_c0` × depth (a rectangular conversion), so this concentration is 5/0.4 = 12.5 mg/L (a known simplification described
in the limits of the combination with water quality in the user guide).

**Two-phase partitioning.** The dissolved fraction, excluding the particulate part attached to suspended sediment (volume
concentration $`C_s`$, density $`\rho_s`$ = 2650 kg/m³), is $`f_d = 1/(1 + K_d\rho_s C_s)`$ ($`K_d`$ = 0.2 m³/kg; with
$`C_s`$ = 0.002, $`K_d\rho_s C_s`$ = 1.06). The particulate part of the water entering the tanks in the two-way mode is
dropped on the field surface together with the suspended sediment, and only the dissolved part enters the pool. The
decrease in depth of the plots of B carries only the dissolved part.

```math
f_d = \frac{1}{1 + K_d\,\rho_s\,C_s} = 0.485437, \qquad
c_d = f_d\,c_{\mathrm{in}} = 0.970874\ \mathrm{mg/L}, \qquad
M_{\mathrm{dep}} = K_d\,\rho_s\,\bar c_t\,V_{\mathrm{sed}}
```

**Sediment and raindrop erosion.** The sediment fed in sed_tw, $`C_s Q_{\mathrm{in}} T = 0.002 \times 1.0 \times 7200 = 14.4`$ m³,
divides into suspended sediment and the rise of the bed × (1 − porosity λ = 0.4). The suspended sediment of the water
entering the tanks is deposited on the field surface of that cell (an original simplification). Rain on the paddy fields
falls into the ponded water of the tanks, and ponded water nearly stops erosion by raindrop splash[^bako2016], so the rate
of raindrop erosion is multiplied by 1 − a (removing it even when the tank is empty is an original simplification).

```math
\Delta z = -(1 - a)\,k\,R\,T \qquad (\text{wash: } k R T = 5.0\times10^{-4}\ \mathrm{m}, \quad \text{splash: } 4.5\times10^{-4}\ \mathrm{m})
```

**Catchment fraction.** The rain cR on the catchment area of a cell is distributed to the paddy fields of the 3 × 3 cells
N(m) centred on that cell (excluding cells outside the domain) in proportion to their area (an original simplification).
With only rain P in a closed box,

```math
\bar H_c = \frac{a + c}{a}\,P, \qquad S - \frac{V_t}{A_{\mathrm{dom}}} = (1 - a - c)\,P, \qquad
H_n = h_0 + P\left(1 + \sum_{m \in N(n),\ c_m > 0} \frac{c_m}{A_m}\right),\quad A_m = \sum_{k \in N(m)} a_k
```

hold. The surface water depth is $`(1 - a - c)P`$ over the whole cell in the one-way mode and $`(1 - a - c)P/(1 - a)`$ on
the non-paddy area only in the two-way mode. The class means of catch_sp are $`\bar H_1 = 0.01 + 1.243409\,P`$ and
$`\bar H_2 = 0.01 + 1.149274\,P`$.

| Symbol | Meaning | Unit |
|---|---|---|
| $`H_c`$, $`\bar H_c`$ | ponding depth of class c (from the field surface), its mean in the ledger | m |
| $`h_D`$, h | water depth downstream of the outlet, surface water depth | m |
| a, r, c, $`g_v`$ | paddy area fraction, adoption ratio, catchment fraction, void ratio | − |
| A, $`A_c`$, $`A_{\mathrm{dom}}`$ | representative plot area (for B, the plot area), cell area, domain area | m² |
| $`A_1`$, $`A_2`$, $`A_m`$ | paddy area of each class (m²); sum of the paddy area fractions of the 3 × 3 cells N(m) centred on cell m (−) | m², − |
| $`V_1`$, $`V_2`$, $`V_t`$ | storage of the tanks of each class, total storage of the tanks | m³ |
| $`V_{\mathrm{out}}`$, $`V_{\mathrm{rain}}`$, $`V_{\mathrm{perc}}`$ | cumulative outlet outflow, rain and decrease in depth in the ledger | m³ |
| $`H_0`$, $`h_0`$ | initial ponding depth, ponding depth before the run | m |
| R, p, P | rain intensity, decrease in depth, cumulative rain | m/s, m/s, m |
| Q, C, g | discharge of one outlet, discharge coefficient, gravitational acceleration | m³/s, −, m/s² |
| z, B, θ, d, b, e | height of the crest, apex or bottom, weir width, notch angle, hole diameter, width and height of the rectangle | m (θ in °) |
| $`h_{\mathrm{lev}}`$ | levee height (0.30 m) | m |
| S, v, f | water of the surface and the tanks (per cell area), volume of the surface water, non-paddy share | m, m, − |
| $`e_0`$, $`e_{\mathrm{eq}}`$, $`a_p`$ | initial water level outside the plot, levelled water level, plan fraction of a channel cell | m, m, − |
| $`c_t`$, $`c_{\mathrm{in}}`$, $`c_d`$ | tank concentration, concentration of the flood water, dissolved concentration | mg/L |
| $`v_s`$, $`T_{1/2}`$, M | settling velocity, half-life, mass of the substance | m/s, s, g |
| $`K_d`$, $`\rho_s`$, $`C_s`$, $`V_{\mathrm{sed}}`$ | partition coefficient, density of soil particles, volume concentration of suspended sediment, volume of suspended sediment deposited on the field surface | m³/kg, kg/m³, −, m³ |
| k (erosion), T | raindrop erosion coefficient (`wash_kr`, `spl_kr`), time of erosion (multiplied by morfac) | −, s |
| λ, $`h_s`$ | porosity of the bed, columnar volume of suspended sediment (`Hs`) | −, m |

## Pass criteria

`Run.sh` performs the following 13 items in order and stops with a non-zero exit if any one fails. $`t_k`$ is the time of a
record of the ledger (every 600 s) and $`t_e`$ the last record. When all pass, it prints `=== paddy verification PASS ===`.

**1. Agreement with the reference** (`../Scripts/Run_case.sh`, `Compare_ref.sh`). The numbers in `Log.txt` and `paddy.csv` of
`result/` are compared with the numbers at the same positions in the same files of `reference/`. All columns are compared,
including column 4 of `Log.txt` (Runge) and the budget residual `residual` of `paddy.csv`.
$`a`$ is the computed value, $`b`$ the reference value and $`\delta`$ the last printed digit of that number; with `ULP=0`
and `RTOL=0`, every number must agree in all digits.

```math
\mathrm{round}\!\left(\frac{\lvert a - b \rvert}{\delta}\right) \le 0
```

The contents of `paddy.csv` are also checked by items 2–12.

**2. Drainage of a single plot agrees with the exact and reference solutions** (`Check_paddy.py weir`, `open`, `sep`). The
mean ponding depth of class c is compared, over the records where the solution $`H_s(t_k)`$ exceeds $`H_{\min}`$, by the
relative difference measured from the bottom b (the check fails if there is no such record).

```math
\max_k \frac{\lvert \bar H_c(t_k) - H_s(t_k) \rvert}{H_s(t_k) - b} \le \varepsilon
```

| Configuration and series | Solution | $`H_{\min}`$ | b | ε |
|---|---|---|---|---|
| base class 1 (water-level board) | exact / reference of the explicit scheme | 0.03 m | 0.03 m | 2e-3 / 1e-9 |
| open class 1 (V-notch) | exact / reference | 0.01 m | 0 | 2e-3 / 1e-7 |
| open class 2 (circular hole) | reference (quadrature) | 0.01 m | 0 | 1e-6 |
| sep class 1 (rectangular hole) | reference | 0.04 m | 0.03 m | 1e-7 |
| sep class 2 (separated type) | reference | 0.035 m | 0.03 m | 1e-6 |
| b_drain, b_rw class 1 (item 7) | exact | 0.03 m | 0.03 m | 2e-3 |
| b_drain, b_rw class 2 (item 7) | RK4 (circular hole + overflow of the board crest 0.29 m) | 0.01 m | 0 | 2e-3 |
| tw_back (item 6) | reference of the two-way mode | 0.001 m | 0 | 1e-9 |

For sep class 2, the case also checks that the maximum exceeds 200 mm and the minimum falls below 200 mm (the run passes
both the interval with overflow of the outflow control plate and the interval with the hole only). For base, it checks
outflow = decrease of storage ($`\lvert V_{\mathrm{out}} - (H_0 A_1 - V_1) \rvert \le 10^{-9} H_0 A_1`$). The closure of the
ledger is checked for every configuration that has `paddy.csv` ($`R_k`$ is the residual column and $`V_1, V_2`$ the storage
of each class).

```math
\max_k \frac{\lvert R_k \rvert}{\max(V_1 + V_2,\ V_{\mathrm{rain}},\ V_{\mathrm{out}},\ 1\ \mathrm{m^3})} \le 10^{-9}
```

**3. Equilibrium under constant rain and overflow when full** (`steady`, `spill`). For steady, the case checks the
equilibrium of class 1, class 2 being full (`full2` = 1), and the rate of overflow $`\dot V`$ from the difference of the
last two records.

```math
\frac{\lvert \bar H_1(t_e) + R\,\Delta t - H^* \rvert}{H^* - z} \le 5\times10^{-6}, \qquad
\lvert \bar H_2(t_e) - (h_{\mathrm{lev}} - p\,\Delta t) \rvert \le 10^{-12}\ \mathrm{m}, \qquad
\frac{\lvert \dot V - \dot V_{\mathrm{spill}} \rvert}{\dot V_{\mathrm{spill}}} \le 10^{-6}
```

For spill, it checks $`\max \bar H_2 \le h_{\mathrm{lev}} + 10^{-12}`$ m, at least three full records by 6 h, a rate of
overflow in the last two of them that agrees with the same formula (p = 0) to relative $`10^{-6}`$, and at the end fields
that are not full with $`\bar H_2 < h_{\mathrm{lev}}`$.

**4. Water conservation in a closed domain and defaults** (`mix`, `dflt`). For mix, the paddy areas of the classes are
1960 and 2120 m² ($`\pm10^{-9}`$), and S is compared at 10 or more times with S of the same run without paddy fields
($`S^0`$).

```math
\max_k \left\lvert \left[S(t_k) - S(0)\right] + \frac{V_{\mathrm{perc}}(t_k)}{A_{\mathrm{dom}}} - \left[S^0(t_k) - S^0(0)\right] \right\rvert \le 10^{-12}\ \mathrm{m}
```

For dflt, the 10 lines of defaults are shown in `Screen_dflt.log` while the default of the absent class 2 is not shown, and
`paddy.csv` and `Log.txt` of dflt_explicit are byte-identical to those of dflt (`cmp`).

**5. The paddy part is removed from raindrop erosion** (`wash`, `splash`). The difference between the single-precision
ground elevations `Z0000.bil` and `Z0001.bil` is checked on all cells.

```math
\max_{a < 1} \frac{\lvert \Delta z + (1 - a)\,k R T \rvert}{k R T} \le 10^{-6}, \qquad \max_{a = 1} \lvert \Delta z \rvert \le 10^{-12}\,k R T
```

**6. Two-way** (`tw_back`, `tw_fill`, `tw_flood`, `tw_drain`). For tw_back: the comparison with the reference solution in
the table of item 2, conservation of S, $`\lvert \bar H(t_e) - 0.06 \rvert \le 10^{-6}`$ m, and inflow through the
outlets > 0. For tw_fill: ponding depth = levee height ($`\pm10^{-12}`$ m), inflow over the levees = 1296 m³ (relative
$`10^{-9}`$), exchange through the outlets = 0, surface water depth = 0.338 m on all cells ($`\pm10^{-6}`$ m; single
precision), and S = 0.338 m ($`\pm10^{-12}`$ m). For tw_flood: the balance, inflow through the outlets and over the
levees > 0, share of full fields > 0.999 at the end, and overflow = 0.

```math
\max_k \frac{\lvert S(t_k) - S(0) \rvert}{S(0)} \le 10^{-12}, \qquad
\left\lvert S(t_e) - S(0) + \frac{V_{\mathrm{perc}}}{A_{\mathrm{dom}}} - 0.9\ \mathrm{m} \right\rvert \le 10^{-9} \times 0.9\ \mathrm{m}
```

tw_drain is not compared with a solution; the case checks $`\bar H_c \le h_{\mathrm{lev}}`$ (+$`10^{-12}`$ m) on all
records, a steady fall (rises up to $`10^{-12}`$ m), $`\bar H_1 < 0.15`$ m and $`\bar H_1 < \bar H_2 < 0.30`$ m after 12 h,
and inflow through the outlets and over the levees = 0.

**7. Representation B** (`b_drain`, `b_rw`, `b_tight`, `b_over`, `b_back`, `b_ext`, `b_bank`, `b_chain`, `b_rwc`). For
b_drain and b_rw: plot area 3000 m², the comparison in the table of item 2, outlet outflow = water drained from the plots
(relative $`10^{-9}`$), overflow and inflow = 0, and for b_rw also a maximum depth > 0 of the channel cells in front of
the outlets. For b_tight: change of depth − rain on all cells, the initial depths of the pools and the two diagonal cells
(0.2, 0, 0.2, 0.05 m), outflow and inflow = 0. For b_over: the balance of the closed domain, maximum depth > 0.30 m,
overflow > 0, $`0.2995 < \bar H(t_e) < 0.302`$ m, other flows = 0. For b_back and b_ext: conservation of S (the same
formula as item 6), the levels $`\eta_n`$ of all cells evening out, the level from volume conservation, gain of the plot
water = net inflow (relative $`10^{-9}`$), inflow through the outlets > 0, and inflow over the levees > 0 in b_ext and 0 in
b_back.

```math
\max_n \lvert \Delta h_n - P \rvert \le 10^{-6}\ \mathrm{m}, \qquad
\left\lvert S(t_k) - S(0) + \frac{V_{\mathrm{perc}}}{A_{\mathrm{dom}}} - P \right\rvert \le 10^{-12}\ \mathrm{m}, \qquad
\max_n \lvert \eta_n - e_{\mathrm{eq}} \rvert \le 2\times10^{-3}\ \mathrm{m}, \qquad
\lvert e_{\mathrm{eq}} - (0.75\,e_0 + 0.0125) \rvert \le 10^{-4}\ \mathrm{m}
```

For b_bank: $`\lvert h - 0.05 \rvert \le 10^{-6}`$ m on the plot cells, conservation of S, and no flow into or out of the
plot. For b_chain: $`\lvert \bar H_A - 0.125 \rvert, \lvert \bar H_B - 0.125 \rvert \le 10^{-3}`$ m, outflow of A = inflow
of B and loss of A = gain of B (relative $`10^{-9}`$), the water that went back and forth through the outlet
$`V_{\mathrm{out}} - \Delta V_A`$ between $`-10^{-9}\Delta V_A`$ and $`10^{-3}\Delta V_A`$, overflow = 0, and conservation of
S. For b_rwc: the volume every hour from 0 to 6 h (the formula below); at 6 h, a minimum depth of the channel cells > 0.1 m
together with a volume counted over all cells > 1.05 × 1500 m³ (a situation where the plan fraction matters);
conservation of S; and water drained from the plots > 150 m³.

```math
\max_t \left\lvert \sum_n h_n\,a_{p,n}\,\Delta x^2 - 1500\ \mathrm{m^3} \right\rvert \le 10^{-5} \times 1500\ \mathrm{m^3}
```

**8. Water quality** (`wq_a`, `wq_rain` (catch_wq too), `wq_tw`, `wq_b`, `wq_vs`). The mass balance of `wq.csv` requires
that M, the storage (surface $`M_s`$ and tanks $`M_t`$) plus the cumulative outputs minus the cumulative inputs, stays at
the initial mass $`M_0`$; it is checked for every water-quality configuration ($`M_0`$ is 20000 g for wq_a, 7000 g for
wq_b, 12000 g for wq_vs, the initial surface mass for wq_tw, and 0 otherwise).

```math
\max_k \frac{\lvert M(t_k) - M_0 \rvert}{\max\!\left(\lvert M_0 \rvert,\ \max_k \sum \mathrm{in}\right)} \le 10^{-6}, \qquad M = M_s + M_t + \sum \mathrm{out} - \sum \mathrm{in}
```

For wq_a, first-order decay is checked on all records (the left formula below), together with outflow from the open
edges, substance taken out by the decrease in depth and decay > 0. For wq_vs: the ponding depth does not change (relative
$`10^{-12}`$), the solution of the discrete formula for each class, the difference δ from the continuous solution at 24 h
agrees with the prediction, surface mass = 0, and settled amount > 0.

```math
\max_k \frac{\lvert c_1 - 10\cdot 2^{-t_k/6\,\mathrm{h}} \rvert}{10\cdot 2^{-t_k/6\,\mathrm{h}}} \le 10^{-9}, \qquad
\max_k \frac{\lvert c_c - 10\,(1 - x_c)^{t_k/\Delta t} \rvert}{10\,(1 - x_c)^{t_k/\Delta t}} \le 10^{-10}, \qquad
\frac{\lvert \delta_c - v_s^2 t_e \Delta t/(2h_c^2) \rvert}{v_s^2 t_e \Delta t/(2h_c^2)} \le 10^{-2}
```

For wq_rain and catch_wq: the concentrations of both classes do not fall (falls up to $`10^{-12}`$), the maximum
≤ 2 × (1 + 10⁻³) mg/L, and $`\lvert c_1 - 2 \rvert \le 2\times10^{-3}`$ mg/L for class 1 at 48 h. For wq_tw: inflow
through the outlets > 0 and $`\lvert c_1 - c_0 \rvert \le 10^{-6} c_0`$ ($`c_0`$ is the theoretical initial surface
concentration). For wq_b: 2 − 10⁻⁹ ≤ $`c_1`$ ≤ 10 + 10⁻⁹ mg/L on all records.

**9. Sediment** (`sed_tw`, `b_sed`, `b_taueff`, `b_bmix`). For sed_tw, conservation of solids is checked from the single-precision `Z` and `Hs`;
the rise on cells without paddy fields is at most $`10^{-5}`$ m (settling only), every paddy cell rises by more than
$`10^{-4}`$ m, and the deposit on the paddy cells is at least $`1 - 10^{-6}`$ times sed in `paddy.csv` and at most sed plus
an upper bound for settling (twice the largest rise on cells without paddy fields × area of the paddy cells × (1 − λ), plus
$`10^{-6}`$ sed). For b_sed: bed load acts inside the plot ($`\sum \lvert \Delta z \rvert > 10^{-3}`$ m) and the total bed
change of the plot is 0 ($`\lvert \sum \Delta z \rvert \le 10^{-6} \sum \lvert \Delta z \rvert + 10^{-9}`$ m). The same check
applies to b_taueff and b_bmix (the bed load with the effective shear and of mixed grain sizes does not cross the levees
either).

```math
\frac{\left\lvert \sum_n h_{s,n} A_c + (1 - \lambda) \sum_n \Delta z_n A_c - 14.4\ \mathrm{m^3} \right\rvert}{14.4\ \mathrm{m^3}} \le 10^{-6}, \qquad
\left\lvert \sum_{n \in \mathrm{plot}} \Delta z_n \right\rvert \le 10^{-6} \sum_{n \in \mathrm{plot}} \lvert \Delta z_n \rvert + 10^{-9}\ \mathrm{m}
```

**10. Two-phase partitioning** (`wq_kd`, `wq_bkd`). Both are compared with the run without `wq_kd`: the columns of
`paddy.csv` other than the concentrations agree (water and suspended sediment do not depend on the partitioning), and the
mass balance of both runs holds (item 8). For wq_kd: the ratio for the substance dropped on the field surface ($`\bar c_t`$
is the storage-weighted mean of the tank concentration) and the ratio of the tank concentrations; `settle_g` is at least
$`1 - 10^{-6}`$ times the substance dropped on the field surface and differs from it by less than $`10^{-3}`$ times it,
and `settle_g` = 0 in the run without `wq_kd`. For wq_bkd: in 3 or more intervals after the plot is full (`full1` = 1 at the
start of the interval), the ratio of substance to water taken out by the decrease in depth ($`\Delta M_{\mathrm{perc}}`$
and $`\Delta V_{\mathrm{perc}}`$ are the substance and water taken out by the decrease in depth in the interval, and off is
the run without `wq_kd`), and a cumulative ratio larger than $`f_d`$ and smaller than 0.6.

```math
\max_k \left\lvert \frac{M_{\mathrm{dep}}}{K_d \rho_s \bar c_t V_{\mathrm{sed}}} - 1 \right\rvert \le 10^{-4}, \qquad
\max_k \left\lvert \frac{c_t}{c_t^{\mathrm{off}} f_d} - 1 \right\rvert \le 10^{-3}, \qquad
\max_{\mathrm{full}} \left\lvert \frac{\Delta M_{\mathrm{perc}}}{c_d\,\Delta V_{\mathrm{perc}}} - 1 \right\rvert \le 10^{-3}, \qquad
\max_{\mathrm{full}} \left\lvert \frac{\Delta M_{\mathrm{perc}}}{f_d\,\Delta M_{\mathrm{perc}}^{\mathrm{off}}} - 1 \right\rvert \le 10^{-3}
```

**11. Catchment fraction** (`catch`, `catch_tw`, `catch_zero`, `catch_sp`, `catch_sp_tw`). For catch: on all records, the
mean ponding depth of each class, rain = aPA and catch = cPA to relative $`10^{-9}`$, and outlet flow, overflow and
inflow = 0; at the end, the surface water and S to $`10^{-12}`$ m and the single-precision surface water depth on all cells to
$`10^{-7}`$ m. For catch_sp: the mean ponding depth of each class, the concentration $`2\,(\bar H_c - h_0)/\bar H_c`$, rain
and catch to relative $`10^{-9}`$, the depth of each cell in the single-precision `Hpn` and `Hpd` to relative
$`2\times10^{-7}`$, and the surface water and S (rain + ponding before the run) to $`10^{-12}`$ m. For catch_zero:
`Log.txt`, `H9998.txt`, `Hpn9998.txt` and `Hpd9998.txt` of the run given a catchment fraction map of 0 are byte-identical to
those of the run without it, and `paddy.csv` agrees except for the added catch column (all 0).

```math
\max_k \frac{\lvert \bar H_c - (a + c)P/a \rvert}{(a + c)P/a} \le 10^{-9}, \qquad
\left\lvert S - \frac{V_t}{A_{\mathrm{dom}}} - (1 - a - c)P \right\rvert \le 10^{-12}\ \mathrm{m}, \qquad
\max_n \frac{\lvert H_n - H_n^{\mathrm{exact}} \rvert}{H_n^{\mathrm{exact}}} \le 2\times10^{-7}
```

**12. Save → restart** (`restart`, `restart_b`, `restart_wq`, `restart_sed`). The run saved at 6 h (1 h for sed) and
restarted is compared with the continuous run: the last outputs (`H9998.txt`; for A also `Hpn9998.txt` and `Hpd9998.txt`;
for water quality `C9998.txt`; for sediment also `Z9998.bil` and `Hs9998.bil`) are byte-identical and the last line of
`Log.txt` agrees. The five pairs are tw_drain, rs (steady), b_back, wq_a (also the tank concentrations at the end) and sed.

**13. Stops** (expect_stop in `Run.sh`). For 33 wrong inputs and combinations, `encflow` ends with a non-zero exit and the
screen output contains the fixed message (written in `Run.sh`).

## Results

![Results: drainage of a single plot, relative differences, equilibrium and overflow, two-way, levels of representation B, water quality](figs/result.webp)

**Figure 2** (a) Drainage of a single plot. Dots are the model, solid lines the exact solutions and dashed lines the
reference solutions. (b) The relative differences of (a) (the formula of item 2) and the difference of the circular hole of
representation B from RK4. Dashed lines are the tolerances. The dips in the lines of the circular hole and the separated
type are where the difference changes sign. (c) Constant rain. Class 1 approaches $`H^*`$ (solid line), while class 2 of
steady and spill become full at the levee height (dashed line). (d) Two-way. The reference solution of tw_back (dashed)
and the equilibrium 0.06 m (solid), and the two classes of tw_drain. (e) Levels of representation B. Dashed lines are the
levels set by volume conservation. (f) Tank concentrations. Solid lines are the exact solutions (the discrete formula for
wq_vs) and the dashed line is the rain concentration.

![Check values: ratio of each value to its tolerance](figs/result_checks.webp)

**Figure 3** The check values of `Check_paddy.py` divided by their tolerances (log scale). The grey band is the passing
range, and open markers are items whose value is 0 or below $`10^{-8}`$. * marks values that the check does not print;
`Fig.py` computed them from the result files with the same formulas as the check.

| Item | Check value | Tolerance |
|---|---|---|
| 1. reference (Log.txt, paddy.csv) | all numbers agree (identical) | ULP = 0 |
| 2. water-level board vs exact / reference | 9.17e-5 / 9.87e-16 | 2e-3 / 1e-9 |
| 2. V-notch vs exact / reference | 1.25e-4 / 6.97e-16 | 2e-3 / 1e-7 |
| 2. circular hole, rectangular hole, separated type vs reference | 1.12e-8, 1.23e-15, 3.19e-8 | 1e-6, 1e-7, 1e-6 |
| 2. closure of the ledger (largest over all configurations; steady) | 2.41e-12 | 1e-9 |
| 3. H* of steady | 7.6e-7 (H* = 0.128778 m) | 5e-6 |
| 3. full and rate of overflow of steady / rate of overflow of spill | 5.6e-17 m*, 6.7e-11* / 1.3e-11* | 1e-12 m, 1e-6 / 1e-6 |
| 4. water conservation of mix (25 times) | 6.7e-15 m | 1e-12 m |
| 4. dflt | 10 lines shown, byte-identical to the explicit configuration | identical |
| 5. lowering of the ground in wash / splash | 4.7e-8 / 2.7e-8 (for erosion depths of 5.0e-4 / 4.5e-4 m) | 1e-6 |
| 6. tw_back vs reference, equilibrium | 4.49e-16, 0.060000 m | 1e-9, ± 1e-6 m |
| 6. inflow and surface water depth of tw_fill | 1296.000 m³ (difference 0*), 0.338 m (difference 4.8e-10 m*) | 1e-9, 1e-6 m |
| 6. water balance of tw_flood | 2.3e-14 m | 9e-10 m |
| 6. ponding depth of tw_drain after 12 h | normal 60.3 mm, paddy-field dam 262.1 mm | normal < 150 mm, normal < paddy-field dam < 300 mm |
| 7. b_drain, b_rw water-level board vs exact / circular hole vs RK4 | 8.65e-4 / 2.03e-7 | 2e-3 / 2e-3 |
| 7. change of depth − rain in b_tight | 7.3e-9 m | 1e-6 m |
| 7. water conservation of b_over | 2.7e-14 m | 1e-12 m |
| 7. level difference of b_back / b_ext | 2.4e-8 / 5.4e-7 m (0.16250 / 0.31250 m) | 2e-3 m |
| 7. plot depth − 0.05 m in b_bank | 7.5e-10 m | 1e-6 m |
| 7. depths and back-and-forth / loss of A in b_chain | 0.12500, 0.12500 m, 3.3e-6* | ± 1e-3 m, 1e-3 |
| 7. volume − 1500 m³ in b_rwc | 1.6e-6 m³ (1891.3 m³ at 6 h when counted over all cells) | 1.5e-2 m³ |
| 8. concentration of wq_a vs first-order decay | 4.4e-13 | 1e-9 |
| 8. class 1 at 48 h − 2 mg/L in wq_rain, catch_wq | 2.8e-4 mg/L* (1.999719, 2.000155 mg/L) | 2e-3 mg/L |
| 8. tank − initial surface concentration in wq_tw | 8.5e-16* (12.5 mg/L) | 1e-6 |
| 8. wq_vs vs discrete formula (class 1 / 2) | 1.5e-12 / 7.7e-13 | 1e-10 |
| 8. difference of wq_vs from the continuous solution vs prediction | 2.894e-6, 7.234e-7 (difference from the prediction 6.3e-6*, 3.5e-6*) | 1e-2 |
| 8. balance of wq.csv (largest over all configurations; catch_wq) | 5.5e-8 | 1e-6 |
| 9. conservation of solids in sed_tw | 8.0e-10* (14.400000012 m³) | 1e-6 |
| 9. total bed change of the plot in b_sed | 9.1e-12 m (movement inside the plot 3.18e-2 m) | 3.3e-8 m |
| 9. total bed change of the plot in b_taueff | 4.5e-12 m (movement inside the plot 2.66e-3 m) | 3.7e-9 m |
| 9. total bed change of the plot in b_bmix | 8.4e-11 m (movement inside the plot 2.49e-2 m) | 2.6e-8 m |
| 10. substance dropped on the field surface / ratio of concentrations in wq_kd | 1.5e-6 / 3.1e-4 | 1e-4 / 1e-3 |
| 10. substance / water vs $`c_d`$, ratio vs $`f_d`$ in wq_bkd | 2.6e-4, 2.6e-4 (5 intervals) | 1e-3 |
| 11. ponding depth, rain and catch of catch, catch_tw | 9.3e-14 | 1e-9 |
| 11. surface water, S / surface water depth of catch | 1.4e-15 m*, 0* / 3.8e-10, 7.6e-10 m* | 1e-12 m / 1e-7 m |
| 11. mean / depth of each cell in catch_sp, catch_sp_tw | 8.8e-14 / 5.4e-8 | 1e-9 / 2e-7 |
| 11. catch_zero (2 pairs) | 4 files and paddy.csv (except the catch column) byte-identical | identical |
| 12. save → restart (5 pairs) | all files and the last line of Log identical | identical |
| 13. stops (33 runs) | all stop with the fixed message | stop |

- The difference from the exact solutions is the error of the time step of the explicit scheme (dt = 2 s). The model
  agrees with the reference solutions of the same explicit scheme to the order of 10⁻¹⁵, so the whole difference comes from
  the time discretisation. The model of the water-level board is 1.3×10⁻⁶–6.7×10⁻⁶ m lower than the exact solution (it
  drains slightly faster), and the ponding depth after 12 h is 58.2 mm. The difference 1.1×10⁻⁸ of the circular hole from
  the reference solution is the difference between the table and expansion of the model and the direct quadrature of the
  check.
- The water-level board of representation B has a systematic difference: the mean depth is 6.6×10⁻⁶–3.3×10⁻⁵ m higher than
  the exact solution (it drains more slowly), 43 % of the tolerance. developer.md §127.8 attributes it to the drawdown of
  the water surface where the flow gathers to the outlet cell (the sign of the difference agrees with this). The output
  depth maps are at the 0.1 mm digit, so this case does not isolate the cause. The difference of the circular hole of
  representation B from RK4 is 2.0×10⁻⁷; the tolerance 2×10⁻³ is shared with the water-level board, so the check is loose
  for this series.
- The difference 7.6×10⁻⁷ of H* in steady (15 % of the tolerance) is the relaxation that remains after 48 h (developer.md
  §127.3). The fixed point of the explicit scheme is exactly H*, so it is not a time-step error.
- The differences of the checks that read single-precision binaries (erosion, b_tight, the surface water depth of tw_fill,
  the surface water depth of catch, the depth of each cell of catch_sp, the solids of sed_tw) are all at most the relative
  rounding of single precision, 6×10⁻⁸. The depth of each cell of catch_sp (5.4×10⁻⁸, 27 % of the tolerance) is a check
  close to the size of that rounding. The difference of the balance of wq.csv (at most 5.5×10⁻⁸) is the size of the 8
  significant digits of wq.csv.
- The difference 3.1×10⁻⁴ of the ratio of the tank concentrations in two-phase partitioning (31 % of the tolerance) is at
  the first record (10 min); from 30 min it is 3.2×10⁻⁵ or less. In the run without `wq_kd` the tank concentration agrees
  with the 2 mg/L of the flood water within relative 10⁻¹² at every record, and the surface concentration is 2.0000 mg/L in
  every cell at 2 h, so the difference lies in the run with `wq_kd`. The comments in `Check_paddy.py` attribute it to the
  suspended sediment concentration on the surface departing slightly from the $`C_s`$ of the flood water from place to
  place, which changes the dissolved fraction. The decrease in depth of B is compared only over the intervals after the
  plot is full. After the plot is full, the substance per water of the decrease in depth is relative 1.8×10⁻⁴ to 2.6×10⁻⁴
  above $`c_d`$ (in the run without `wq_kd` it is within relative 3×10⁻⁷ of the 2 mg/L of the flood water), which looks like
  the same small shift of the dissolved fraction as in the tanks. Thin water at the wetting front (`dd` or less) holds no
  suspended sediment and its substance leaves as dissolved, so the cumulative ratio is 0.496738, larger than
  $`f_d`$ = 0.485437.
- Class 1 of catch_wq is 2.000155 mg/L at 48 h, slightly above the rain concentration of 2 mg/L (relative 7.8×10⁻⁵). It is
  within the upper bound 2 × (1 + 10⁻³) of the check. It looks like the splitting error in time described in the limits of
  the combination with water quality in the user guide (the substance of the rain on the paddy fields enters the tanks
  after the water of that step has moved), but this case does not isolate the cause.
- tw_drain and wq_b are qualitative checks without a solution (upper bound, monotonicity and order of the classes; range of
  concentrations and balance). The ponding depths of tw_drain after 12 h are 60.3 mm with normal outlets and 262.1 mm with
  paddy-field dams.
- In the balances of the closed domains of representation B, 281.25 m³ enters through the outlet in b_back (2.5×10⁻⁴ m³
  leaves), and 22.53 m³ through the outlet and 661.29 m³ over the levees in b_ext (27.6 m³ leaves). The plots of b_rwc drain 477.9 m³ into the channel, and 0.9 m³
  flows back after the channel level rises above the field surface.

## Limitations

- The surface water depth of the device-law configurations is at most 1.6 cm, so the outlets are not submerged. The
  accuracy of the submerged formulas themselves (the weir's $`h_2/h_1 \ge 2/3`$, the ratio S(ρ) of the notch, the submerged
  formula of the hole) is not compared with solutions. Situations strongly coupled with the shallow water flow (deep
  surface water, with the outlets of many cells submerged or stopped) are checked only for water conservation, in mix and
  in the two-way mode.
- The size of the effect in real basins and drainage districts is not checked. The examples
  [examples/paddy_dam](../../../examples/paddy_dam/en/README.md) (a low-lying drainage district; comparison of
  representations A and B) and [examples/paddy_basin](../../../examples/paddy_basin/en/README.md) (a sloping basin;
  comparison with the estimation formula of the guide) use synthetic terrain.
- Some stops are not checked by `Run.sh`: B combined with evapotranspiration (`fn_evap`) or groundwater (`fn_gwflow`), an
  outlet pointing to a diagonal edge of zero width (`p_diagratio = 0`), and combination with the two-layer fresh and salt
  water, nesting or the STG grid, among others (the messages exist in the model).
- Water quality: the concentrations of A and B for the same district are not compared (the example paddy_dam compares
  them). The tanks of A are fully mixed and do not represent exchange of the substance with the soil of the field surface
  or the rice.
- Sediment: deposit in the tanks while entrainment and settling of suspended sediment act (the check stops entrainment),
  and hillslope creep, slope failure and the levees are not checked. All suspended sediment entering a tank is deposited in
  place, and the bed of the cell rises over the whole cell.
- Catchment fraction: the rain of the catchment while outlet flow, backflow or inflow over the levees take place is not
  checked (the check is a closed box with rain only; the closure of the ledger is confirmed in the example paddy_dam).
- Inflow over the levees in the two-way mode is instantaneous and has no overflow length. tw_fill only checks the
  agreement of this treatment; the accuracy for shallow overflow lasting long is not checked.
- What the model does not represent (breaching and leakage of levees, clogging of the control plates, variation between
  plots, evapotranspiration from the tanks, recharge of groundwater by the decrease in depth) is listed under scope and
  restrictions in the [user guide](../../../docs/en/users_guide/paddy.md).

## How to run

```
make
./Run.sh            # serial (89 runs, of which 33 check stops, plus the checks in about 9 minutes or less). Compares Log.txt and paddy.csv with the reference (ULP = 0) and checks items 2–13
./Run_MPI.sh 2      # MPI (N ranks; there are 8 rows, so N ≤ 4)
python3 Fig.py      # draws Figures 1–3 in figs/ (the English version with python3 Fig.py en, in en/figs/)
```

The reference is regenerated with `./Run.sh -u` only after a human has checked the results (absolute rule 1 of CLAUDE.md).
The per-push CI (`ci.yml`) does not run this case because of its run time; the nightly CI (`nightly.yml`) runs it serially
(`Run.sh`), with MPI on 1, 2 and 4 ranks (`Run_MPI.sh`), and with a `-fcheck=all` build (bit identity between the debug
serial run and MPI on 2 ranks) (developer.md §127.16).

`Run_MPI.sh N` compares `Log.txt` and `paddy.csv` with the serial reference at ULP = 0, and compares the following outputs
byte by byte with a 1-rank run of the same binary: `paddy.csv` of base; `paddy.csv`, `Log.txt` and ponding depths of mix;
ground elevation, `paddy.csv` and `Log.txt` of wash and splash; `paddy.csv`, `Log.txt` and depths of the two-way runs (tw_back,
tw_flood, tw_drain), the 9 configurations of B and the 5 configurations of the catchment fraction (plus ponding depths for
the two-way runs, and ponding depths and `wq.csv` for catch_sp and catch_sp_tw); `paddy.csv`, `Log.txt` and `wq.csv` of
water quality (wq_a, wq_tw, wq_b, wq_vs) and two-phase partitioning; `paddy.csv`, `Log.txt` and ground elevation of
sediment; and `paddy.dat` of save → restart and `paddy.csv` and `Log.txt` after the restart. It also runs the checks of
items 2–12 except open, sep, steady, spill, dflt, tw_fill, wq_rain (catch_wq is run), catch_zero and save → restart of the
two-way mode, B and sediment, and 6 stops (rw, overgv, catch_nopd, catch_gv, b_ring, b_up; all ranks must stop together).

| File | Contents |
|---|---|
| `param.txt`, `param_<configuration>.txt` | parameters of each configuration (33 files; the other 21 runs are made by `Run.sh` with sed) |
| `data_paddy/` | maps of the area fraction, adoption ratio, void ratio and catchment fraction, and maps for the checks of stops. The `b_*.txt` files are made by `make_plots.py` |
| `Run.sh`, `Run_MPI.sh` | runs, comparison with the reference (item 1) and items 2–13 |
| `Check_paddy.py` | items 2–12 (Python standard library only) |
| `make_plots.py` | makes the inputs of representation B (Python standard library only) |
| `reference/` | `Log.txt` and `paddy.csv` to compare with, the `param.txt` of that run, and the record of the build environment `env/` (not compared) |
| `Fig.py` | Figures 1–3 (Figure 3 collects the values by running the functions of `Check_paddy.py`) |
| `result/`, `result_<configuration>/` | results (`Log.txt`, the ledger `paddy.csv`, `wq.csv` of water quality, depths, ponding depths and ground elevation) |
| `Screen_<configuration>.log` | screen output of each configuration (read by items 4 and 13) |

## Related documents

- [Paddy-field storage and paddy-field dams](../../../docs/en/users_guide/paddy.md) — how it works, device laws, the
  two-way mode, resolved plots, combination with water quality and sediment, scope and the basis of the defaults
- [Water quality](../../../docs/en/users_guide/wq.md), [sediment and landform change](../../../docs/en/users_guide/geomorph.md), [hydraulics of structures and boundaries](../../../docs/en/users_guide/hydraulics.md)
- developer.md §127.3 (verification), §127.5 (raindrop erosion), §127.6 (two-way), §127.8 (resolved plots), §127.10 (water
  quality), §127.11 (sediment), §127.13 and §127.15 (catchment fraction), §127.16 and §127.22 (nightly regression), §127.17
  (stops with mixed grain sizes), §170.5 (resolved plots with the effective shear and the bed load of mixed grain sizes), §127.18–§127.20 (settling and two-phase partitioning), §127.23 (outlets pointing to
  channel cells with a width)
- [examples/paddy_dam](../../../examples/paddy_dam/en/README.md), [examples/paddy_basin](../../../examples/paddy_basin/en/README.md) — examples

## References

[^maff2026]: Ministry of Agriculture, Forestry and Fisheries (MAFF), Rural Development Bureau (2026): Guide to "paddy-field dams" (revised edition) and its reference material (description of the simple paddy runoff calculation program). https://www.maff.go.jp/j/nousin/mizu/kurasi_agwater/attach/pdf/ryuuiki_tisui-207.pdf (first edition April 2022). In Japanese.
[^yoshikawa2010]: Yoshikawa, Koide and Misawa (2010): Transactions of the Japanese Society of Irrigation, Drainage and Rural Engineering, 78(4), 273–279. doi:10.11408/jsidre.78.273 (in Japanese)
[^miyazu2012]: Miyazu et al. (2012): Transactions of the Japanese Society of Irrigation, Drainage and Rural Engineering, 80(6), 479–488. doi:10.11408/jsidre.80.479 (in Japanese)
[^nihei2024]: Nihei et al. (2024): *Water*, 16(2), 255. doi:10.3390/w16020255
[^bako2016]: Nouhou Bako et al. (2016): *Earth Surface Processes and Landforms*, 41, 1199–1210. doi:10.1002/esp.3894 (water depth and the transport of soil by raindrop splash)
