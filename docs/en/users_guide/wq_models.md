# Water-quality models (supplement to the water-quality chapter)

> English mirror of docs/users_guide/wq_models.md. The Japanese file is the master copy.

[Back to the water-quality chapter](wq.md) | [Back to the user's guide index](../users_guide.md) | [Primer on the advection-dispersion equation](advection_dispersion.md)

This page gives the equations and the sources of the representative values
for the processes of the [water-quality chapter](wq.md): transport,
sources, first-order decay, settling, Kd two-phase partitioning,
infiltration and transport through groundwater, surface buildup and
washoff, reservoirs, sewer surcharge, horizontal mixing, and concentration
by evaporation with precipitation and dissolution. The implementation is in
`src/m_wq.f90` (sources, vertical exchange, ledger), with the transport in
`src/m_swflow_enc_scalar.f90` (`advect_scalar`) and `src/m_gwflow_lateral.f90`
(accompanying transport underground); the design history is in
developer.md §30, §145, §206, §243 and docs/wq_metal_plan.md.

**Contents**

1. [State variables and transport](#1-state-variables-and-transport)
2. [First-order decay](#2-first-order-decay)
3. [Settling](#3-settling)
4. [Infiltration and transport through groundwater](#4-infiltration-and-transport-through-groundwater)
5. [Surface buildup and washoff](#5-surface-buildup-and-washoff)
6. [Reservoirs, ponds, sewer surcharge, structures and withdrawals](#6-reservoirs-ponds-sewer-surcharge-structures-and-withdrawals)
7. [Horizontal mixing](#7-horizontal-mixing)
8. [Concentration by evaporation, precipitation and dissolution](#8-concentration-by-evaporation-precipitation-and-dissolution)
9. [Parameters and the basis of their defaults](#9-parameters-and-the-basis-of-their-defaults)
10. [Verification cases](#10-verification-cases)
11. [Changes that altered results (for comparing with earlier versions)](#11-changes-that-altered-results-for-comparing-with-earlier-versions)

## 1. State variables and transport

### 1.1 Column mass and transport

The substance in the surface water is a **column mass** $`c_q`$ (g/m²; mass
in the cell = $`c_q\,g_v\,w\,A`$) and the concentration is $`C = c_q/v_h`$
(mg/L = g/m³; $`v_h`$ is the rectangular-equivalent depth that accounts for
the cross-section shape σ). The horizontal transport uses the same
conservative kernel as suspended sediment, upwind with the same edge
fluxes as the water inside the shallow water step
([ENC grid](encgrid.md) §3): a uniform concentration stays uniform and the
mass is conserved to machine precision. A groundwater mass pool $`c_g`$
(geometric-area basis), a surface buildup pool $`B`$ (g/m²), reservoir
pools, retention-pond pools and the pools of the paddy-field tanks
exchange with the surface water. All sources (point g/s, areal and
distributed kg/ha/day, rain concentration mg/L, boundary inflow
concentration) are additive and can be superposed.

### 1.2 Numerical diffusion

With first-order upwind transport
(`f_scalar_scheme = 1`) the numerical diffusion is large: longitudinally
$`D \approx u\,\Delta x\,(1 - Cr)/2`$
(with the shallow-water dt, Cr = uΔt/Δx is 0.1–0.2, so 0.8–0.9 times
$`u\Delta x/2`$: 4–4.5 m²/s for u = 1 m/s and Δx = 10 m), and laterally, even
without any lateral flow, $`D_y \approx 0.29\,u\,\Delta y`$ from the diagonal
shares of the eight-direction links (measured in
[test/tracer](../../../test/tracer/en/README.md): 1.03–1.07 times the theory
longitudinally, 0.89 times at the one time when part of the front had left
through the outlet, and 0.93 times laterally).
The default `f_scalar_scheme = 3` (link-wise MUSCL; [Advection](advection.md)
§7) reduces this to 1/5–1/14 longitudinally and 1/14 laterally; where the
arrival time or the peak of a concentration front still matters, refine the
grid. The peak of a substance that entered a river in a short time is an exception:
a finer grid can move it away from the measurements (§7.4).
Integrated quantities are unaffected. How this compares with the
guide values of the horizontal mixing coefficient is shown in
[Figure 2 of the chapter](wq.md#horizontal-mixing-wq_diff).

The lateral values up to here are for a substance carried with the discharge of
the water computation as it is (`f_scalar_flux = 0` in `&list_enc`). The default
computation rearranges the discharge that carries the substance into the links
along the flow and reduces the lateral numerical diffusion further. In flows
along a grid axis or at 45° it becomes zero, and the mixing given across the
flow (`wq_disp_t`) appears in the result as it is; if none is given, the
substance hardly spreads sideways. In flows near 45° the longitudinal numerical
diffusion increases
([§3.5 of the page on numerical diffusion](diagonal_diffusion.md#scalar-flux)).

### 1.3 Boundaries with the outside (sea cells, open edges, water-level cells)

The sea cells of the sea mask (fn_sw) hold no mass (a sea area with the
initial concentration is zeroed and no load is put into sea cells; a point
or area source whose cells include a sea cell stops the run at
initialization) and the inflow from the sea onto land is
clean water by default (with `wq_sea_conc`, the concentration of faces whose
donor is a sea cell is set to that value; first-order upwind; the amount that
entered is the `in_sea_g` column of the ledger). Sea cells are not receivers of the transport, so mass that
flows into a sea cell leaves the system as it is. The transport kernel counts
the outflow to sea cells and the exchange through open edges face by face,
with the same flux times donor concentration that updates the concentration,
and adds them to the `out_sea_g`, `out_edge_g` and `in_edge_g` columns of the
ledger (so the ledger closes; the salt layer of the fresh-salt two-layer model
and mixed-grain suspended sediment (per size class) count the boundary fluxes in
the same way, while single-grain suspended sediment, driftwood and debris have no
such column and treat it as the budget residual;
[Sediment and morphology](geomorph.md)). Water-level cells
([Boundary conditions](boundary.md)) are outside water too: every step their
column mass is reset to the boundary concentration (`wq_stage_conc`; 0 by
default) times the rectangular-equivalent depth, and the mass exchanged by the
reset is added to the `out_stage_g` and `in_stage_g` columns. The concentration on
segment-inflow faces (`wq_in_conc`, `wq_in_series`) and the boundary concentration of
water-level cells are the values at the start time of each step. The first step of a
run takes the value at the start time, and the first step after a restart the value at
the saved time ([§11](#11-changes-that-altered-results-for-comparing-with-earlier-versions)).

## 2. First-order decay

```math
c^{\,n+1} = c^{\,n}\,e^{-k\,\Delta t},
\qquad
k = \frac{\ln 2}{T_{1/2}}\ (\texttt{wq\_thalf})
\quad\text{or}\quad
k = \texttt{wq\_k20}
```

The exact exponential factor is applied every step to the surface $`c_q`$,
the groundwater $`c_g`$, the surface pool $`B`$, the reservoirs, the
ponds and the pools of the paddy-field tanks (unconditionally stable). The temperature correction
$`k(T) = k_{20}\,\theta^{T-20}`$ is not implemented; give the value at
20 °C. Basis of the representative values: the BOD deoxygenation
coefficient 0.1–0.5 /day is of the Streeter–Phelps family
[^streeter25][^chapra97], coliform die-off is $`k = \ln 10/T_{90}`$ with
$`T_{90}`$ of hours to days (depending on sunlight and temperature; the
representative k of 1–5 /day gives $`T_{90}`$ of 0.5–2.3 days), the
half-life of Cs-137 is 30.17 years and pesticide half-lives come from the
pesticide properties database[^wauchope92].

## 3. Settling

### 3.1 Single-phase settling (wq_vs)

The whole substance in the surface water settles
at the speed $`v_s`$:

```math
\Delta c_q = -\,c_q\,\min\!\left(\frac{v_s\,\Delta t}{v_h},\ 1\right),
\qquad v_s = \frac{\texttt{wq\_vs}}{86400}
```

Nothing settles in cells with $`v_h \le d_d`$ (dry). The destination is
`f_wq_settle` (0: lost to the bed, 1: to the surface buildup pool); both are
counted in the ledger column `settle_g`. Representative values of particles
follow Stokes' law $`v_s = (\rho_s - \rho)g d^2/(18\mu)`$ (clay 2 µm
0.3 m/day, silt 10 µm 8 m/day).

### 3.2 Kd two-phase partitioning (wq_kd)

The dissolved fraction is computed
every step from the mass concentration of the suspended sediment
(`f_suspend`) $`C_{ss} = \rho_s h_s/v_h`$ (kg/m³; $`\rho_s = (1 + s)\rho_w`$
with $`s`$ = `fluv_sgrav`) and the partition
coefficient $`K_d`$, and only the particulate part settles at the settling
velocity $`w_f`$ of the sediment:

```math
f_d = \frac{1}{1 + K_d\,C_{ss}},
\qquad K_d\,[\mathrm{m^3/kg}] = 10^{-3}\,\texttt{wq\_kd}\,[\mathrm{L/kg}],
\qquad
\Delta c_q = -\,(1 - f_d)\,c_q\,\min\!\left(\frac{w_f\,\Delta t}{v_h},\ 1\right)
```

The transported state stays the single $`c_q`$ (both phases move with the
water, and the ratio of the phases is set again every step from the suspended
sediment in place), the minimal configuration. The transport of suspended
sediment by waves and secondary flow and the horizontal mixing do not act on
the other phase. The phases separate horizontally only at structures and
withdrawals (which carry the dissolved part only; §6.3) and in the two-way inflow
of paddy-field storage (the particulate part drops onto the field surface);
capture by dams and lakes, absorption by ponds and pumps drawing from a pond
move the full amount, including the particulate part. $`f_d`$ is 1 in cells
without suspended sediment and in cells with $`v_h \le d_d`$. Accompanying
infiltration (§4) computes $`f_d`$ from the depth after infiltration, so in
cells that dry up by infiltration the particulate part goes underground too
(all of it when the cell dries up; the suspended sediment drops to the bed in
the same cell). $`(1 - f_d)c_q w_f/v_h`$ is identical to "metal/sand mass
ratio × sand deposition flux $`w_f C_{ss}`$" (when the settling coefficient of
suspended sediment is 1: `susp_beta` = 1 and `f_suspbeta` = 0), the gross
deposition of the particulate phase. Resuspension from the bed is left to the surface pool
plus shear washoff (§5), so `f_wq_settle = 1` is recommended. The published
$`K_d`$ ranges (Pb 10⁴–10⁶, Cu, Zn, Cd 10³–10⁵, As 10¹–10³ L/kg, Cs 10³–10⁴)
are the compilations of Sheppard & Thibault[^sheppard90], IAEA
TRS-472[^iaea10] and US EPA[^epa99]; back-calculating from the measured
particulate/dissolved ratio of the catchment is the reliable way.

![Dissolved fraction of the Kd partitioning and surface buildup/washoff](../../figs/wq_models_en.svg)

**Figure 1:** (a) The dissolved fraction $`f_d`$ of Kd two-phase partitioning against the
concentration of suspended sediment (guide values of $`K_d`$ for Zn, Cs and Pb). The richer the
suspended sediment, the larger the particulate share $`1 - f_d`$ that settles with it. (b) An
example of surface buildup and washoff over time (5 dry days → 1 day of rain → 2 dry days; §5).
During rain washoff outpaces buildup and the pool falls; buildup continues during rain, so the
cumulative washoff can exceed the pool before the rain. Both are curves of the formulas, not model
output.

## 4. Infiltration and transport through groundwater

### 4.1 Accompanying infiltration (f_wq_infil = 1)

The infiltrated amount
$`f_x`$ of the groundwater model carries the column mass at the same rate
(the dissolved part $`f_d`$ only when Kd is active):

```math
\Delta c_q = -\,f_d\,c_q\,\frac{f_x}{h + f_x},
\qquad c_g \mathrel{+}= -\Delta c_q\,g_v\,w
```

The accompanying infiltration comes before the lateral groundwater flow, and the substance of the rain
of the step reaches the surface before that. The concentration that the lateral flow and the seepage
carry includes both the water that soaked in during the step and its substance ([§11](#11-changes-that-altered-results-for-comparing-with-earlier-versions)).

### 4.2 Underground transport and seepage (automatic with f_gwlateral = 1)

The mass flux, the upwind volumetric concentration times the lateral
groundwater flux $`q`$, is carried together with the water, and the
exfiltration $`f_s`$ of the saturation excess returns mass to the surface
at the same rate. The retardation factor $`R`$ (`wq_rg`) lumps the delay by
equilibrium sorption in the soil: the substance moves at $`1/R`$ of the
groundwater speed.

```math
q_m = \frac{1}{R}\,\frac{c_{g,up}}{h_{g,up}}\,q,
\qquad
\Delta c_g^{\,seep} = -\frac{1}{R}\,c_g\,\frac{f_s}{h_g + f_s},
\qquad
R = 1 + \frac{\rho_b K_d}{\theta}
```

The expression of $`R`$ is the standard retardation factor of linear
equilibrium sorption[^freeze79], estimated in pre-processing from the dry
bulk density $`\rho_b`$ [kg/L], the effective porosity $`\theta`$ [−] and the
partition coefficient $`K_d`$ [L/kg] (10²–10⁴ for heavy metals and Cs; with
$`\rho_b`$ in kg/m³ use $`K_d`$ in m³/kg). Decay also acts on the groundwater
pool. With $`R > 1`$, $`c_g/h_g`$ includes the sorbed part, and the
concentration that moves with the water is $`c_g/(R\,h_g)`$. Only the
lateral flow and the saturation-excess seepage of layer 1 and pumping from
layer 1 (out of the system in the same form as seepage; §6.3) carry mass;
percolation into the weathered bedrock layer and wells in layer 2,
infiltration water into the conduit layer and leakage from the conduits into
layer 1, the exchange between dams/lakes and groundwater, the exchange with
the sea in the subsurface saltwater zone of the fresh-salt two-layer model,
and the seepage and retained water taken in by landform change move water
only (the layer-1 concentration becomes apparently higher or lower, and the
return water through layer 2 or the conduits is clean water;
[Figure 5 of the chapter](wq.md#paths-that-carry-matter-and-paths-that-do-not)).
Verification: [test/gwseep](../../../test/gwseep/en/README.md) (the path
infiltration → lateral flow → seepage closes the ledger
to_gw − seep = mass_gw; $`R`$ = 1e12 immobilises the mass).

## 5. Surface buildup and washoff

### 5.1 The exponential washoff and its coefficient

The pollutant load on roads and roofs grows in dry weather and is washed off by rain. The urban drainage model
SWMM[^rossman15] and others represent this with two formulas, buildup and washoff. The form often used for the washoff
is the exponential one, in which the load falls in proportion to the mass left and to the runoff rate[^rossman16].

```math
\frac{dB}{dt} = -k\,q\,B
\quad\Rightarrow\quad
B = B_0\,e^{-kR},
\qquad
C = k\,B
```

$`B`$ is the mass left on the surface (g/m²), $`q`$ the runoff rate (m/s), $`R`$ the accumulated runoff depth (m),
$`k`$ the washoff coefficient (1/m) and $`C`$ the concentration of the runoff (g/m³). This form has the following
properties.

- **The fraction washed off depends only on the runoff depth, not on the rain intensity.** The mass left falls to 1/10
  for every runoff depth of $`2.3/k`$ (12.7 mm for $`k`$ = 181 /m).
- **The concentration at the start and the total washoff are set by the same coefficient.** The concentration only falls
  in proportion to the mass left, so when the measurements show a high concentration at the start and a small total, no
  value of $`k`$ matches both.
- **A sum of components with different coefficients can match the concentration at the start and the total separately.** The
  formula is proportional to $`B`$, so the results of the components can simply be added. The concentration of the runoff is
  $`C = \sum_i k_i B_i`$, set at first by the component washed off quickly and later by the one washed off slowly.
- **The mass left keeps approaching 0.** On real roads, washoff may almost stop with a part of the load still there. Forms
  that multiply the formula by an upper limit of the fraction that can be washed off have also been
  proposed[^egodawatta07][^muthusamy18].
- **Another form raises the runoff rate to a power (exponent).** SWMM added the exponent for data that a concentration that
  only falls did not fit. Its reference manual gives 1.5 to 2.5 as a first guess[^rossman16].

Washoff is caused by the detachment of particles by raindrop impacts and by the shear of the flow[^naves20]. The
exponential form represents both together through the runoff rate and does not tell them apart. A shear formula washes off
only where the water gathers, so it can represent where the load remains.

The coefficient varies greatly with the grain size of the sediment.

| Origin of the value | Coefficient (1/m) | How it was set |
|---|---|---|
| customary value of SWMM | 181 (4.6 /in) | the assumption that 0.5 in (12.7 mm) of runoff in 1 hour washes off 90 % of the load; no direct measurements support it[^rossman16] |
| sediment transport theory (Sonnen 1980) | 2 to 260 (0.052 to 6.6 /in) | larger for smaller grains, smaller catchments and weaker rain; mostly smaller than 4.6 /in (cited after the reference manual[^rossman16]) |
| street experiment, sediment with a median grain size of 30 µm | 200 (173 to 270) | obtained backwards from the mass left after the experiment (a trial computation; explained below) |
| same, 99 µm | 135 (50 to 135) | same |
| same, 144 µm | 120 (21 to 120) | same |
| same, 274 µm | 60 (58 to 73) | same |
| same, sediment of mixed grain sizes (median 165 µm) | 88 (67 to 94) | same |

In the street experiment, Naves et al.[^naves20] placed sediment on a full-scale street and applied rain of 30, 50 and
80 mm/h for 5 minutes. The values in the table are the coefficients set from the mass left at 50 mm/h, and those in
parentheses are the range over the tests of the 3 rains. The small values for the fine sands of 99 and 144 µm (50 and
21 /m) are those of 30 mm/h and show that these sands hardly move in weak rain. For the other sediments the difference
with the rain intensity is small, and an exponent of 1 is enough.

### 5.2 Computation in ENCflow

Buildup proceeds every step regardless of weather and ponding, and during
rain it acts together with washoff (Figure 1 (b)).

```math
\frac{dB}{dt} = r\left(1 - \frac{B}{B_{\max}}\right)
\quad(dB/dt = r\ \text{when}\ \texttt{wq\_bd\_max}\ \text{is omitted}),
\qquad
\lambda = k_r\,P + k_f\,\max\!\left(\frac{\tau}{\tau_c} - 1,\ 0\right),
\qquad
\Delta B = B\left(1 - e^{-\lambda\Delta t}\right) \to c_q
```

$`r`$ is the buildup rate (`wq_bd_rate` or the map `fn_wq_map` with
`f_wq_map = 1`), $`P`$ the rainfall intensity reaching the ground and
$`\tau = \rho g n^2 |\mathbf{V}|^2/h^{1/3}`$ the bed shear stress closed with
the Manning law (N/m²). The buildup update is the exact exponential form
(unconditionally stable) and the washoff acts only on cells deeper than the
moving-front depth limit `dd` (1 mm by default).

- **The raindrop term** $`k_r P`$ (`wq_wash_kr`) corresponds to the exponential form of §5.1 (with an exponent of 1).
  It is related to the coefficient of SWMM by $`k_r\,[1/\mathrm{m}] = 1000\,c_1\,[1/\mathrm{mm}]`$.
- **It is proportional to the rain, not to the runoff.** SWMM makes the washoff proportional to the runoff rate and this
  model to the intensity $`P`$ of rain reaching the ground, so the two agree on impervious surfaces where runoff nearly
  equals rainfall.
- **The shear term** $`k_f`$ (`wq_wash_kf`, `wq_wash_tauc`) carries the washoff where the flow gathers and the
  super-linearity (equivalent to an exponent > 1) with which it grows quickly in stronger flow.
- **A source is needed.** `wq_bd_max` needs a buildup rate, and washoff needs a source for the pool (a buildup rate, an
  initial pool or `f_wq_settle = 1`); otherwise the run stops at initialization. A deposition map of radionuclides is
  represented as "rate 0 + initial pool `fn_wq_bd0` + washoff + decay".

With fractions $`a_i`$ in `wq_pool_frac` (up to 4; they add up to 1), the pool is split into components with different
washoff coefficients. Each component has the same form as the formulas above; splitting by fixed fractions and adding up
is a simplification of ENCflow's own.

```math
\frac{dB_i}{dt} = a_i\,r\left(1 - \frac{B_i}{a_i B_{\max}}\right),
\qquad
\lambda_i = k_{r,i}\,P + k_{f,i}\,\max\!\left(\frac{\tau}{\tau_c} - 1,\ 0\right),
\qquad
\sum_i B_i\left(1 - e^{-\lambda_i\Delta t}\right) \to c_q
```

- **The total buildup is the same as without the split.** Adding the formula over the components gives back the buildup
  formula of $`B = \sum_i B_i`$. The initial pool is split by the fractions as well. The exception is when the initial
  pool or matter that settled back exceeds the limit $`a_i B_{\max}`$ of a component: that component only stops building
  up and is not reduced, so the total becomes slightly larger than without the split.
- **In the water there is a single concentration.** Which component the washed-off matter came from is not kept. Matter that
  settles back (`f_wq_settle = 1`) therefore enters the components by the fractions $`a_i`$ (also a simplification of
  ENCflow's own).
- **First-order decay takes the same fraction from every component.** The critical shear stress $`\tau_c`$ is common to all
  components as well.
- **It cannot be combined with the precipitate**, because the component that dissolves again is not defined (the run stops
  at initialization).
- **The flow and the transport are computed once.** More components only add their arrays and updates of the pool.
- **The sum of the fractions** may differ from 1 by up to 10⁻⁵ (three values of `0.333333`, for example); the fractions are
  then divided by the sum. A larger difference stops the run at initialization.

### 5.3 How to use it, and its limits

From the results of the [example street_washoff](../../../examples/street_washoff/en/README.md), which computes the street
experiment, choose as follows.

- **For the total load**, `wq_wash_kr` alone is enough. As a guide, it is 90 /m for road sediment of mixed grain sizes and
  200 /m for fine, silt-sized sediment. With the customary value of SWMM, 181 /m, the washoff of the mixed sediment was
  1.7 to 2.4 times that of the experiment.
- **For the high concentration at the start**, split the pool into a component washed off quickly and one washed off slowly
  (`wq_pool_frac`). For the mixed sediment of the experiment, with 12 % at 500 /m and 88 % at 60 /m, the concentration at
  the start in the rains of 50 and 80 mm/h was 0.88 to 1.02 times the measured one (0.74 to 0.83 times with one
  component). To search for the fractions that match observations, run each component once as a single component, then
  multiply by the fractions and add; no further run is needed.
- **To estimate the volume that stores the first runoff at the outlet of a town**, the change of the concentration at the outlet of a
  street cannot be used as it is. At the outlet of a large town, water from near that has become weaker mixes with the
  concentrated first water from far away. In a model town of 1.1 km × 0.55 km with a shower of 20 mm, the first 30 % of
  the runoff carried 52 % of the load at the outlets of the streets and 34 to 57 % at the outlet of the town. The value at
  the outlet of the town is smaller the farther the dirty blocks are from it (the
  [example first_flush](../../../examples/first_flush/en/README.md), which also has a formula that ignores the travel time).
- **For where the load remains**, use the shear term. With this term alone, however, the difference of the total with the
  rain intensity comes out smaller than in the experiment. The washoff also continues after the rain while the flow
  exceeds the critical value, so the concentration rose instead of falling as in the experiment.
- **If a single rain can wash off only a limited fraction**, put only that fraction into the initial pool. There is no
  formula that computes the limit.
- **The sudden drop of the turbidity after the rain stops** does not come out with washoff alone. It does when settling is
  added (`wq_vs` and `f_wq_settle = 1`), but in the computation of this experiment the mass left on the street then became
  15 % of the measured one.
- **The immobility of fine sand in weak rain** cannot be represented, because the raindrop term has no threshold of motion.

## 6. Reservoirs, ponds, sewer surcharge, structures and withdrawals

### 6.1 Reservoirs and ponds (full mixing)

The mass $`M`$ captured by a dam or lake
of the [structures](structure.md) enters a completely mixed pool of volume
$`V`$ and the released water (spill included) carries the concentration
$`M/V`$. Settling inside the pool is not implemented. Mass entering a
fixed-level lake leaves the system like the water (ledger `to_dam_g`).
Evaporation from the ponded area removes water only, so $`M/V`$ rises, and a
dam with initial storage starts with clean water ($`M = 0`$).
Mass absorbed by a retention pond (`rscap`) accumulates in a cell-wise pool
with no path back by overflow or seepage (only decay and pumps drawing from
the pond take it out; evaporation removes only water, concentrating the
pool). Neither applies Kd partitioning; the full amount, including the
particulate part, enters. Verification:
[test/damwq](../../../test/damwq/en/README.md) (closure of the ledger and
preservation of a uniform concentration; the values of the analytical
solution are kept by agreement with the reference results).

### 6.2 Sewer surcharge (wq_gwc_conc)

The surcharge and land-side outfall
discharge $`q_{out}`$ of the
[conduit continuum layer](gwflow_models.md#6-conduit-continuum-layer-f_gwconduit--1)
is multiplied by a fixed concentration $`C_{sew}`$ and the load
$`q_{out}C_{sew}`$ is injected on the surface: a **supply-side fixed
concentration approximation** that does not solve the budget or the
dilution inside the pipes
([Figure 6 of the chapter](wq.md#sanitary-risk-of-sewer-surcharge-with-the-conduit-continuum-layer)).
Loads swallowed by inlets are removed to the
sewer side with `f_wq_gwc_in = 1` (ledger `to_gwc_g`; with 0 the substance
stays on the surface). The discharge of pumps drawing from the conduits
(`f_pump_src = 1`) enters at the same concentration (ledger `in_gwc_g`), and
sewage that leaves to the sea through sea-side outfalls does not pass the
surface and is not counted. For coliforms read
"g = 10⁶ CFU", so $`C`$ [units/m³] × 100 = CFU/100 mL. Sewage coliforms
10⁵–10⁷ CFU/100 mL (customary guide values that do not rest on one
specific source), one order lower for combined-sewer overflows, and
$`T_{90}`$ of hours to days are in the
[representative table of the chapter](wq.md#representative-values-a-starting-point);
the die-off rates of faecal indicators are within the range of standard
water-quality textbooks[^chapra97]. As the criterion to compare with, the
bathing-water quality criteria of the Ministry of the Environment of
Japan[^moe_bath] set, on the maximum of the E. coli counts, quality AA at 20,
A at 100 and B at 300 CFU/100 mL or less (all "suitable"); when the maximum
exceeds 300, a geometric mean of 100 or less is C ("acceptable") and above
that "unsuitable". Verification:
[test/sewer_wq](../../../test/sewer_wq/en/README.md) (a regression that
checks agreement with the reference results).

### 6.3 Structures and withdrawals (proportional transfer)

When a pump, culvert
or diversion of [structures](structure.md) or the sink of an internal source
takes $`\Delta h`$ from a cell with depth $`h`$, the same fraction of the
column mass (only the dissolved part $`f_d`$ with Kd) is taken out, and that
mass is added to the column mass of the destination, split equally over the
cells like the water (a withdrawal without a destination leaves the system =
ledger column `out_intake_g`).

```math
\Delta c_q = -\,f_d\,c_q\,\frac{\Delta h}{h},
\qquad m = -\Delta c_q\,g_v\,w\,A
```

What is pumped from a pond comes from the pond pool, a pump drawing from the
conduit layer (`f_pump_src = 1`) moves water at the fixed concentration
`wq_gwc_conc`, and well pumping leaves the system in the same form as the
seepage of §4, $`\Delta c_g = -(1/R)\,c_g\,f/h_g`$ ($`f`$ is the pumped
depth and $`h_g`$ the storage before pumping; only wells drawing from layer 1
carry substance). This is our own simplification assuming complete mixing within the
intake cell (the same proportional transfer as for infiltration); travel
time, mixing and settling inside the pipe are not represented. The
particulate part stays on the intake side with the suspended sediment
(structures carry no sediment). The substance of the water a pond absorbed
and of the rain that fell in the same step is added after the step, so it is
not in that step's withdrawal (a relative bias of one step's inflow /
storage). Verification: [test/wqstruct](../../../test/wqstruct/en/README.md).

## 7. Horizontal mixing

The primer [The advection-dispersion equation: advection, diffusion and dispersion](advection_dispersion.md)
explains from the beginning how a substance spreads. This section gives the values of the coefficients and their
sources, how ENCflow computes the mixing, and how to choose the values.

### 7.1 How a substance spreads in rivers and lakes

A substance that enters a river spreads while it moves with the water. There are three ways of spreading, by
direction. $`h`$ is the depth, $`u_*`$ the shear velocity and $`u`$ the mean velocity of the section.

- **Mixing over the depth**: the turbulence produced at the bed mixes the water up and down. The mixing coefficient
  is about $`0.067\,h\,u_*`$[^fischer79], and the concentrations near the surface and near the bed become equal
  within a travel distance of around 100 depths.
- **Mixing across the river**: the mixing coefficient $`\varepsilon_t`$ is about $`0.15\,h\,u_*`$ in straight
  channels and about $`0.6\,h\,u_*`$ in gently curving natural rivers (both ±50 %)[^fischer79]. The measured value in a
  straight sand-bed canal 18 m wide was $`0.24\,h\,u_*`$[^fischer67], and that in a gently curving reach of the Missouri
  River, 150-220 m wide, was $`0.6\,h\,u_*`$[^yotsukura70]. Rivers with sharp bends mix faster. In another reach of the
  Missouri River, which consists mainly of one large, severe bend (sinuosity 2.1), the measured value was
  $`3.3\,h\,u_*`$[^lau81]. A substance entering from the bank needs a distance
  of about $`0.4\,u\,W^2/\varepsilon_t`$ ($`W`$ is the width of the river) to be nearly mixed across the
  river[^fischer79].
- **Dispersion along the flow**: the differences of the velocity within the section stretch the substance along the
  flow. The water near the surface and in the middle of the river goes ahead, and the water near the bed and the banks
  falls behind. The mixing within the section evens out this difference, so after a long travel the substance spreads in
  the same form as by diffusion.
  - The dispersion coefficient due to the velocity differences over the depth is $`5.93\,h\,u_*`$ for a logarithmic
    velocity profile[^elder59][^fischer68].
  - The part due to the velocity differences across the river is far larger. The dispersion coefficients measured in
    natural rivers are $`40\,h\,u_*`$ to $`800\,h\,u_*`$[^fischer68]. An empirical formula for an estimate from the width $`W`$
    is $`0.011\,u^2 W^2/(h\,u_*)`$[^fischer79], but its error is large: in a review with 660 sets of measurements, 31 % of its
    values were within about 0.5–2 times the measured ones[^zhao21].

The velocity differences across the river do not take full effect until the substance is mixed across the river. In this
first reach, the peak concentration of a substance that entered in a short time is governed by the dispersion due to the
velocity differences over the depth, although its coefficient is orders of magnitude smaller. The table shows a trial
calculation for the conditions of an experiment in a straight canal 24 m wide and 1.6 m deep[^godfrey70]: how many
times higher the peak concentration becomes when this dispersion is left out (the auxiliary solution of the example
[canal_tracer](../../../examples/canal_tracer/en/README.md)).

| Length of the release | 0.3 km downstream | 0.9 km | 1.8 km | 2.7 km | 5.5 km |
|---|---|---|---|---|---|
| 1 min | 1.42 | 1.98 | 2.00 | 1.85 | 1.35 |
| 5 min | 1.00 | 1.02 | 1.09 | 1.13 | 1.16 |
| 10 min | 1.00 | 1.00 | 1.01 | 1.03 | 1.10 |
| 30 min | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

This dispersion matters when the release is short. It spreads the time series of the concentration at the distance $`x`$ from the
release over time by the standard deviation $`\sigma_t = \sqrt{2 \cdot 5.93\,h\,u_*\,x/u^3}`$. When the release lasts longer than
$`4\sigma_t`$, leaving the dispersion out changes the peak by little more than 10 % at most (an estimate that also covers the case in
which the spreading by the velocity differences across the river adds to it). $`4\sigma_t`$ is 5 minutes at 1.8 km and 8 minutes at
5.5 km in this canal, and 11 minutes at 2 km in a river 3 m deep that flows at 0.5 m/s (the example
[spill_intake](../../../examples/spill_intake/en/README.md)).

In a depth-averaged two-dimensional computation, the velocity differences across the river are solved as the velocity
distribution, and the dispersion they cause comes out as a result of the computation. The velocity differences over the
depth are lost in the averaging. To restore their effect, a coefficient along the flow $`D_L`$ and one across it $`D_T`$ are
chosen separately, and the mixing coefficient becomes a tensor aligned with the direction of the flow $`\boldsymbol{e}`$
(a unit vector).

```math
\mathbf{D} = D_T\,\mathbf{I} + (D_L - D_T)\,\boldsymbol{e}\,\boldsymbol{e}^{T}
```

Giving $`D_L`$ and $`D_T`$ as multiples of $`h\,u_*`$ is considered suitable for computations in which the direction of the flow
varies from place to place. Very few studies, however, have checked the choice of the coefficients against independent
measurements[^mignot23]. The Elder option of TELEMAC-2D uses $`6\,h\,u_*`$ along the flow and $`0.6\,h\,u_*`$ across it by
default[^chagdali21].

Computing this tensor on a grid has a restriction. A sum of the concentration differences to the 8 neighbouring cells with
positive weights can represent it for every direction of the flow only when $`D_L/D_T \le 3 + 2\sqrt{2}`$ (about 5.83) on a square
grid[^weickert98]. With a larger ratio, negative weights are needed in directions that follow neither the axes of the grid nor
45°. Used as they are, they move the substance from low to high concentrations, and negative concentrations can arise. Limiting
the flux with the neighbouring gradients prevents this[^sharma07]. In rivers, the ratio of the dispersion due to the velocity
differences over the depth to the mixing across the river is $`5.93/0.6`$ to $`5.93/0.15`$, that is, 10 to 40, so the restriction
applies.

In lakes and the sea, larger eddies take part in the mixing as the patch grows, so the mixing coefficient grows with
the size of the patch $`\ell`$. The empirical law compiled from dye diffusion experiments,
$`K_a = 0.0103\,\ell^{1.15}`$ (cm²/s, $`\ell`$ in cm)[^okubo71], gives about 0.6 m²/s at 1 km, 8 m²/s at 10 km and
100 m²/s at 100 km.

### 7.2 What ENCflow computes

ENCflow solves the depth-averaged concentration in two horizontal dimensions together with the flow. Besides the advection, a
flux proportional to the gradient of the concentration can be added, integrated over the depth.

```math
\frac{\partial (v_h C)}{\partial t} + \nabla\!\cdot(\boldsymbol{q}\,C)
 = \nabla\!\cdot\left[\left(D\,\mathbf{I} + \mathbf{D}_d\right) v_h\,\nabla C\right],
\qquad
\mathbf{D}_d = h u_* \left[\alpha_T\,\mathbf{I} + (\alpha_L - \alpha_T)\,\boldsymbol{e}\,\boldsymbol{e}^{T}\right]
```

- **Constant mixing** $`D`$ [m²/s] (`wq_diff`): uniform over the domain, with the same size in every direction.
- **Dispersion aligned with the flow** $`\mathbf{D}_d`$: $`\alpha_L\,h\,u_*`$ along the flow (`wq_disp_l`) and
  $`\alpha_T\,h\,u_*`$ across it (`wq_disp_t`). $`h\,u_* = \sqrt{g}\,n\,V\,h^{5/6}`$ comes from the shear velocity of the Manning
  formula ($`n`$ is the roughness, $`V`$ the magnitude of the velocity) and changes in every cell and every time step. It is the
  formula of the [zero-equation model](diffusion.md) of the turbulent diffusion of momentum.

Neither is computed unless it is given. When both are given, they are added. The dispersion due to the velocity differences across
the river comes from the computed velocity distribution, provided that the river is divided into many cells across its width.

The mixing that actually acts in the computation is the given value plus the numerical diffusion of the grid (§1.2). In the canal
of the example [canal_tracer](../../../examples/canal_tracer/en/README.md) (velocity 0.7 m/s, cells of 4 m along the flow and
2 m across), a computation given $`5.93\,h\,u_*`$ = 0.37 m²/s along the flow and $`0.24\,h\,u_*`$ across it mixed with 0.39 m²/s
along the flow and $`0.19\,h\,u_*`$ across it. These are close to the given values because the default transport removes the
numerical diffusion across the flow that comes from the water going back and forth through the diagonal links
([explanation of the numerical diffusion, §3.5](diagonal_diffusion.md#scalar-flux)). When the substance is carried by the discharges
of the water as they are (`f_scalar_flux = 0`), the mixing is 0.52 m²/s along the flow and $`0.91\,h\,u_*`$ across it.

**The constant mixing** is discretized on the same 8-neighbour links as the advection: the flux of link $`k`$
(passing width $`l_k`$, centre distance $`\Delta r_k`$) is
$`D\,h_e\,(C_i - C_n)\,l_k/\Delta r_k`$. The interface depth $`h_e`$ is the shallower of the
rectangular-equivalent depths of the two sides, the passing-width factors are those of the
advection (closed openings pass nothing), and the flux acts only between land cells that both
hold water. The edges of virtual walls (channel levees, seawalls, and the bunds and outlets of
paddy plots) pass no mixing, even during overflow (advection counts what the water flowing over
the wall carries; an open breach is not a wall; [test/wqsalt](../../../test/wqsalt/en/README.md),
cases mixbank, mixsea and mixplot). The flux is counted with the same value from
both cells, so mass is conserved and a uniform concentration stays uniform. At a lateral Neumann edge (type 3
of the edge boundaries), the same water is taken to continue outside the grid: at a diagonal boundary face the
same formula gives the flux from the difference between the concentrations of the cell and the mirror cell
([hydraulics of structures and boundaries](hydraulics.md) §5). This part is an exchange with the outside of the
domain, so it goes to `out_edge_g` and `in_edge_g` of the ledger. If the concentration does not change alongshore,
the row at the edge has the same concentration as the rows further inside (w0 of
[test/stageside](../../../test/stageside/en/README.md)). Whatever the
distribution of the passing widths over the 8 neighbours (the diagonal share $`d`$), the
variance of a distribution in still water grows by $`2Dt`$ in each direction and the covariance
does not grow ([test/wqsalt](../../../test/wqsalt/en/README.md), case mix; agreement to rounding).
The stability condition of the explicit scheme is

```math
D\,\Delta t \sum_{k=1}^{8} \frac{l_k}{\Delta r_k} \le \Delta x\,\Delta y
```

(on a square grid $`\sum l_k/\Delta r_k = 4 - 2d`$; with $`d`$ = 0.59, $`D \le 0.35\,\Delta x^2/\Delta t`$),
and a larger value stops at initialization. This condition does not count the passage-width
factor (an opening correction that can exceed 1), so next to such links the solution can
overshoot near the limit (the guide values of $`D`$ are normally far below this limit). In cells
whose building porosity is below 1, the area of the link is multiplied by the smaller porosity
of the two sides. On links between a channel with a subgrid width (`fn_width`) and cells that
are not channel cells, it is also multiplied by the smaller plan-area fraction (a guide to the
open fraction of the link; our own simplification. Conservation of mass and the approach to a
uniform concentration are checked by the cases mixgv and mixwd of
[test/wqsalt](../../../test/wqsalt/en/README.md)). Links between channel cells are not
multiplied by the plan-area fraction, because their passing-width factor is already limited by
the river width. In a channel that runs as a single chain of cells, the mixing along the river
is the given $`D`$ whatever the river width, the direction and the bends (case mixriv of the
same test; agreement to rounding). The stability condition above is sufficient for all these
cells. The shape of a cell with a cross-section shape enters only through the face depth $`h_e`$ (the
rectangular-equivalent depth). Mixing also acts towards water-level cells (water outside the
system), and that part goes to `out_stage_g` and `in_stage_g` of the ledger.

**The dispersion** is discretized with our own simplification, which has the following three parts. The links that take part (between
two land cells that hold water, and the diagonal boundary faces of a lateral Neumann edge; virtual walls pass nothing) and the treatment
of the porosity and the plan-area fraction are those of the constant mixing.

1. **Open water**: the weights of the 8-neighbour links are made from the components of the tensor. The rate of the spreading is the
   given coefficient in every direction of the flow.

   With $`S = \lvert D_{xy} \rvert/(\Delta x\,\Delta y)`$, the east-west links have $`D_{xx}/\Delta x^2 - S`$, the north-south links
   $`D_{yy}/\Delta y^2 - S`$, and the diagonal links $`S`$, only in the direction that matches the sign of $`D_{xy}`$. Because of the
   restriction of §7.1, the weight of an axis link can become negative when $`\alpha_L/\alpha_T`$ exceeds about 5.83. The
   concentration difference of such a link is limited to 2 times the differences one step before and one step after on the same
   line, and is 0 when their signs differ. The concentration stays between the largest and the smallest value of the surroundings,
   but the spreading across the flow becomes larger than the given value.
2. **Rivers one cell wide**: on links whose openings are closed on both sides, the part along the flow is proportional to the discharge
   $`q`$ through the link: $`((D_L - D_T)/V)\,\lvert q \rvert\,\Delta C/\Delta r`$. The direction of the velocity is not used, so the
   dispersion along the river has the given coefficient also in rivers oblique to the grid and in rivers that bend. This part does not
   enter a dead-end branch without flow. At a bank closed on one side only, it is blended with the form of 1. by the closed fraction.
3. **Limit of stability**: the scheme is explicit. In cells where the sum of the absolute weights of the 8 links × the time step
   exceeds 0.5 (less by the stability number of `wq_diff` when both are given), the whole dispersion is reduced by the same factor,
   with a warning. On a square grid the limit is $`D_L + D_T \le 0.25\,\Delta x^2/\Delta t`$ for flows along the axes and
   $`D_L \le 0.22\,\Delta x^2/\Delta t`$ in the most severe direction.

In uniform flow, the rate of the spreading agrees with the theory to 5 digits, also in the rows and columns at lateral Neumann
edges. The spreading along rivers one cell wide is 0.9999 times the theory in straight rivers and in rivers at 45°, and 1.005–1.012
times in rivers that bend ([test/wqdisp](../../../test/wqdisp/en/README.md)).

### 7.3 How to use it

- **Which one to use**: the dispersion (`wq_disp_l`, `wq_disp_t`) in rivers and channels, where the flow decides the mixing, and the
  constant mixing (`wq_diff`) in lakes and the sea, where wind and eddies decide it. The dispersion obtains the mixing from the
  velocity and the roughness, so its coefficients need no change when the discharge varies during the run. In trial runs for the
  river of the example [spill_intake](../../../examples/spill_intake/en/README.md), the discharge was raised from 100 to 200 m³/s.
  The concentration at the far bank (relative to the one mixed over the whole width) fell from 0.31 to 0.12 with a constant
  `wq_diff`, but stayed nearly the same with `wq_disp_t` (0.41 and 0.37).
- **Rivers divided into many cells across the width**: guide values are `wq_disp_l` = 5.93 and `wq_disp_t` = 0.15–0.24 in straight
  channels and 0.6 in gently curving rivers (§7.1). When only substances released for longer than $`4\sigma_t`$ matter, leaving out
  `wq_disp_l` changes the peak by little more than 10 %. In that case, give `wq_disp_t` alone, or give $`\alpha_T\,h\,u_*`$ to
  `wq_diff`. The shear velocity is $`u_* = \sqrt{g R S}`$ ($`R`$ is the hydraulic radius and $`S`$ the slope of the water surface).
- **Rivers one cell wide** (catchment runs, for example): the velocity differences across the river do not appear in the computation
  either, so give `wq_disp_l` a value of natural rivers ($`40`$ to $`800`$). The empirical formula of §7.1 gives
  $`\alpha_L = 0.011\,(u/u_*)^2 (W/h)^2`$ (with a velocity 12 times the shear velocity, 160 when the width is 10 times the depth and
  630 when it is 20 times). The estimate has a large error, so run 2 or 3 values and show the range of the results. Leave out
  `wq_disp_t`. For a river 2 m deep that flows at 1.2 m/s, on cells of 50 m, $`200\,h\,u_*`$ = 40 m²/s gave a peak 10 km downstream of
  a 10-minute release that was 1.04 times the analytical solution of one-dimensional advection and dispersion (a river along the
  grid), 1.02 times (at 45°) and 0.82 times (a river that bends on the grid; §7.4). Without it the peaks were 3.0, 2.7 and 1.3
  times. A large `wq_disp_l` acts on the whole domain, so a floodplain, or a river divided into many cells across its width, is mixed
  too much in the same run.
- **Roughness of the bank cells**: the friction of the banks creates the velocity differences across the river. In a
  channel with steep banks, raise the roughness of the bank cells by the length of the slope
  ([terrain chapter](geoinfo.md#roughness-manning-coefficient)). In the example canal_tracer, the peak at 5.5 km was
  2.48 times the measured value without this and 1.84 times with it.
- **Lakes and the sea**: choose $`D`$ from the empirical law of §7.1 for the size of the patch you want to see. $`D`$
  is a calibrated quantity that represents the mixing by wind, eddies and secondary flow with one coefficient.
- **Comparison with the numerical diffusion**: a mixing smaller than the numerical diffusion of the transport (§1.2) has
  no effect ([Figure 2 of the chapter](wq.md#horizontal-mixing-wq_diff)). A guide value for the numerical diffusion across the
  flow with the default scheme on square cells is 0.02-0.04 times velocity × cell size (trial runs: 0.019 times in the plume
  of a point source in [test/tracer](../../../test/tracer/en/README.md), 0.03 times with cells of 4 m along the flow × 2 m across
  in the example canal_tracer, and 0.024, 0.043 and 0.073 times with cells of 4, 8 and 16 m in the river with bends of the example
  [spill_intake](../../../examples/spill_intake/en/README.md)). In a straight channel where $`u_*`$ is 6 % of the
  velocity, it exceeds the actual mixing $`0.24\,h\,u_*`$ when the cells are larger than 0.4-0.8 times the depth. On a
  grid that divides the river into only a few cells it is larger still (cells of 4 m in the example canal_tracer, 6 cells
  for the width). Rearranging the discharge that carries the substance (`f_scalar_flux = 1`, §1.2) lowers it to 0.008 and
  0.016 times with cells of 8 and 16 m in the river of spill_intake (trial runs).
- **Upper limit of the cell size**: by the guide value above (0.03 times velocity × cell size), the numerical diffusion equals the mixing
  of a gently curving river, $`0.6\,h\,u_*`$, when the cells are $`20\,u_*/V`$ times the depth. The Manning formula gives
  $`u_*/V = \sqrt{g}\,n/h^{1/6}`$, so in a river a few metres deep this is about $`50\,n`$ times the depth (1.5 times for $`n`$ = 0.030
  and 0.75 times for 0.015). The smaller the roughness of a large river, the finer the cells must be relative to the depth.
- **Cells that are longer along the flow**: when the flow follows an axis of the grid, the numerical diffusion across the flow becomes
  smaller the longer the cells are along the flow ([explanation of the diagonal links](diagonal_diffusion.md#scalar-mechanism)). A single
  river that bends gently can be straightened into coordinates along the river for this. In the river of the example
  [missouri_dye](../../../examples/missouri_dye/en/README.md) (2.7 m deep, n = 0.015), runs given $`0.6\,h\,u_*`$ actually mixed as
  follows.

  | Cells (along the flow × across) | 1–4 km downstream | 5–10 km downstream |
  |---|---|---|
  | 8 m × 8 m (as on the map) | 2.53 $`h\,u_*`$ | 1.70 $`h\,u_*`$ |
  | 8 m × 8 m (the same, `f_scalar_flux = 1`) | 0.94 $`h\,u_*`$ | 0.74 $`h\,u_*`$ |
  | 32 m × 8 m (straightened) | 1.35 $`h\,u_*`$ | 0.97 $`h\,u_*`$ |
  | 16 m × 4 m (straightened) | 0.77 $`h\,u_*`$ | 0.67 $`h\,u_*`$ |
  | 16 m × 2 m (straightened) | 0.61 $`h\,u_*`$ | 0.60 $`h\,u_*`$ |

  The square cells of 8 m are 3 times the depth, 4 times the upper limit above. The narrower the plume of the substance, the
  stronger the numerical diffusion. Rearranging the discharge that carries the substance (`f_scalar_flux = 1`, §1.2) reduces the part
  of the numerical diffusion to 20 % or less on the same grid. Keep the aspect ratio of the cells within 4
  ([Advection schemes §4.4.5](advection.md#445-limits-of-the-default-rules)).
- **Adding only the missing mixing**: choose the mixing across the river so that it gives the guide value together with the
  numerical diffusion. First release a substance from a bank without any mixing, and work out the strength of the mixing by the
  numerical diffusion alone from the distribution of the concentration in a section downstream. Give the difference from the
  guide value to `wq_disp_t` or `wq_diff`. On a grid whose numerical diffusion alone reaches the guide value, the substance spreads to the
  far bank too fast, so keep the cells within the upper limit above (trial runs: $`0.33\,h\,u_*`$ with cells of 4 m and
  $`1.2\,h\,u_*`$ with cells of 8 m in a river 3 m deep with n = 0.030; the formula and the procedure are in the example
  [spill_intake](../../../examples/spill_intake/en/README.md)). When the cells cannot be made that fine, use `f_scalar_flux = 1`:
  with cells of 8 m in the same river, the mixing by the numerical diffusion alone falls to $`0.22\,h\,u_*`$, and with
  `wq_disp_t` = 0.6 the total is $`0.74\,h\,u_*`$ ($`0.65\,h\,u_*`$ with cells of 4 m; trial runs).
- **Computing both ends of the range**: the guide value for a river has a range, and the concentration at the far bank changes
  strongly within it. In trial runs for the river of the same example, a change of the strength of the mixing from $`0.33`$
  to $`0.94\,h\,u_*`$ made the concentration 2 km downstream 0.6 times at the bank of the release and 10 times at the far bank.
  When a decision depends on the far bank, compute both ends of the range and show the range of the results.
- **Time that a substance along the bank takes to pass**: the slow flow near the bank decides it, so the cell size also acts through
  the velocity near the bank. In the river of the example [spill_intake](../../../examples/spill_intake/en/README.md) (3 m deep), a
  change of the cells from 4 m to 2 m made the flow within 8 m of the banks a little more than 10 % slower, and the time above the
  water quality standard for a release of 1 hour grew from 68 to 75 minutes (trial runs). When the time matters, also run a grid with
  half the cell size and compare.
- **Peak of a short release** (an accident or an injection): when the release is shorter than the guide value of §7.1
  ($`4\sigma_t`$), turn on the dispersion and make the cells across the flow finer than the depth. Without the dispersion, the peak
  depends strongly on the cell size, because the numerical diffusion of the grid stands in for the missing dispersion. In the example
  canal_tracer, on cells of 4 m × 2 m, 4 m × 1 m and 2 m × 1 m (along the flow × across), the peaks at 0.9–2.7 km scattered over
  0.94–1.20, 1.31–1.44 and 1.51–1.75 times the measured values without the dispersion. With it the difference became smaller:
  0.71–0.97, 0.87–0.95 and 0.90–0.97 times.
  When the grid cannot be made that fine, turn on the dispersion and also rearrange the discharge that carries the substance
  (`f_scalar_flux = 1`, §1.2): the same cells of 4 m × 2 m then gave 0.98–1.11 times. Rearranging without the dispersion moves the
  peaks away from the measurement, to 1.59–1.89 times.
- **Comparing grids without the dispersion**: the peak does not change in one direction as the grid is refined. In the same canal,
  the peak at 2.7 km was 1.91, 1.20 and 1.31 times the measured value with cells of 4, 2 and 1 m across the canal (4 m along the
  flow). Similar values on two grids do not show that the result is close to the right one.

### 7.4 Limits

- **The peak of a substance that entered a river in a short time depends on the cell size.** The numerical diffusion of the grid
  is added to the given dispersion and mixing. Without the dispersion, the numerical diffusion stands in for part of the spreading by
  the velocity differences over the depth, and a fine grid gives too high a peak and too short a passage. When the release
  lasts longer than $`4\sigma_t`$, the difference is little more than 10 % at most (§7.1).
- **A value close to the measurement does not mean that the mixing is right.** At 0.9-2.7 km in the example canal_tracer without the
  dispersion, the missing dispersion along the flow and the excessive mixing across it cancelled out. At 5.5 km they did not, and the
  peak was 1.8 times the measured one.
- **A larger `wq_diff` is no substitute for the dispersion.** It acts with the same size in every direction and also mixes fast across
  the river, which weakens the stretching by the velocity differences across the river. In a trial with
  $`D = 5.93\,h\,u_*`$ in the canal of §7.1, the peak was 0.68 times the measured value at 0.3 km and 2.0 times at 5.5 km.
- **There is one set of coefficients for the whole domain.** `wq_diff` cannot vary with the place, the depth or the velocity.
  `wq_disp_l` and `wq_disp_t` follow the depth, the velocity and the roughness, but the multiples are the same everywhere, so a river
  one cell wide and the floodplain cannot have different ones.
- **In a river one cell wide that bends, the numerical diffusion of the advection is large.** Each time the river changes direction on
  the grid, the second-order advection falls back to first-order upwind. In a river that repeats two cells east and one cell
  northeast (cells of 50 m, 1.2 m/s), about 18 m²/s was added on balance (0.3 times velocity × cell size).
- **Turning off the reassignment of blocked openings weakens the dispersion in rivers one cell wide.** The form for these rivers
  (2. of §7.2) reads from the reassignment ([adjustment of the passage width](passage_width.md); `f_opening_dynamic`, default 3) that
  a link is closed on both sides. With `f_opening_dynamic = 0` (also with 1 in a run without the channel mask `fn_rw`), the dispersion
  along rivers without levees was 0.2–0.6 times the given value (trial runs for the five rivers of test/wqdisp).
- **The error of the time integration remains in straight rivers, too.** The forward difference produces a negative diffusion of
  $`-u^2\Delta t/2`$. In the run above it was −2.8 m²/s (7 % of the given dispersion), and the peak 10 km downstream was 4 % too high.
  It decreases in proportion to the time step.
- **The region near the release cannot be represented.** Until the substance is mixed over the depth (about 100 depths), the spreading
  by the velocity differences has not yet taken the form of diffusion.
- **The speed at which a whole lake mixes is set by the choice of $`D`$.** Wind-driven currents and density-driven
  circulation are not solved.

## 8. Concentration by evaporation, precipitation and dissolution

Evapotranspiration removes water only (from the surface water, ponds and groundwater alike).
The substance stays, so the concentration of a water column of depth $`h`$ rises as
$`C = c_q/h`$ ([Figure 4 of the chapter](wq.md#concentration-by-evaporation-precipitation-and-dissolution-wq_csat-wq_kdis)).

### 8.1 Precipitation and dissolution

With `wq_csat` (solubility $`C_s`$), the following is done cell by cell every
step (the precipitate is kept in the surface buildup pool $`B`$).

```math
\text{precipitation:}\quad c_q > C_s v_h \ \Rightarrow\ B \leftarrow B + (c_q - C_s v_h),\quad c_q \leftarrow C_s v_h
```

```math
\text{dissolution:}\quad c_q < C_s v_h,\ B > 0 \ \Rightarrow\
\Delta c_q = \min\!\left[(C_s v_h - c_q)\left(1 - e^{-k\,\Delta t/v_h}\right),\ B\right]
```

In a cell that has dried up ($`v_h \le`$ the limit depth dd), all the substance of the water
column moves to $`B`$. The dissolution formula is the exact solution, within the step, of the
first-order dissolution $`dC/dt = (k/v_h)(C_s - C)`$ with the mass-transfer coefficient $`k`$
(`wq_kdis`; without `wq_kdis`, $`k \to \infty`$ = instantly up to saturation. Expressing the
dissolution from a solid surface by a flux proportional to the difference from the saturation
concentration is the standard treatment of dissolution[^noyes1897]). While the depth is
constant and the precipitate is not used up, $`C(t) = C_s(1 - e^{-kt/h})`$; the formula is the
exact solution within the step, so the numerical solution agrees with it whatever the time step
(case disk of [test/wqsalt](../../../test/wqsalt/en/README.md) confirms it with Δt = 10 s).
The substance of the surface buildup pool, including what entered by buildup and settling,
dissolves as precipitate (without `wq_kdis`, settling with `f_wq_settle = 1` dissolves back in
the same step in unsaturated water). The substance of a thin water film at or below the limit
depth moves to the precipitate, so with `wq_kdis` the release is delayed in cells at the wet-dry
edge.

### 8.2 Dissolution by infiltrating water

Water soaking into the ground dissolves, on its way through the precipitate, as much as the
room up to saturation allows and carries it to the subsurface mass pool (when a groundwater
model that counts the infiltration is used).

```math
\Delta c_g = \min\!\left[(C_s - C_{inf})\,f_x\left(1 - e^{-k\,\Delta t/f_x}\right),\ B\right]
```

$`f_x`$ is the infiltration of the step and $`C_{inf}`$ the concentration of the infiltrating
water (the surface water before the infiltration; the substance of the rain reaches the surface before
the infiltration, so rain soaking into dry ground has the concentration of the rain; [§11](#11-changes-that-altered-results-for-comparing-with-earlier-versions)).
Underground, the concentration that moves with the water (lateral flow, seepage and well
pumping; §4) is $`\min(c_g/h_g,\ C_s)`$ (the part above the solubility, left when evaporation
removed water only, stays in the soil).

### 8.3 Simplifications and representative solubilities

Judging precipitation only by comparing the concentration of the water column with the
solubility, using the limit depth to judge drying up, and assuming that infiltrating water
dissolves up to saturation are simplifications of this model (our own). Representative
solubilities are about 360 g per kg of water for sodium chloride (25 °C; it changes little
with temperature)[^haynes14] and roughly 2-2.6 g per litre of water for gypsum (calcium sulfate
dihydrate; 25 °C; the value varies between sources). The concentration is the mass per volume of water, and the volume
added by the dissolved substance is not counted. In a lake that dries up, salts precipitate in
the order of increasing solubility, carbonates → gypsum → mirabilite → halite, and the
precipitate on the bed of the Aral Sea is estimated to be mostly gypsum and
mirabilite[^zavialov10]. This order and the interactions between substances are not
represented, so run a separate calculation for each substance with its own solubility.

## 9. Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default). Water quality has **no defaults for the substance
properties** because they differ by orders of magnitude between substances
(without decay, settling or partitioning the substance is a conservative
tracer). For rows with default "—" the basis column gives the sources of
representative values.

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| wq_c0 / fn_wq_c0 | 0 / — | initial concentration (mg/L); a uniform value or a map | **given** |
| wq_thalf / wq_k20 | — | half-life (day) / first-order decay coefficient (1/day) (§2) | **literature value** BOD 0.1–0.5 /day[^streeter25][^chapra97], coliforms $`\ln 10/T_{90}`$, Cs-137 11019 day, pesticides 10–60 day[^wauchope92] |
| wq_vs | — | single-phase settling velocity (m/day) (§3) | **derived** Stokes' law: clay 2 µm 0.3, silt 10 µm 8 m/day |
| wq_kd | — | partition coefficient (L/kg) (§3; needs f_suspend) | **literature value** Pb 10⁴–10⁶, Cu, Zn, Cd 10³–10⁵, Cs 10³–10⁴[^sheppard90][^iaea10][^epa99] |
| f_wq_settle | 0 | destination of settling. 0: lost, 1: surface pool | **method** 1 when combining Kd with washoff |
| f_wq_infil | 1 | accompanying infiltration. 1: dissolved, 0: stays on the surface (§4) | **method** 0 for particulates and pathogen indicators |
| wq_rg | 1 | retardation factor $`R`$ of the underground transport (§4) | **derived** $`1 + \rho_b K_d/\theta`$ ($`\rho_b`$ [kg/L], $`K_d`$ [L/kg])[^freeze79]; heavy metals and Cs 10²–10⁴ |
| wq_bd_rate / wq_bd_max / wq_bd0 | — | buildup rate (kg/ha/day), cap and initial pool (kg/ha) (§5) | **literature value** ranges of the SWMM buildup[^rossman15]; a radionuclide deposition map goes in bd0 |
| wq_wash_kr | — | raindrop washoff coefficient (1/m) | **literature value** customary value of SWMM 4.6 /in = 181 /m[^rossman16]; values obtained backwards from a street experiment are 60 to 200 /m by the grain size of the sediment (§5.1) |
| wq_wash_kf / wq_wash_tauc | — | shear washoff coefficient (1/s) and critical shear stress (N/m²) | **calibration** no universal value |
| wq_pool_frac | — (not split) | fractions of the components of the pool (up to 4; they add up to 1) (§5.2) | **calibration** no universal value; the values that match the mixed sediment of the street experiment are 0.12 for the component of 500 /m and 0.88 for that of 60 /m (§5.3) |
| wq_gwc_conc / f_wq_gwc_in | — / 1 | fixed concentration of surcharge water (mg/L), removal at inlets (§6) | **customary value** sewage 10⁵–10⁷ CFU/100 mL (table of the chapter) / **method** |
| wq_rain_conc / wq_in_conc | — | rain and boundary-inflow concentrations (mg/L) | **given** |
| wq_stage_conc / wq_stage_series | — | concentration of water entering from water-level cells (mg/L; constant / time series); clean water when omitted | **given** |
| wq_sea_conc | — | concentration of water entering the land from the sea (mg/L) | **given** the salinity of seawater is about 35 g/L |
| wq_diff | — | horizontal mixing coefficient $`D`$ (m²/s) (§7) | **calibration** transverse mixing in rivers 0.15–0.6 $`h u_*`$[^fischer79]; 0.24 measured in a straight canal[^fischer67]; lakes and the sea 0.6–100 m²/s for patch sizes of 1–100 km[^okubo71] |
| wq_disp_l | — | dispersion along the flow ÷ $`h u_*`$ (§7; dimensionless) | **literature value** 5.93 for the part due to the velocity differences over the depth[^elder59][^fischer68]; 40–800 in rivers one cell wide[^fischer68]. The limit of stability and the form for rivers one cell wide are our own |
| wq_disp_t | — | mixing across the flow ÷ $`h u_*`$ (§7; dimensionless) | **literature value** 0.15–0.6[^fischer79]; 0.24 measured in a straight canal[^fischer67]; an example measured in a river with a severe bend, 3.3[^lau81] |
| wq_csat | — | solubility (mg/L) (§8) | **literature value** sodium chloride 3.6×10⁵[^haynes14], gypsum 2–2.6×10³ |
| wq_kdis | — (instant) | mass-transfer coefficient of the dissolution of the precipitate (m/day) (§8) | **calibration** no universal value; give it to slow down hardened or covered precipitate |

**Where to look when revising the defaults**

- Take decay and partition coefficients from substance databases:
  pesticides from Wauchope et al.[^wauchope92], radionuclide Kd from the
  IAEA technical report[^iaea10] and Sheppard & Thibault[^sheppard90],
  heavy metals from the EPA review[^epa99]. Kd varies by 1–2 orders of
  magnitude with soil pH, organic matter and clay content, so pick values
  for soils like those of your basin and bracket with a low and a high
  case.
- For the buildup coefficients, start from the land-use examples of the SWMM user manual[^rossman15] and calibrate on
  local L-Q observations (event load against discharge). For the raindrop washoff coefficient, start from the value in
  the table of §5.1 closest in grain size to the sediment.
- Representative sewage concentrations and T90 values, with the unit
  conversion, are tabulated in the chapter (sewer surcharge section).

## 10. Verification cases

| Case | Content | Point |
|---|---|---|
| [test/damwq](../../../test/damwq/en/README.md) | reservoir (completely mixed) and pond | closure of the ledger and preservation of a uniform concentration (the values of the analytical solution are kept by agreement with the reference results) |
| [test/kdpart](../../../test/kdpart/en/README.md) | Kd partitioning and particulate settling | ledger closure and monotonicity with increasing Kd |
| [test/wqwash](../../../test/wqwash/en/README.md) | buildup and washoff of the surface pool, components of the pool | exact solutions of the buildup, the raindrop term and the shear term; one run equals the sum of one run per component; settling back and decay; closure of the ledger; save → restart |
| [test/gwseep](../../../test/gwseep/en/README.md) | infiltration → lateral flow → seepage | to_gw − seep = mass_gw; immobile at $`R`$ = 1e12 |
| [test/sewer_wq](../../../test/sewer_wq/en/README.md) | sanitary risk of sewer surcharge | regression that checks the chain surcharge → inundation → spreading → decay by agreement with the reference results (closure of the ledger checked by hand) |
| [test/tracer](../../../test/tracer/en/README.md) | Numerical diffusion of the first-order upwind transport | Spreading of a clean-water front D = u·Δx·(1−Cr)/2 at 1.03–1.07 times the theory, and lateral variance of a steady plume Dy = 0.29·u·Δy at 0.93 times (tolerance ±20 %) |
| [test/wqbound](../../../test/wqbound/en/README.md) | Exchange with the outside (sea cells, open edges, water-level cells) | Closure of the ledger, backflow from a water-level cell brings in water at the boundary concentration, the distributed source does not enter sea cells, save → restart bit-identical to the straight run |
| [test/wqstruct](../../../test/wqstruct/en/README.md) | Proportional transfer by structures and withdrawals | Water at 1 mg/L stays at 1 in every compartment, closure of the ledger, out_intake_g = volume of water leaving the system × concentration |
| [test/wqsalt](../../../test/wqsalt/en/README.md) | Horizontal mixing, precipitation and dissolution, sea concentration, map of the initial concentration | Variance increment = 2·D·t (also along rivers narrower than the cell), precipitation by evaporation agrees with the formula, dissolution agrees with $`C_s(1 - e^{-kt/h})`$, dissolution by infiltrating water and the cap on the subsurface concentration, closure of the ledger |
| [test/wqdisp](../../../test/wqdisp/en/README.md) | Dispersion aligned with the flow | Spreading in uniform flows in three directions agrees with the theory to 5 digits (also in the rows and columns at lateral Neumann edges); spreading along rivers one cell wide (straight, bending, diagonal); peak 10 km downstream and the one-dimensional analytical solution; range of the concentration; limit of stability; closure of the ledger; save → restart |
| [examples/street_washoff](../../../examples/street_washoff/en/README.md) | Washoff of street sediment (comparison with measurements) | Compares the discharge into the gully pots, the mass and places of the sediment left and the concentration at the inlets with a full-scale street experiment (an example; it also shows where they do not agree) |
| [examples/canal_tracer](../../../examples/canal_tracer/en/README.md) | Tracer experiment in a canal (comparison with measurements) | Compares the discharge, the water level and the concentration curves at five sections (arrival, peak, passage) with an experiment in a canal 24 m wide (an example; it also shows where they do not agree) |
| [examples/spill_intake](../../../examples/spill_intake/en/README.md) | Spill in a river with bends (comparison with the analytical solution of diffusion across stream tubes) | Checks how fast a substance entering from one bank spreads to the other, with the mixing coefficient, the numerical diffusion of the grid and the concentration at both banks down to 2 km (an example; no comparison with measurements) |
| [examples/missouri_dye](../../../examples/missouri_dye/en/README.md) | Dye test in a large, gently curving river (comparison with measurements) | Compares the distribution across the river of a dye released steadily from one point, at ten sections down to 10 km (an example; it also shows where they do not agree) |
| [test/paddy](../../../test/paddy/en/README.md) | Pools of the paddy-field tanks and the decrease in depth of plots | Exact solution of first-order decay of the tank concentration, rain substance, concentration of the two-way backflow, settling and two-phase partitioning, save → restart, closure of the ledger |

## 11. Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. As a guide when comparing with
results run earlier, the main changes in the water-quality chapter are listed (newest first). The change that takes
substances out of the system at prescribed water level cells is in the table of §8 of the
[hydraulics of structures and boundaries](hydraulics.md), and the change of the transport scheme
(`f_scalar_scheme`) in the table of §9 of the [advection term](advection.md). The development record (developer.md)
is in Japanese.

| Date | What changed | Effect on the results | Development record |
|---|---|---|---|
| 2026-12-25 | Horizontal mixing (`wq_diff`) no longer multiplies the area of the links between channel cells by the plan-area fraction (§7.2) | Runs that combine horizontal mixing with a subgrid channel width (`fn_width`). Before, the river width was counted twice, and the mixing along a river narrower than the cell was weakened by the plan-area fraction (in mixriv of test/wqsalt, the variance along rivers 2 m wide in cells of 10 m grew by 80-113 m² in 400 s; now by the theoretical 400 m²) | §237.10 |
| 2026-12-25 | Horizontal mixing (`wq_diff`) also acts at the diagonal boundary faces of a lateral Neumann edge (type 3 of the edge boundaries), and that part goes to `out_edge_g` and `in_edge_g` of the ledger (§7) | Runs with horizontal mixing and a type 3 edge in which the concentration changes in the direction along the edge (cross-shore). Before, the mixing was weaker only in the row at the edge (in w0 of [test/stageside](../../../test/stageside/en/README.md), a beach that receives water of 100 mg/L from the sea, the rows differed by 1.2 mg/L) | §240 |
| 2026-12-21 | The substance of the rain (`wq_rain_conc`, `wq_rain_series`) reaches the surface before the infiltration, and the accompanying infiltration comes before the lateral groundwater flow (§4, §8) | Runs that use a rain concentration with the accompanying infiltration (`f_wq_infil = 1`), and runs that use the accompanying infiltration with lateral groundwater flow (`f_gwlateral = 1`). Before, the substance of the rain was added after the infiltration: one step of the rain's substance was left on the dry surface after the rain stopped (1.39 g in test/evapdry), and while it rained the surface concentration was higher than the concentration of the rain. The lateral flow did not carry the substance that soaked in during the step, and the concentration of the seeping water was slightly off (in test/gwwidth, up to 4.5e-3 off the rain concentration of 1 mg/L; now 0) | §30.13 |
| 2026-12-20 | A gap in the numbering of the point- and area-source groups, a load on a group without cells, and negative values in the load and concentration time series (`wq_pt_series`, `wq_ar_series`, `wq_in_series`, `wq_rain_series`) stop the run at initialization | Such runs used to go on, leaving out the loads of the groups after a gap and of groups without cells and using the negative values as given; they now stop. With the groups renumbered without gaps and the values set to 0 or more, the results are the same as before | §187.3 |
| 2026-12-20 | A point or area source whose cells include a sea cell of the sea mask stops the run at initialization, and the distributed source (`fn_wq_map`) is not put into sea cells (sea cells hold no mass; §1) | Computations combining a distributed source with the sea mask: the mass entering through the distributed source is that of the land cells. Before, it also entered sea cells; that part was counted as an input of the ledger but never appeared in the stock, so the ledger did not close, and in runs without `wq_sea_conc` the water entering the land from the sea kept carrying that substance (in param_map.txt of test/wqbound, `in_map_g` was 6333.33 g including the 8 sea cells; now 6166.67 g for the land cells only). Runs with a point or area source on a sea cell stop (with the sea cells removed, the loads of the land cells enter as before) | §187.2 |
| 2026-12-20 | Horizontal mixing (`wq_diff`) stops at the edges of virtual walls (channel levees, seawalls, and the bunds and outlets of paddy plots), also during overflow (§7) | Computations combining horizontal mixing with virtual walls. Before, mixing acted between the wet cells on the two sides of a wall even in still water below the crest, and the substance crossed the wall (in mixbank, mixsea and mixplot of test/wqsalt, the concentration outside the wall after 2 h was 0.125 mg/L; now 0) | §187.1 |
| 2026-12-17 | The segment-inflow concentration (`wq_in_conc`, `wq_in_series`) enters from the first step of a run, and in the first step after a restart the segment-inflow concentration and the boundary concentration of water-level cells take the value at the saved time (§1) | Runs that use the segment-inflow concentration, and runs restarted with the boundary concentration of water-level cells given as a time series (`wq_stage_series`). Before, clean water entered through the segment inflows in the first step of a run and in the first step after a restart, and a time-series boundary concentration took the value at the start time in the first step after a restart (in param.txt of test/wqbound, `in_edge_g` was 3599.5 g, 0.5 g short; saving at 1800 s and restarting left the surface mass at 3600 s 0.31 g below the straight run) | §30.11 |
| 2026-11-04 | Structures and withdrawals (pumps, culverts and diversions, sinks of internal sources, pumps drawing from ponds and from the conduit layer, well pumping) carry the same fraction of the substance as of the water they take, at the concentration of the intake source (§6; [transfer by structures and withdrawals in the chapter](wq.md#transfer-by-structures-and-withdrawals)) | Runs that combine water quality with structures or withdrawals. Before, only the water moved and the substance stayed on the intake side (the intake cell and the groundwater of the well cell became more concentrated, and clean water went to the destination; in the 1 mg/L compartments of test/wqstruct, the intake cell of an out-of-domain pump reached 9.6 mg/L and the groundwater of the well cell 2.44 mg/L) | §30.10 |
| 2026-10-22 | The substance of the initial concentration (`wq_c0`) is not placed in sea cells, and sea cells are left out of the first-order decay and of the sum of the current surface mass (`mass_surface_g`) (water entering the land from the sea is clean; [how loads are given in the chapter](wq.md#how-loads-are-given-superposable)) | Runs that combine an initial concentration with a sea mask. Before, the substance in sea cells was not reduced by transport, and water entering the land from the sea kept carrying the substance at a constant concentration (in test/tide with `wq_c0 = 100` added, the initial mass was 2.205e6 g for 441 cells including the sea cells; now 2.1e6 g for the land cells only) | §30.8 |
| 2026-08-26 | The released water of dams and lakes carries the completely mixed concentration $`M/V`$, the substance of the water absorbed by retention ponds moves to the pond pool, and the subsurface substance moves with the lateral groundwater flow and returns to the surface with seepage (§4, §6). The subsurface pool field `Cg` is given per geometric area, and a `seep_g` column is added after `to_gw_g` in wq.csv | Runs that combine water quality with dams and lakes, retention ponds or lateral groundwater flow. Before, the released water was clean, the substance of the water absorbed by ponds stayed on the surface, and the subsurface substance did not move from where it infiltrated. The values of `Cg` change in cells where the building porosity or the channel-width factor is not 1. The columns after `seep_g` in wq.csv shift by one | §30.5, §30.7 |

The § numbers of the development record are sections of docs/developer.md.

## References

[^streeter25]: Streeter, H. W. and Phelps, E. B. (1925): A study of the pollution and natural purification of the Ohio River. *Public Health Bulletin*, 146, U.S. Public Health Service.
[^chapra97]: Chapra, S. C. (1997): *Surface Water-Quality Modeling*. McGraw-Hill. (standard textbook for decay, die-off and settling)
[^wauchope92]: Wauchope, R. D., Buttler, T. M., Hornsby, A. G., Augustijn-Beckers, P. W. M. and Burt, J. P. (1992): The SCS/ARS/CES pesticide properties database for environmental decision-making. *Rev. Environ. Contam. Toxicol.*, 123, 1–155.
[^sheppard90]: Sheppard, M. I. and Thibault, D. H. (1990): Default soil solid/liquid partition coefficients, Kds, for four major soil types: a compendium. *Health Phys.*, 59, 471–482.
[^iaea10]: IAEA (2010): Handbook of Parameter Values for the Prediction of Radionuclide Transfer in Terrestrial and Freshwater Environments. *Technical Reports Series*, 472.
[^epa99]: US EPA (1999): Understanding Variation in Partition Coefficient, Kd, Values. EPA 402-R-99-004A.
[^freeze79]: Freeze, R. A. and Cherry, J. A. (1979): *Groundwater*. Prentice-Hall. (retardation factor of linear equilibrium sorption)
[^rossman15]: Rossman, L. A. (2015): Storm Water Management Model User's Manual Version 5.1. US EPA, EPA/600/R-14/413b. (buildup–washoff)
[^rossman16]: Rossman, L. A. and Huber, W. C. (2016): *Storm Water Management Model Reference Manual, Volume III – Water Quality*. US EPA, EPA/600/R-16/093. (origin of the exponential washoff, the assumption behind the customary value 4.6 /in, the theoretical values of Sonnen (1980), and the guide for the exponent)
[^naves20]: Naves, J., Anta, J., Suárez, J. and Puertas, J. (2020): Hydraulic, wash-off and sediment transport experiments in a full-scale urban drainage physical model. *Scientific Data*, 7, 44. doi:10.1038/s41597-020-0384-z (the full-scale street experiment; data published under CC BY 4.0)
[^egodawatta07]: Egodawatta, P., Thomas, E. and Goonetilleke, A. (2007): Mathematical interpretation of pollutant wash-off from urban road surfaces using simulated rainfall. *Water Res.*, 41(13), 3025–3031. (an upper limit of the fraction that can be washed off; the text of the paper has not been read, and this is based on its abstract and the citation in Muthusamy et al. 2018)
[^muthusamy18]: Muthusamy, M., Tait, S., Schellart, A., Beg, M. N. A., Carvalho, R. F. and de Lima, J. L. M. P. (2018): Improving understanding of the underlying physical process of sediment wash-off from urban road surfaces. *J. Hydrol.*, 557, 426–433. (experiment on 1 m² of road surface; the upper limit of the fraction changes with the rain intensity and the slope)
[^moe_bath]: Ministry of the Environment of Japan: Criteria for judging the water quality of bathing areas (in Japanese). <https://www.env.go.jp/content/000406324.pdf> (E. coli counts are judged by the maximum of the measured values; the table gives the classes quality AA, A, B (suitable), C (acceptable) and unsuitable. Measured by JIS K0102-5 5.6.2. Checked on 2026-12-20)
[^fischer79]: Fischer, H. B., List, E. J., Koh, R. C. Y., Imberger, J. and Brooks, N. H. (1979): *Mixing in Inland and Coastal Waters*. Academic Press. (transverse mixing coefficient of rivers; the book itself was not checked, the values are from citations in later literature)
[^fischer67]: Fischer, H. B. (1967): Transverse mixing in a sand-bed channel. *U.S. Geological Survey Professional Paper*, 575-D, D267–D272. <https://pubs.usgs.gov/pp/0575d/report.pdf> (the Atrisco Feeder Canal, about 0.6 m deep and 18 m wide)
[^fischer68]: Fischer, H. B. (1968): Methods for predicting dispersion coefficients in natural streams, with applications to lower reaches of the Green and Duwamish Rivers, Washington. *U.S. Geological Survey Professional Paper*, 582-A. <https://pubs.usgs.gov/pp/0582a/report.pdf> (citation of Elder's value, range of the dispersion coefficients of natural rivers, the initial period before complete mixing)
[^lau81]: Lau, Y. L. (1981): Dispersion coefficient for natural streams. *National Water Research Institute, Environment Canada* (manuscript). <https://publications.gc.ca/collections/collection_2021/eccc/en36-539/En36-539-89-1981-eng.pdf> (transverse mixing coefficients and sinuosity of five river reaches in Canada; the value for the severe bend of the Missouri River is that of Sayre and Yeh 1973, quoted there)
[^yotsukura70]: Yotsukura, N., Fischer, H. B. and Sayre, W. W. (1970): Measurement of mixing characteristics of the Missouri River between Sioux City, Iowa, and Plattsmouth, Nebraska. *U.S. Geological Survey Water-Supply Paper*, 1899-G. <https://pubs.usgs.gov/wsp/1899g/report.pdf> (dye released at a constant rate, with the concentration measured across the river in 10 sections down to 10 km; the coefficient is accurate to about ±20 %)
[^elder59]: Elder, J. W. (1959): The dispersion of marked fluid in turbulent shear flow. *J. Fluid Mech.*, 5, 544–560. (dispersion due to the velocity differences over the depth; from the abstract and the citation in Fischer 1968)
[^godfrey70]: Godfrey, R. G. and Frederick, B. J. (1970): Stream dispersion at selected sites. *U.S. Geological Survey Professional Paper*, 433-K. <https://pubs.usgs.gov/pp/0433k/report.pdf> (tests 8 and 9 in the Coachella Canal)
[^chagdali21]: Chagdali, E. M., Goeury, C., Fontaine, J., Secher, M., Erpicum, S., Dewals, B. and El Kadi Abderrezzak, K. (2021): Two and three-dimensional numerical modelling of flow patterns in shallow rectangular reservoirs. *TELEMAC User Conference 2021*. <https://orbi.uliege.be/bitstream/2268/308762/1/24_TUC_2021_EL_MEHDI_CHAGDALI.pdf> (defaults of the Elder option of TELEMAC-2D)
[^mignot23]: Mignot, E., Riviere, N. and Dewals, B. (2023): Formulations and diffusivity coefficients of the 2D depth-averaged advection-diffusion models: a literature review. *Water Resources Research*, 59(12), e2023WR035053. doi:10.1029/2023WR035053 <https://orbi.uliege.be/bitstream/2268/308992/1/Mignot_2023.pdf> (review of how the mixing and dispersion coefficients of depth-averaged computations are given)
[^zhao21]: Zhao, Y., Liu, Z., Zhang, P., Galindo-Torres, S. A. and Li, S. Z. (2021): A data-based comparative review and AI-driven symbolic model for longitudinal dispersion coefficient in natural streams. arXiv:2106.11026. <https://arxiv.org/abs/2106.11026> (empirical formulas compared with 660 sets of measurements. Fischer's formula is No. 5 in Table 2, its results are in Table 6. We read the index of agreement as the share of values whose ratio to the measurement has a common logarithm within ±0.3)
[^weickert98]: Weickert, J. (1998): *Anisotropic Diffusion in Image Processing*. Teubner, Stuttgart. <https://www.mia.uni-saarland.de/weickert/Papers/book.pdf> (condition for non-negative weights on 3 × 3 cells; Eqs. 3.35 and 3.36)
[^sharma07]: Sharma, P. and Hammett, G. W. (2007): Preserving monotonicity in anisotropic diffusion. *J. Comput. Phys.*, 227(1), 123–142. <https://arxiv.org/abs/0707.2616> (central differences of a diffusion that depends on the direction produce negative values; the remedy by limiting the flux)
[^okubo71]: Okubo, A. (1971): Oceanic diffusion diagrams. *Deep-Sea Res.*, 18, 789–802. (empirical law between the size of the patch and the apparent diffusivity; the original was not checked)
[^noyes1897]: Noyes, A. A. and Whitney, W. R. (1897): The rate of solution of solid substances in their own solutions. *J. Am. Chem. Soc.*, 19, 930–934. (the rate of dissolution is proportional to the difference from the saturation concentration)
[^haynes14]: Haynes, W. M. (ed.) (2014): *CRC Handbook of Chemistry and Physics*, 95th ed. CRC Press. (solubility of inorganic compounds in water; sodium chloride 36.0 g per 100 g of water at 25 °C)
[^zavialov10]: Zavialov and Zavialov (2010): estimate of the amount of precipitate on the bed of the Aral Sea. Abstract EGU2010-15141 of the EGU General Assembly 2010 (<https://meetingorganizer.copernicus.org/EGU2010/EGU2010-15141.pdf>; checked on 2026-11-28 through the summary of a web search result; the text itself was not read).
