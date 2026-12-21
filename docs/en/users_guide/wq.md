# Water Quality and Load Runoff (&list_wq)

> English mirror of docs/users_guide/wq.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

Handles load input, advective transport, decay, settling,
infiltration entrainment, Kd two-phase partitioning, and transport
through groundwater of a single substance. Usable for runoff analyses
of pollutant loads, radionuclide migration, basin-scale heavy-metal
transport, tracer experiments, and so on. Substances that evaporation
concentrates, such as salt, are handled by adding horizontal mixing, a
solubility and the dissolution of the precipitate
([concentration by evaporation, precipitation and dissolution](#concentration-by-evaporation-precipitation-and-dissolution-wq_csat-wq_kdis)).
Enable it with `fn_wq`. The
equations of each process and the sources of the representative values are
in [Water-quality models](wq_models.md).

**Contents**

- [Substance properties](#substance-properties)
- [How loads are given (superposable)](#how-loads-are-given-superposable)
- [Single-phase settling (wq_vs)](#single-phase-settling-wq_vs)
- [Horizontal mixing (wq_diff)](#horizontal-mixing-wq_diff)
- [Concentration by evaporation, precipitation and dissolution (wq_csat, wq_kdis)](#concentration-by-evaporation-precipitation-and-dissolution-wq_csat-wq_kdis)
- [Two-phase partitioning of sorbing substances (Kd; e.g. heavy metals)](#two-phase-partitioning-of-sorbing-substances-kd-eg-heavy-metals)
- [Transport through groundwater (infiltration → lateral flow → seepage)](#transport-through-groundwater-infiltration--lateral-flow--seepage)
- [Reservoirs and retention ponds](#reservoirs-and-retention-ponds)
- [Combination with paddy-field storage](#combination-with-paddy-field-storage)
- [Transfer by structures and withdrawals](#transfer-by-structures-and-withdrawals)
- [Surface buildup + washoff (nonlinear L-Q)](#surface-buildup--washoff-nonlinear-l-q)
- [Sanitary risk of sewer surcharge (with the conduit continuum layer)](#sanitary-risk-of-sewer-surcharge-with-the-conduit-continuum-layer)
- [Output and monitoring](#output-and-monitoring)
- [Tests and examples](#tests-and-examples)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)

```
&list_wq
  wq_c0 = 0.0                    ! initial concentration (mg/L)
  wq_thalf = 8.0                 ! half-life of 8 days (example: I-131)
  ! point source: 2 g/s from cell (50,60)
  wq_pt_cell(:,1,1) = 50, 60
  wq_pt_load(1) = 2.0
/
```

The minimal input to "just try it" is **fn_wq with one initial
concentration or one load** (without decay, settling or partitioning the
substance is a conservative tracer = extent and dilution).

How to read the results is summarized in [Output and
monitoring](#output-and-monitoring) at the end of this page (the
concentration field C, the subsurface pool field Cg, the surface buildup
pool field B, the mass budget ledger `result/wq.csv`, and the probe /
transect columns). Each feature section below also ends with a short note
on just the outputs that concern that feature.

```
&list_wq
  wq_c0 = 100.0                  ! a 100 mg/L tracer on the initial water everywhere
/
```

![Substance budget of water quality (surface water, groundwater pool, buildup pool, reservoirs)](../../figs/wq_budget_en.svg)

(a) Main pathways by which a single substance enters surface water and moves
to the buildup pool, groundwater, storage-type dams/lakes and retention ponds.
Orange arrows are external inputs, blue arrows transfer mass out of surface
water into stores, green arrows return it to the surface, and the grey dashed
arrow removes mass from the tracked stores. Sewer surcharge is a fixed-
concentration input; it does not return mass transported through pipes from
inlets. First-order decay acts in all five stores shown.

(b) Single-phase settling with `wq_vs` and dissolved/particulate partitioning
with `wq_kd` are mutually exclusive. Convert Kd from the input unit L/kg to
m³/kg. Both treatments use `f_wq_settle` to select the destination. (c) explains
the ledger: `settle_g` also counts transfers into the buildup pool, and
`to_dam_g` combines capture by storage-type and fixed-level lakes. Do not
double-count internal transfers as losses from the whole system.

The `_g` names are mass columns [g] in `result/wq.csv`. Concentration `C`
[mg/L] and `mass_surface_g` (current total surface mass [g]) are different
quantities. Outflow to sea cells, the exchange through open edges and the
exchange with water-level cells are recorded in the trailing columns
`out_sea_g`, `out_edge_g`, `in_edge_g`, `out_stage_g` and `in_stage_g`, and
the mass taken out of the system by withdrawals (pumps without an outlet,
out-of-domain diversions, sinks of internal sources and well pumping) in the
last column `out_intake_g`. There is no separate column for the budget
residual (see "Output and monitoring").

## Substance properties

Equations of decay, settling, partitioning, mixing and precipitation and the sources of the representative values: [supplement](wq_models.md) §2–§4, §7–§9.

| Parameter | Default | Meaning |
|---|---|---|
| f_wq | 1 | 0 temporarily disables while keeping the file |
| wq_c0 | 0 | Initial concentration (mg/L, uniform) |
| fn_wq_c0 | "" | Map file of the initial concentration (mg/L). Exclusive with wq_c0 ("Initial concentration" below) |
| wq_thalf / wq_k20 | - | Decay: half-life (day) or first-order decay coefficient (1/day). Mutually exclusive |
| wq_vs | — | Settling velocity (m/day). Single-phase treatment of total mass; mutually exclusive with wq_kd. Select the destination with f_wq_settle |
| wq_kd | - | Equilibrium partition coefficient (L/kg). Two-phase dissolved/particulate partitioning (below; requires f_suspend) |
| wq_diff | — | Horizontal mixing coefficient (m²/s). Adds a diffusion proportional to the concentration difference between wet cells ("Horizontal mixing" below). No mixing when omitted |
| wq_csat | — | Solubility (mg/L). The excess, and the substance of cells that dry up, precipitate into the surface buildup pool and dissolve into unsaturated water ("Concentration by evaporation, precipitation and dissolution" below). No upper limit on the concentration when omitted |
| wq_kdis | — | Mass-transfer coefficient of the dissolution of the precipitate (m/day). Needs wq_csat. When omitted, precipitate touched by water dissolves instantly up to saturation |
| f_wq_settle | 0 | Destination of settling. 0: lost to the riverbed, 1: to the surface buildup pool (resuspension cycle) |
| f_wq_infil | 1 | Behavior at infiltration. 0: remains on the surface (for particulate substances), 1: entrained at the current concentration into the subsurface pool (for dissolved substances) |
| wq_rg | 1 | Retardation factor R (>= 1) for subsurface transport. Reduces the effective concentration of groundwater advection and seepage return to 1/R (see "Transport through groundwater" below). Specifying it explicitly requires f_wq_infil=1 (combining it with 0 is stopped at initialisation with an error) |

**Representative values by substance (a starting point)** - because
water-quality properties differ by orders of magnitude between
substances, ENCflow sets no defaults (with no decay, settling or
partitioning the substance runs as a conservative tracer) and lists
representative values instead. All of them span 1-2 orders of
magnitude, so bracketing with a low and a high case is the practical
approach (sources in developer.md §66).

| Substance type | Decay | Settling / partitioning | Subsurface | Notes |
|---|---|---|---|---|
| Conservative tracer (salinity, dye, turbidity index) | none | none | f_wq_infil=1, wq_rg=1 | Extent and dilution; the first thing to run |
| Salt (sodium chloride; lakes, reclaimed land and irrigated fields concentrated by evaporation) | none | wq_csat 3.6e5 mg/L (about 360 g dissolve in 1 L of water). Omit wq_kdis (dissolves at once when wetted) | f_wq_infil=1, wq_rg=1 | Give the mixing of lakes and bays with wq_diff. Seawater is about 35 g/L (wq_sea_conc). See "Concentration by evaporation, precipitation and dissolution" below |
| Sparingly soluble salts (gypsum and the like) | none | wq_csat 2–3e3 mg/L (gypsum roughly 2-2.6 g/L) | same as above | Precipitates early during evaporation, and dissolves only up to the saturation concentration when the water returns |
| Coliforms / pathogen indicators (sewer surcharge, CSO) | wq_k20 1-5 /day (T90 0.5-2 days; fast in sunny summer, slow in cloudy / winter conditions) | none (wq_kd 1e3-1e4 to see attachment to turbidity) | f_wq_infil=0 (stays on the surface) | Concentrations in "Sanitary risk of sewer surcharge" below |
| Organic pollution (BOD), ammonia | wq_k20 0.1-0.5 /day (Streeter-Phelps deoxygenation coefficient) | none | f_wq_infil=1 | Dissolved oxygen is not solved |
| Nutrients (nitrate), dissolved salts | none to 0.01 /day | none | f_wq_infil=1, wq_rg=1 | Returns through groundwater seepage |
| Turbidity / SS (particulate) | none | wq_vs 0.5-10 m/day (clay 2 um 0.3, silt 10 um 8; Stokes) | f_wq_infil=0 | f_wq_settle=1 for the resuspension cycle |
| Heavy metals (Zn, Cu, Pb; mainly particulate) | none | wq_kd 1e3-1e5 L/kg (Zn 1e3, Cu 3e3, Pb 1e4-1e5; requires f_suspend) | f_wq_infil=1, wq_rg 1e2-1e4 | Two-phase partitioning (below) |
| Radiocesium (Cs-137) | wq_thalf 11019 day (30.17 yr) | wq_kd 1e3-1e4 L/kg (strong sorption to clay; requires f_suspend) | f_wq_infil=1, wq_rg 1e3-1e4 (R = 1 + rho_b Kd / theta) | Long-term catchment behavior |
| Pesticides, dissolved organics | wq_thalf 10-60 day | wq_kd 1-100 L/kg (Koc x organic-carbon fraction) | f_wq_infil=1, wq_rg 2-100 | Degradation rate depends on temperature and radiation |

**Outputs for this section**: the cumulative mass lost by decay is the `decay_g` column of `wq.csv`, by settling the `settle_g` column. The concentration field `C0001...` (mg/L) is the value after decay and settling and, with Kd partitioning, the sum of the dissolved and particulate phases ([Output and monitoring](#output-and-monitoring)).

## How loads are given (superposable)

The input paths are **superposed**, not mutually exclusive (they can
be combined, e.g. background load + specific sources). The cell set of
each group can also be given by file (`fn_wq_pt_cell`, `fn_wq_ar_cell`;
one cell per line as "i j"; exclusive with inline entry), and cell
coordinates (i, j) are **1-based** (beware of 0-based GIS numbering;
see [the coordinate systems chapter](coordinates.md)). Times in the
load and concentration time series are **elapsed days** from t=0.

**Point sources (outfalls etc.)** - cell group + load (g/s, total over
the group)

```
  wq_pt_cell(:,1,1) = 50, 60          ! cells of group 1
  wq_pt_load(1) = 2.0                 ! constant load (g/s)
  !wq_pt_series(:,1,1) = 0.0, 2.0     ! or a time series (elapsed days, g/s)
```

**Diffuse sources (farmland etc.)** - cell group + unit load
(kg/ha/day)

```
  wq_ar_cell(:,1,1) = ...
  wq_ar_load(1) = 0.5                 ! constant unit load (kg/ha/day)
  !wq_ar_series(:,1,1) = 0.0, 0.5     ! or a time series (elapsed days, kg/ha/day)
```

**Distributed diffuse source (unit loads by land use)** - a cell-wise
distribution over the whole domain

| Parameter | Default | Meaning |
|---|---|---|
| fn_wq_map | "" | Distribution file of unit loads (kg/ha/day) |
| wq_map_factor | 1 | Multiplier on the distribution (for calibration) |
| f_wq_map | 0 | Interpretation of the distribution. 0: injected directly into surface water, 1: buildup rate into the surface buildup pool |

**Rainfall concentration (wet deposition)** - domain-wide input as
"rainfall reaching the surface x concentration": `wq_rain_conc`
(constant, mg/L) or `wq_rain_series` (elapsed days, mg/L). Like the rain water, the substance
of the rain reaches the surface before the infiltration, so rain soaking into the ground carries
the substance at the concentration of the rain ([Changes that altered results](wq_models.md#11-changes-that-altered-results-for-comparing-with-earlier-versions)).

**Boundary inflow concentration** - per segment-inflow number of
[Boundary conditions](boundary.md), `wq_in_conc(n)` (constant) or
`wq_in_series(:,:,n)` (time series). Each step takes the concentration at the start
time of that step (the start time of the run for the first step, and the saved time for
the first step after a restart;
[Changes that altered results](wq_models.md#11-changes-that-altered-results-for-comparing-with-earlier-versions)).

**Boundary concentration of water-level cells** - the water-level (stage)
cells of [Boundary conditions](boundary.md) are outside water for the
substance (the same as the sea cells of the sea mask). Substance that flows
into a water-level cell leaves the system, and water entering from a
water-level cell carries the concentration `wq_stage_conc(n)` (constant) or
`wq_stage_series(:,:,n)` (time series = days elapsed, mg/L), per number of
the water-level cell group (the timing is the same as for the boundary inflow
concentration). When omitted, it is clean water (concentration 0). Use it to give the concentration of water entering through a backwater
or tidal boundary (that of a downstream lake or of the sea, for example).

**Concentration of water entering from the sea** - the sea cells of the sea mask of
[Tide and sea level](tide.md) hold no mass, and by default water entering the land from the
sea is clean. With `wq_sea_conc` (mg/L), the water that enters the land from sea cells with a
flood tide, a storm surge or a tsunami carries that concentration (about 35000 for the
salinity of seawater). Substance that left to the sea stays out of the system (water that
left with the ebb enters again with the given concentration at the next flood). Horizontal
mixing (wq_diff) does not act towards sea cells. Groundwater does not exchange water with
sea cells, so this concentration only affects water that enters over the surface.

**Initial concentration** - a uniform value is given by `wq_c0`, values that differ by place
by the map file `fn_wq_c0` (mg/L; the same format and orientation as the terrain); give one
of the two. The initial water (the depth of the initial condition) carries that concentration.
Use it, for example, to put a salt lake and fresh rivers in one run. Nothing is placed on sea
cells.

**Outputs for this section**: the cumulative input of each route is recorded in the `in_point_g` (point), `in_area_g` (area), `in_map_g` (distributed) and `in_rain_g` (rain concentration) columns of `wq.csv`. Input through boundary inflow concentrations is recorded in the `in_edge_g` column, together with inflow through side-Neumann edges, and the inflow from water-level cells in the `in_stage_g` column. The inflow from the sea is recorded in the `in_sea_g` column, which is added at the end only in runs that specify `wq_sea_conc`. The spreading after input is seen in the concentration field `C0001...` ([Output and monitoring](#output-and-monitoring)).

## Single-phase settling (wq_vs)

Equation: [supplement](wq_models.md#3-settling).

`wq_vs` [m/day] applies settling to the total substance mass in surface water.
The implementation converts it to `v_s = wq_vs / 86400` [m/s] and removes
the fraction `min(v_s × Δt / v_h, 1)` of the column mass cq per step.
Here v_h is the section-equivalent rectangular water depth; no settling is
applied when it is at or below the dry threshold.

`f_wq_settle=0` removes mass to the untracked bed; `1` transfers it to the
surface buildup pool. `settle_g` records cumulative settling for either
destination. With destination 1, this is an internal transfer and must not
be added as a system loss when checking the combined mass in all stores.
Specifying `wq_kd` at the same time is an error.

**Outputs for this section**: the cumulative settled mass is the `settle_g` column of `wq.csv`. With `f_wq_settle=1` the settled mass moves to the surface buildup pool, so it also appears in the pool field `B0001...` (kg/ha) and the `mass_pool_g` column ([Output and monitoring](#output-and-monitoring)).

## Horizontal mixing (wq_diff)

Equation and the sources of the guide values: [supplement](wq_models.md#7-horizontal-mixing).

With advection alone, the substance only moves with the water and does not mix with the
neighbouring water (dense water far from an inflow is merely pushed along by the fresh water).
With `wq_diff` [m²/s], a diffusive flux proportional to the concentration difference is added
between wet cells (mixing coefficient D). Use it to represent, with one coefficient, the
horizontal mixing by wind and eddies in lakes, bays and wide rivers.

- It does not act towards dry cells, the virtual walls of levees, the sea cells of the sea
  mask, or the outside of the domain (a face that passes no water passes no substance).
- A uniform concentration stays uniform, and mass is conserved. The ledger columns do not
  change (a transfer within the surface).
- It is explicit, so D has an upper limit set by the time step (D ≤ about 0.35 Δx²/Δt on
  the default square grid). A larger value stops at initialization and the limit is printed.
- The value is a calibrated quantity. Guide values: transverse mixing in rivers is
  0.15–0.6 × depth × shear velocity (straight channels to gently meandering natural rivers);
  horizontal mixing in lakes and the sea grows with the size of the patch, about 0.6 m²/s at
  1 km, 8 m²/s at 10 km and 100 m²/s at 100 km (sources in the supplement).
- When computing with [time compression](time.md#time-compression-long-term-water-and-salt-balances), multiply D by the same factor.

**What it cannot do, and limits of accuracy**

- Wind-driven currents and density-driven circulation themselves are not solved. The speed of
  mixing is given data, uniform over the domain (differences by place, depth or velocity
  cannot be given).
- On links that involve cells with a subgrid channel width or a cross-section shape, or cells
  whose building porosity is below 1, the open fraction of the link is estimated by the
  smaller of the plan-area fractions and porosities of the two sides (a rough guide).
- Numerical diffusion remains even with the default transport scheme (per-link MUSCL), so a
  small D is buried in it (compare with the estimate in [supplement](wq_models.md) §1).

Examples: [test/wqsalt](../../../test/wqsalt/en/README.md) (the variance of a substance in still
water grows as 2·D·t), [examples/terminal_lake](../../../examples/terminal_lake/en/README.md)
(the salinity distribution of a lake with and without mixing).

**Outputs for this section**: the concentration field `C0001...`. The adopted D and the stability number (1 or less) are printed at the start of the run ([Output and monitoring](#output-and-monitoring)).

## Concentration by evaporation, precipitation and dissolution (wq_csat, wq_kdis)

Equations and the sources of the representative values: [supplement](wq_models.md#8-concentration-by-evaporation-precipitation-and-dissolution).

[Evapotranspiration](forcing.md) removes water only, so the substance of the water column
stays and its concentration rises (no setting needed). Without `wq_csat`, the concentration
has no upper limit, the substance of a cell that dries up stays there as the column amount of
the water column (it does not appear in the concentration field C; check the cq column of a
probe and the ledger), and all of it dissolves instantly when water returns.

With `wq_csat` (solubility, mg/L), the part that cannot stay dissolved is kept as a
**precipitate** in the [surface buildup pool](#surface-buildup--washoff-nonlinear-l-q) (field
B) and dissolved when water returns.

- **Precipitation**: in a wet cell, the excess of the concentration over the solubility moves
  to the pool. In a cell that has dried up (depth at or below the limit depth dd), all the
  substance of the water column moves to the pool.
- **Dissolution**: where a cell with precipitate has unsaturated water, it dissolves. Without
  `wq_kdis`, it dissolves instantly up to saturation (or until the precipitate is used up).
  With `wq_kdis` (mass-transfer coefficient k [m/day]), the concentration of water of depth h
  approaches saturation as dC/dt = (k/h)(Csat − C) (time constant h/k).
- **Infiltrating water**: water soaking into the ground (rain, ponded water) dissolves the
  precipitate up to saturation and carries it to the subsurface mass pool (with
  f_wq_infil = 1; the path by which the precipitate of dry ground enters the soil with rain).
- **Groundwater**: the concentration that moves with groundwater (lateral flow, seepage, well
  pumping) is capped at the solubility. The part above the solubility, left when evaporation
  removed water only, stays in the soil and does not move.

The distribution of the substance left on an exposed lake bed or a dried-up field is seen in
the field `B0001...` (kg/ha).

**How to give easy and hard dissolution** - the difference between substances is given by the
solubility, and the difference in the state of the precipitate (hardened or covered) by
`wq_kdis`. Run one calculation per substance (a single substance). The concentration is the
mass per volume of water and the volume added by the dissolved substance is not counted, so
give the solubility as the amount that dissolves in 1 L of water.

| Target | wq_csat | wq_kdis | When water returns |
|---|---|---|---|
| Sodium chloride (halite) | 3.6e5 mg/L | omit | Dissolves at once where wetted; the salinity of the water jumps and then dilutes |
| Gypsum | 2–3e3 mg/L | omit | The water stays capped at the saturation concentration (roughly 2-2.6 g/L) and the precipitate remains for a long time |
| Hardened or covered precipitate | value of the substance | 1e-4–1e-2 m/day (calibrated) | Dissolves with a time constant of 100 days to 30 years in water 1 m deep |

**What it cannot do, and limits of accuracy**

- Reactions between substances, the order of precipitation (carbonates → gypsum → halite and
  so on), the change of solubility by other ions, and the change of solubility with
  temperature (mirabilite precipitating in winter, for example) are not represented. The
  solubility is a single constant.
- The concentration does not act on the flow (the sinking and stratification of dense water,
  and the reduction of evaporation by salinity, are not represented). Seawater and fresh
  water separated by density are the task of the [fresh-salt two-layer model](salt.md).
- Evapotranspiration acts after the water-quality step, so the output concentration can exceed
  the solubility by the evaporation of one step.
- The subsurface mass pool is one fully mixed soil layer, separate from the precipitate on the
  surface (B). Substance in soil under water returns to the surface only with water
  overflowing from the saturated soil layer (seepage); release by diffusion from the sediment
  is not represented. The dissolution rate (wq_kdis) is not applied to the subsurface pool.
- The scattering of the precipitate by wind (salt dust) and its burial by sediment are not
  represented.
- The surface buildup pool is shared with buildup (wq_bd_*), washoff (wq_wash_*) and the
  settling destination (f_wq_settle = 1); used together they enter the same pool. It cannot
  be combined with two-phase partitioning `wq_kd` (stops at initialization). It does not act
  inside the fully mixed pools of dams and lakes, retention ponds, or the tanks of paddy-field
  dams.
- The boundary concentration of water-level cells and the concentration of water entering
  from the sea must not exceed the solubility (stops at initialization otherwise).

Examples: [test/wqsalt](../../../test/wqsalt/en/README.md) (evaporation → precipitation →
drying up, instantaneous dissolution and dissolution with a rate, dissolution by infiltrating
water and the cap on the subsurface concentration),
[examples/terminal_lake](../../../examples/terminal_lake/en/README.md) (the shrinking of a lake
whose inflow decreased, the rise of its salinity, the salt left on the exposed bed, and how it
dissolves when the level recovers),
[examples/irrigation_salt](../../../examples/irrigation_salt/en/README.md) (salt accumulating in
the soil of an irrigated field and the effect of a drain).

**Outputs for this section**: the precipitate field `B0001...` (kg/ha), `mass_pool_g` of `wq.csv` (current mass of the precipitate), and the columns `precip_g` (cumulative precipitation) and `dissol_g` (cumulative dissolution, including the part that infiltrating water dissolved and carried underground), which are added at the end only in runs that specify `wq_csat` ([Output and monitoring](#output-and-monitoring)).

## Two-phase partitioning of sorbing substances (Kd; e.g. heavy metals)

Dissolved fraction, particulate settling and sources of Kd: [supplement](wq_models.md#3-settling).

Substances that sorb strongly onto suspended sediment, such as heavy
metals, are treated as an equilibrium two-phase (dissolved +
particulate) substance when `wq_kd` (equilibrium partition
coefficient, L/kg) is given. [Suspended sediment](geomorph.md)
(`f_suspend`) is required (the partitioning needs a sediment
concentration; without it the run stops with an error).

At each step and cell, use `Kd_SI = 10⁻³ × wq_kd` [m³/kg] and the
suspended-sediment mass concentration `Css = ρs × hs / v_h` [kg/m³] to obtain
the dissolved fraction `fd = 1/(1 + Kd_SI × Css)`. The product Kd_SI × Css is
dimensionless; convert the L/kg input before using it in this expression.
Cells without suspended sediment have fd=1 (entirely dissolved).

- **infiltration**, with `f_wq_infil=1`, entrains only the dissolved fraction fd into the
  ground (the particulate fraction does not enter the soil; it is
  filtered out at the surface and remains there),
- **settling** removes the particulate fraction (1 − fd) at the
  **same settling velocity as the suspended sediment** (`wq_vs` is no
  longer needed; specifying both is an error). The destination is
  `f_wq_settle`, and **1 (the surface buildup pool) is recommended** —
  combined with shear washoff (`wq_wash_kf`) it closes the cycle of
  resuspension during floods and bed accumulation during low flow.
- Advection carries the total mass with the water (dissolved and
  suspended particles move at the same velocity; the phases differ
  only vertically).

Kd varies by orders of magnitude with the substance, the sediment and
the water chemistry (pH etc.). Literature orders of magnitude are
roughly Pb: 10⁴–10⁶, Cu/Zn/Cd: 10³–10⁵, As: 10¹–10³ L/kg, but
**back-calculating from observed particulate/dissolved ratios in the
target basin is more reliable**. Sorption retardation in groundwater
is given separately by `wq_rg` (below).

Worked example: [test/kdpart](../../../test/kdpart/en/README.md) (a suspended-
sediment dam break plus a point source, with built-in checks of the
ledger closure and the monotonic response to increasing Kd).

**Outputs for this section**: the concentration field `C0001...` is the sum of the dissolved and particulate phases (there is no per-phase field). Particulate settling goes to the `settle_g` column; only the dissolved phase infiltrates, so the transfer to the subsurface is followed with the `to_gw_g` column and the subsurface pool field `Cg0001...` (needs `f_out_hg=1`) ([Output and monitoring](#output-and-monitoring)).

## Transport through groundwater (infiltration → lateral flow → seepage)

Accompanying transport and retardation factor: [supplement](wq_models.md#4-infiltration-and-transport-through-groundwater).

With `f_wq_infil=1` (the default), the mass entrained into the
subsurface pool by infiltration **moves with the groundwater** when
[lateral groundwater flow](gwflow.md) (`f_gwlateral=1`) is enabled, and
**returns at saturation-excess seepage with the effective concentration
set by wq_rg** (equal to groundwater concentration when R=1).
No extra setting is needed — enabling
both water quality and lateral flow activates it. This closes the
"infiltration → groundwater flow → seepage into rivers" pathway, so
the dry-weather river quality dominated by baseflow can be handled in
one run. The infiltration carries its substance before the lateral
groundwater flow, so the subsurface concentration that the lateral flow
and the seepage carry includes both the water that soaked in during the
step and its substance.

The **retardation factor `wq_rg`** (R >= 1, default 1 = no
retardation) lumps the delay caused by equilibrium sorption in the
soil. The substance moves at 1/R of the groundwater velocity (and the
seepage water carries the dissolved 1/R side of the concentration).
For linear equilibrium sorption, R = 1 + ρb·Kd/θ (ρb: dry bulk
density, θ: effective porosity, Kd: partition coefficient). Strongly
sorbing substances such as heavy metals have R of the order of
10–10⁴, which effectively immobilizes the groundwater pathway — give
that judgement through R.

- Only the dissolved treatment (`f_wq_infil=1`) is transported. Decay
  (wq_thalf / wq_k20) acts on the subsurface pool as well.
- The subsurface budget can be verified in `result/wq.csv` with
  `to_gw_g` (infiltrated into the ground), `seep_g` (cumulative mass
  returned by seepage) and `mass_gw_g` (current subsurface storage).
  `to_gw_g − seep_g = mass_gw_g` holds with zero initial groundwater mass,
  no subsurface decay and no other groundwater mass exchange. Otherwise,
  include those terms. `decay_g` combines losses from all stores; it does
  not provide the groundwater component separately.
- Only the lateral flow and the saturation-excess seepage of layer 1
  (the soil layer) and pumping (f_gwpump; it takes the same fraction of the
  dissolved part 1/R as of the water out of the system and records it in the
  ledger column `out_intake_g`) carry mass. The other
  pathways by which water leaves layer 1 move water only, and the mass stays
  in layer 1: percolation into the weathered-bedrock layer (f_gwlayer2) and
  infiltration water into the conduit layer (gwc_leak_layer=1).
  Evapotranspiration also removes pure water only (which is the physically
  correct behavior, and raises the concentration of the soil water; with a
  solubility `wq_csat`, the concentration that moves with the water is capped
  at the solubility). Two consequences follow: (a) the layer-1 concentration
  Cg/Hg is pushed apparently higher, and (b) water that returns to the
  surface through layer 2 or the conduits is clean water, so a configuration
  that reproduces baseflow with f_gwlayer2 can underestimate the load
  carried through groundwater. The ledger closure (the relation above) is
  not broken by any of these pathways.

Worked example: [test/gwseep](../../../test/gwseep/en/README.md) (a closed sloping
domain with the path infiltration → lateral groundwater flow → seepage,
with built-in checks of the ledger closure and the immobilization at
wq_rg=1e12).

**Outputs for this section**: the subsurface pool field `Cg0001...` (g/m²; written with Hg by `f_out_hg=1`) and the `to_gw_g`, `seep_g` and `mass_gw_g` columns of `wq.csv` ([Output and monitoring](#output-and-monitoring)).

## Reservoirs and retention ponds

No extra setting is needed — this works automatically when
dams/lakes ([structures](structure.md)) or retention ponds (rscap;
[geographic information](geoinfo.md)) are present.

- **Dams and lakes (storage type)** are treated as **completely mixed
  reservoirs**. The mass entering with the captured water accumulates
  in the lake's pool, and the released water carries the storage
  concentration M/V (spills carry the same concentration). This
  represents the attenuation and delay of loads passing through
  reservoir chains such as tank cascades. Decay (wq_thalf / wq_k20)
  acts inside the pool as well. **In-reservoir settling is not
  implemented**, so for settling substances the release concentration
  is on the safe (high) side.
- The mass entering a **fixed-level lake** (no release cells) leaves
  the system together with the water (counted in the to_dam_g
  ledger).
- The mass of the water absorbed by **retention ponds (rscap)**
  accumulates in a per-cell pond pool. There is no return path to the
  surface, and overflow after the pond fills is not absorbed. First-order
  decay also acts in this pool. Evaporation removes pure water, leaving
  mass behind and increasing concentration.

Worked example: [test/damwq](../../../test/damwq/en/README.md) (a slope with a
retention-pond patch and a constant-release dam, with built-in checks
of the ledger closure and the end-to-end preservation of a uniform
concentration).

**Outputs for this section**: the fully mixed pool of dams/lakes and the retention-pond pool are lumped quantities, so there is no raster output; follow them with the `to_dam_g` (trapped), `rel_dam_g` (released), `mass_dam_g` (current lake pool mass), `to_rs_g` (absorbed by ponds) and `mass_rs_g` (current pond pool mass) columns of `wq.csv`. The concentration of released water is read from a probe C column downstream of the outlet cells ([Output and monitoring](#output-and-monitoring)).

## Combination with paddy-field storage

No setting is needed; it works automatically when [paddy-field storage](paddy.md) (`fn_paddy`) is combined.

- **Subgrid tanks (representation A)**: each class of tank has a fully mixed pool of the substance. The substance of the
  rain on the paddy fields goes into the pools, outlet flow and levee overflow go to the surface at the tank
  concentration, and the decrease in depth leaves the system at the tank concentration. In the two-way mode
  (`f_pd_exchange = 1`), backflow through the outlets and water over the levees enter the pools at the surface
  concentration. First-order decay and single-phase settling (`wq_vs`) also act on the pools (two-phase partitioning
  `wq_kd` is not treated in the pools).
- **Resolved plots (representation B)**: the plot water stays surface water. Only the decrease in depth takes the
  substance out of the system at the concentration of the plot cells.
- The concentration of the ponding before the rain is given by `pd_wq_c0` in `&list_paddy`.

Details and limits are in "Combination with water quality" of the paddy-field storage chapter.

**Outputs for this section**: the 2 columns added after the basic columns of `wq.csv`, `mass_paddy_g` (current mass of the pools of the tanks of
A) and `out_paddy_perc_g` (cumulative mass that left the system with the decrease in depth), and the mean concentration of
each class `c1`, `c2` in `paddy.csv` ([Output and monitoring](#output-and-monitoring)).

## Transfer by structures and withdrawals

No setting is needed. Pumps, culverts and diversions of
[structures](structure.md), sinks (negative rates) of internal sources in
[boundary conditions](boundary.md) and well pumping (f_gwpump) of
[groundwater](gwflow.md) carry the same fraction of the substance as of the
water they take, at the concentration of the intake cell (moving only the water
would leave the substance on the intake side, making the intake cell more
concentrated and sending clean water to the destination; differences from earlier
versions in §11 of the [supplement](wq_models.md)).

- **Transfers with a destination** (pumps with an outlet, culverts in forward
  and reverse flow, diversions with a delivery side) add the carried mass to
  the surface water of the destination, split equally over the cells like the
  water. No ledger column changes (a move inside the surface).
- The mass taken out by **withdrawals out of the system** (pumps without an
  outlet, out-of-domain diversions, sinks of internal sources and well
  pumping) accumulates in `out_intake_g`. Positive internal sources are clean
  water (give loads with point sources `wq_pt_*`).
- **Concentration by intake source**: withdrawals from the surface take the
  concentration of the surface water of the intake cell, pumps drawing from a
  pond (rscap) that of the pond pool, pumps drawing from the conduit layer
  (`f_pump_src=1`) the fixed concentration `wq_gwc_conc` of the conduit water
  (the same approximation as surcharge and land-side outfalls, ledger column
  `in_gwc_g`; clean water when not given), and wells that of the layer-1
  groundwater (with a retardation factor R, the mobile dissolved part 1/R).
- **With Kd partitioning only the dissolved part fd** is carried. The
  particulate part stays on the intake side with the suspended sediment
  (structures carry no sediment; [structures](structure.md)). Driftwood and
  debris are not carried either. The surface salt layer of the
  [fresh and salt water layers](salt.md) is not carried by default and is
  carried with the water when `f_salt_struct` is specified (it is not linked
  to the water-quality concentration).

**What it cannot do and the limits of accuracy**

- A transfer is instantaneous like the water; travel time, mixing and
  settling inside the pipe are not represented.
- Even a pump drawing turbid water sends no particulate substance to the
  destination, so for substances with a large particulate load (heavy metals
  with a large Kd and so on) the load downstream of a structure can be
  underestimated and the deposition on the intake side overestimated.
- The substance of the water a pond absorbed in the same step moves into the
  pond pool after the step, so it is not in what is pumped in that step. The
  concentration of the water pumped from a pond is lower by the relative
  amount "absorption in one step / storage of the pond", and what remains is
  higher by the same amount (1e-4 in the configuration of test/wqstruct; mass
  is conserved). The same holds for the substance of rain (`wq_rain_conc`) in
  the same step.
- There is no column per structure (`out_intake_g` is the total of the
  withdrawals out of the system). The load passing structures does not appear
  in the transect L either.

Worked example: [test/wqstruct](../../../test/wqstruct/en/README.md) (16 closed
compartments joined by structures and withdrawals; checks that water at
1 mg/L stays at 1 wherever it moves, the closure of the ledger and
`out_intake_g` = volume of water leaving the system × concentration).

**Outputs for this section**: `out_intake_g` of `wq.csv` (cumulative withdrawals out of the system) and the concentration fields `C0001...` and the subsurface `Cg0001...` on the destination and intake sides ([Output and monitoring](#output-and-monitoring)).

## Surface buildup + washoff (nonlinear L-Q)

Buildup and washoff equations and the correspondence with SWMM: [supplement](wq_models.md#5-surface-buildup-and-washoff).

A buildup-washoff mechanism where the load accumulated on the surface
in dry weather is washed off by rainfall. It can represent a nonlinear
L-Q relation between discharge and load, and first flush.

| Parameter | Default | Meaning |
|---|---|---|
| wq_bd_rate | — | Uniform buildup rate (kg/ha/day) (mutually exclusive with the distributed form f_wq_map=1) |
| wq_bd_max | — (unlimited) | Buildup limit (kg/ha). Omit for linear, unlimited buildup |
| wq_bd0 / fn_wq_bd0 | — / "" | Initial pool (kg/ha) (uniform value / distribution; mutually exclusive) |
| wq_wash_kr | — | Raindrop washoff coefficient (1/m; corresponds to 1000 x the exponential washoff coefficient c1 [1/mm] customary in urban drainage models) |
| wq_wash_kf / wq_wash_tauc | — / — | Shear washoff coefficient (1/s) and critical shear stress (N/m^2) (required with kf) |

**Outputs for this section**: the surface buildup pool field `B0001...` (kg/ha; automatic when the pool is enabled) shows the load still lying on the surface, and the `in_bldup_g` (cumulative buildup), `wash_g` (cumulative washoff) and `mass_pool_g` (current pool mass) columns of `wq.csv` give the budget. To check a first flush, overlay the transect load column `L` (g/s) with the discharge time series ([Output and monitoring](#output-and-monitoring)).

## Sanitary risk of sewer surcharge (with the conduit continuum layer)

Evaluates the **spatial distribution of the sanitary risk (fecal
indicators such as coliforms)** when sewage erupting from manholes and
outfalls during pluvial flooding spreads through the town together with
the flood water. It serves to prioritize post-flood disinfection, public
information and evacuation guidance, and to compare countermeasures such
as storage pipes and outfall improvements.

The mechanism is a **"fixed supply-side concentration" approximation**:
the budget of bacteria inside the pipes is not solved; the water that
comes out of the sewer onto the surface (surcharge and landside outfall
discharge) is regarded as sewage of a constant concentration, and the
load of that volume times concentration is injected onto the surface.
Once on the surface it follows the ordinary water-quality computation
(advected with the flood water and dying off by first-order decay).
Dilution and transport inside the pipes are not solved, but since the
sewage concentration itself varies over 1-2 orders of magnitude, this
approximation is adequate for the practical questions "where, when, and
at what order of magnitude is the contamination".

### Setup steps

**Step 1 - build the sewer network as a conduit continuum layer** (the
conduit continuum layer of [the groundwater chapter](gwflow.md); the
urban preset: inlet density given, no interlayer exchange). We recommend
running without water quality first and checking that the location and
magnitude of the surcharge are reasonable (the hydraulics dominate the
result).

**Step 2 - enable water quality and give the sewage concentration**:

```
&list_sysparam
  fn_wq = '-'               ! enable water quality (settings in the same file)
/
&list_wq
  wq_gwc_conc = 1.0e4       ! concentration of surcharge / outfall water (see the unit reading below)
  f_wq_gwc_in = 1           ! load of flood water swallowed by inlets is removed to the conduit side (default)
  wq_k20 = 2.303            ! first-order decay = ln(10)/T90 (example: T90 = 1 day)
/
```

That is all: the concentration accompanies the surcharge and landside
outfall water (the run stops with an error if the conduit continuum
layer is not enabled).

### Reading the units (the coliform case)

The units of the water-quality module are nominally "g" and "mg/L", but
since it is a linear transport of a single substance **they can be
reinterpreted as any quantity**. For coliforms, the convenient
convention is "g = 10^6 CFU":

| Actual quantity | Reading | Value of wq_gwc_conc |
|---|---|---|
| Sewage 10^6 CFU/100mL | = 10^10 CFU/m3 = 10^4 units/m3 | 1.0e4 |
| Sewage 10^5 CFU/100mL | | 1.0e3 |
| Sewage 10^7 CFU/100mL | | 1.0e5 |

To convert the output concentration field C (nominal mg/L = units/m3)
back to CFU/100mL, use **C x 100** (1 unit/m3 = 10^6 CFU/m3 =
100 CFU/100mL). For example C = 50 means 5x10^3 CFU/100mL - compared
with bathing-water standards (e.g. fecal coliforms at or below
100 CFU/100mL) this reads as "water to avoid contact with".

### Representative values (a starting point)

| Quantity | Guide | Notes |
|---|---|---|
| Coliforms in dry-weather sewage | 10^5-10^7 CFU/100mL | Raw sewage. Sanitary sewers of separate systems are at the upper end |
| Wet weather (combined sewer overflow) | 10^4-10^6 CFU/100mL | About an order lower by stormwater dilution. Use this for combined-system assessments |
| T90 (90 % die-off time) | Sunny summer daytime: hours to 1 day / cloudy, rainy or winter: 1 to several days | Varies strongly with radiation, water temperature and turbidity. For flood assessments a longer, conservative value (1-2 days) is recommended |
| Conversion to the decay coefficient | k (1/day) = ln(10) / T90 (day) | T90 = 1 day → wq_k20 = 2.303 |

Both the concentration and T90 are uncertain by 1-2 orders of magnitude,
so the practical approach is **not to commit to one value but to bracket
with a low and a high case** (the result is nearly linear in the
concentration).

### Reading the output

- **Concentration fields C0001...** (nominal mg/L): the spatial
  distribution of contamination. Convert to CFU/100mL as above and map
  to risk classes. To capture "the area that was ever covered by
  contaminated water" after the flood recedes, use the period maximum
  (as with H9999; refine dt_file if needed).
- **result/wq.csv**: the mass ledger. `in_gwc_g` = input from the sewer
  (surcharge and outfalls), `to_gwc_g` = removed to the conduit side by
  inlets, `decay_g` = mass lost by die-off. Include initial mass, other
  inputs/exchanges and current storage when checking closure. The CSV has
  no separate residual column (the exchange with the sea, open edges and
  water-level cells is in the five trailing columns from `out_sea_g` on).
- The concentration column C of the probe CSVs monitors the time series
  at specific points (shelters, wells, ...).

### What this approximation cannot do

- **Transport and dilution inside the pipes**: "sewage swallowed at an
  upstream inlet comes out at a downstream outfall" is not represented
  (the swallowed load is only removed in the ledger). Wet-weather
  dilution inside the pipes is not solved either, so for combined
  systems give the concentration of the overflow water directly in
  wq_gwc_conc.
- **Environmental dependence of the decay coefficient**: the time
  variation of T90 with radiation and water temperature is approximated
  by a constant coefficient (bracketing with low and high cases is
  recommended).
- The concentration is fully mixed (no vertical profile) and a single
  substance (to include viruses etc., run each substance separately).

Example: [test/sewer_wq](../../../test/sewer_wq/en/README.md) (a town with trunk and
branch sewers under 100 mm/h x 30 min of rain - the chain of surcharge →
flooding → spreading → decay, and the budget check of wq.csv. How the
network was built: [examples/sewer_hybrid](../../../examples/sewer_hybrid/)).

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section.

**Fields** (rasters in `result/`, every `dt_file`)

| File | How | Contents |
|---|---|---|
| C0001... | automatic | volume-averaged concentration (mg/L = g/m³); meaningful in wet cells only, 0 in dry cells |
| B0001... | automatic (with the buildup pool; also when wq_csat is specified) | surface buildup pool (kg/ha; geometric area basis). Includes the precipitate when wq_csat is specified |
| Cg0001... | rides on f_out_hg (with infiltration entrainment f_wq_infil=1) | subsurface mass pool (g/m²; geometric area basis = mass in the cell is Cg × A); groundwater concentration = Cg / Hg (mg/L; Hg is a column-equivalent water depth, so do not divide by θ; in cells with building porosity gv < 1 an approximation of order gv applies) |

**Ledgers and log** (budget checks)

- `result/wq.csv`: time `time_s` [s] and the mass columns [g] below.
  `mass_*_g` are current stores at the record time; the others are
  cumulative (every `dt_recrd`).
- The screen and Log.txt have no water-quality column (the storage column S
  of the water budget is unchanged).
- The exchange with the outside of the system is recorded cumulatively in
  the five trailing columns: outflow to the sea cells of the sea mask
  (fn_sw) `out_sea_g`, outflow through open edges (free outflow, long-wave
  radiation, side Neumann and inflow-segment faces) `out_edge_g`, inflow
  through the same faces `in_edge_g` (mass entering at the boundary inflow
  concentration of an inflow segment and at the mirror-cell concentration of
  a side-Neumann edge), outflow to water-level cells `out_stage_g` and inflow
  from water-level cells `in_stage_g`. The transport computation counts the
  mass crossing each face with the same flux that updates the concentration,
  so the ledger closes (see "How to read and check" below). Water-level cells
  are outside water: every step their column mass is reset to the boundary
  concentration times the water depth, and the mass exchanged by the reset
  is counted (the current content of the water-level cells is included in
  `mass_surface_g`, which is 0 when the boundary concentration is 0). Groundwater exchanges no water
  with sea cells ([groundwater](gwflow.md), lateral flow), so there is no
  path by which subsurface mass leaves directly to the sea.
- The mass taken out of the system by withdrawals (pumps without an outlet,
  out-of-domain diversions, sinks of internal sources and well pumping)
  accumulates in the last column `out_intake_g` (a column appended at the end;
  [transfer by structures and withdrawals](#transfer-by-structures-and-withdrawals)).
- Only in runs with [paddy-field storage](paddy.md) (`fn_paddy`), the 2 columns
  `mass_paddy_g` and `out_paddy_perc_g` follow `out_intake_g`
  ([combination with paddy-field storage](#combination-with-paddy-field-storage)). The
  columns of runs without them do not change.
- Only in runs that specify the solubility `wq_csat`, the 2 columns `precip_g` and `dissol_g`
  follow, and only in runs that specify the concentration of water entering from the sea
  `wq_sea_conc`, the 1 column `in_sea_g` follows (in the order paddy fields → precipitation and
  dissolution → inflow from the sea). The columns of runs without them do not change.
- Sea cells hold no mass (a sea area with an initial concentration
  is zeroed; sea cells are excluded from decay and from the ledger). Water
  that flows from the sea onto land is clean water (concentration 0) by default.
  Give the concentration of seawater with `wq_sea_conc` (the sea cells of the field C
  then show that concentration).

| Columns | Meaning |
|---|---|
| in_point_g, in_area_g, in_map_g, in_rain_g, in_gwc_g | cumulative surface inputs from points, areas, maps, rain and sewer surcharge/outfalls |
| in_bldup_g | cumulative input to the buildup pool, excluding the initial mass |
| wash_g, to_gw_g, seep_g | internal transfers by washoff, infiltration and seepage |
| to_dam_g, rel_dam_g, to_rs_g | dam/lake capture, release and pond absorption; to_dam_g also includes losses to fixed-level lakes |
| to_gwc_g | inlet removal to the conduit side; no substance pool is tracked inside pipes |
| decay_g | total cumulative decay in surface water, groundwater, buildup, dams and ponds |
| settle_g | cumulative surface settling; loss for f_wq_settle=0, internal transfer to the buildup pool for 1 |
| mass_surface_g, mass_gw_g, mass_pool_g, mass_dam_g, mass_rs_g | current mass in surface water, groundwater, buildup, storage-type dams/lakes and retention ponds |
| out_sea_g, out_edge_g, in_edge_g, out_stage_g, in_stage_g | cumulative exchange with the outside: outflow to sea cells, outflow through open edges, inflow through open edges, outflow to water-level cells, inflow from water-level cells (columns appended at the end; the positions of the columns before them are unchanged) |
| out_intake_g | cumulative mass taken out of the system by withdrawals: pumps without an outlet, out-of-domain diversions, sinks of internal sources and well pumping (a column appended at the end; the positions of the columns before it are unchanged) |
| mass_paddy_g, out_paddy_perc_g | only in runs with paddy-field storage (`fn_paddy`): current mass of the pools of the paddy tanks (representation A), cumulative mass that left the system with the decrease in depth |
| precip_g, dissol_g | only in runs that specify the solubility (`wq_csat`): cumulative precipitation into the surface buildup pool, cumulative dissolution of the precipitate (the part dissolved into the water column and the part that infiltrating water dissolved and carried underground; the latter is also counted in `to_gw_g`) |
| in_sea_g | only in runs that specify the concentration of water entering from the sea (`wq_sea_conc`): cumulative inflow from sea cells onto land |

**Measurements** (probe and transect columns)

- The probe CSV gains the concentration `C` (mg/L) and the surface load
  `cq` (g/m²).
- The transect CSV gains the load `L` (g/s) and the cumulative load
  `Lcum` (kg) ([the measurement chapter](record.md)). Like structure
  transfers, transport through the conduit layer does not cross a transect.

**Restart**

- The surface cq, subsurface cg, surface-pool bp and pond-pool crs masses
  and the dam/lake pool masses are saved in the private file `wq.dat`;
  save/restore is automatic (fn_wq must have been enabled at save time; the
  run stops if the number of dams differs from the saved one). The pools of
  the paddy tanks are saved in the private file of paddy-field storage,
  `paddy.dat`.
- The segment-inflow concentration and the boundary concentration of
  water-level cells take the value at the saved time from the first step after
  a restart. Criterion 6 of [test/wqbound](../../../test/wqbound/en/README.md) confirms
  that the state of a restarted run is bit-identical to the straight run.

**How to read and check**

- Concentration `C = cq / v_h` [mg/L = g/m³] is a wet-cell quantity. cq is
  the column substance mass [g/m²]; the total surface mass is
  `Σ(cq × gv × wfrac × A)` [g] (A geometric cell area, gv effective area
  fraction, wfrac channel-width factor, 1 without the width feature).
  Summing concentrations does not give mass. Dry cells write C = 0; check
  residual mass in the ledger.
- The current mass of the whole system is the sum of the five `mass_*_g`
  columns. The budget closes as "mass of the whole system at the start of
  the run + cumulative inputs (`in_point_g` to `in_gwc_g`, `in_bldup_g`,
  `in_edge_g`, `in_stage_g`) − removals from the system (`decay_g`,
  `settle_g` with `f_wq_settle=0`, `to_gwc_g`, `out_sea_g`, `out_edge_g`,
  `out_stage_g`, `out_intake_g`, capture by fixed-level lakes) = current mass of the whole
  system". In runs with paddy-field storage, add `mass_paddy_g` to the mass of
  the whole system and `out_paddy_perc_g` to the removals. In runs that specify the
  concentration of water entering from the sea, add `in_sea_g` to the inputs. Precipitation
  (`precip_g`) and dissolution (`dissol_g`) are internal transfers (their difference is the
  increase of the precipitate). Internal transfers
  (`wash_g`, `to_gw_g`, `seep_g`, `rel_dam_g`, `to_rs_g`, `settle_g` to the
  pool, and `to_dam_g` of storage-type lakes) are not counted twice.
  `to_dam_g` is the sum of the captures by storage-type and fixed-level
  lakes, so with a fixed-level lake read its part as a removal from the
  system. There is no separate residual column.
- There is no run-maximum concentration field; if needed, refine
  `dt_file` and take the maximum of the C series in post-processing.

## Tests and examples

- [test/kdpart](../../../test/kdpart/en/README.md): Kd two-phase partitioning in a suspended-sediment dam break with a point source.
- [test/gwseep](../../../test/gwseep/en/README.md): budget check of transport through infiltration and lateral groundwater flow.
- [test/damwq](../../../test/damwq/en/README.md): check that completely mixed dam release and pond entrainment close the ledger and keep a uniform concentration uniform.
- [test/wqbound](../../../test/wqbound/en/README.md): check that the ledger counts all the substance exchanged with the outside through sea cells, open edges and water-level cells (closure), and that backflow from a water-level cell brings in water at the boundary concentration.
- [test/tracer](../../../test/tracer/en/README.md): measurement of the numerical diffusion of the scalar transport (first-order upwind and MUSCL): the spreading of a clean-water front and the lateral variance of a steady plume, compared with the values of the modified equation.
- [test/sewer_wq](../../../test/sewer_wq/en/README.md): budget check of sewer surcharge in a town with a conduit network (how the network was built: [examples/sewer_hybrid](../../../examples/sewer_hybrid/)).
- [examples/coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md) (supplementary cases): a conservative tracer with a concentration of 1 on the surcharged water (`wq_gwc_conc = 1`), used to read the share of the flood water that came through the sewers (the surface concentration C) and the volume of surcharged water (`in_gwc_g`).
- [test/wqstruct](../../../test/wqstruct/en/README.md): checks that pumps, culverts, diversions, sinks of internal sources and well pumping carry the substance with the water (concentration, closure of the ledger, `out_intake_g`).
- [test/paddy](../../../test/paddy/en/README.md): checks of the pools of the paddy tanks (exact solution of first-order decay of the concentration, rain substance, concentration of the water entering by backflow in the two-way mode) and of the substance taken out by the decrease in depth of resolved plots (closure of the ledger).
- [test/wqsalt](../../../test/wqsalt/en/README.md): checks of horizontal mixing (the variance grows as 2·D·t), precipitation by evaporation and dissolution of the precipitate (instantaneous and with a rate), dissolution by infiltrating water and the cap on the subsurface concentration, the concentration of water entering from the sea, and the map of the initial concentration.
- [examples/terminal_lake](../../../examples/terminal_lake/en/README.md): the shrinking of a lake whose inflow decreased and the rise of its salinity, the salt left on the exposed lake bed, and how it dissolves when the level recovers (comparison of mixing, solubility and dissolution rate).
- [examples/irrigation_salt](../../../examples/irrigation_salt/en/README.md): salt accumulating in the soil of an irrigated field and the effect of a drain (decades computed with time compression).
- Worked example of the format: [examples/List_samples/en/list_wq.txt](../../../examples/List_samples/en/list_wq.txt)
- Combined with groundwater, infiltration entrainment and the
  subsurface pool can be tracked
  ([the groundwater chapter](gwflow.md)).

## What it cannot do, and the limits of accuracy

Details for each function are in the "what it cannot do" lists of the sections
([horizontal mixing](#horizontal-mixing-wq_diff),
[concentration by evaporation](#concentration-by-evaporation-precipitation-and-dissolution-wq_csat-wq_kdis),
[transfer by structures](#transfer-by-structures-and-withdrawals)) and of
[sewer surcharge](#sanitary-risk-of-sewer-surcharge-with-the-conduit-continuum-layer). Those that concern the whole chapter
are the following.

- **One run handles one substance**: reactions between substances (BOD and dissolved oxygen, nitrification and so on) and
  changes of chemical species are not represented. For several substances, run one computation per substance.
- **Uniform over the depth, and the concentration does not act on the flow**: the water is taken as fully mixed over the
  depth, and stratification, the sinking of dense water and density currents are not represented (sea water and fresh
  water separated by density are handled by the [fresh-salt two-layer model](salt.md)).
- **There is numerical diffusion**: numerical diffusion remains with the default transport (MUSCL per link), and the
  arrival time of a concentration front and the peak concentration depend on the cell size (totals and integrals are not
  affected; [explanation](wq_models.md#1-state-variables-and-transport) §1). A small mixing coefficient wq_diff is buried
  in the numerical diffusion.
- **The decay coefficient is constant**: the first-order decay coefficient is a constant value at 20 °C, and changes with
  water temperature or sunlight (including a temperature correction) are not represented
  ([explanation](wq_models.md#2-first-order-decay) §2).
- **The pools are fully mixed**: dams and lakes, retention ponds, the tanks of paddy-field storage and the subsurface pool
  (one soil layer) are each a single fully mixed pool, and there is no settling inside dams and lakes
  ([reservoirs and retention ponds](#reservoirs-and-retention-ponds)). Transfers by structures are instantaneous, without
  travel time or mixing in the pipes. Transport and dilution inside sewer pipes are not computed either.
- **Water entering from boundaries is clean by default**: water that enters from the sea, through a long-wave radiation
  edge or from an internal source has concentration 0 (a concentration can be given with `wq_sea_conc` for the sea,
  `wq_in_conc` for segment inflow and `wq_stage_conc` for prescribed water level cells).
- **What has been verified**: the tests check the closure of the ledger (damwq, wqbound, wqstruct, gwseep, sewer_wq,
  paddy), the exact solution of first-order decay (paddy), Kd two-phase partitioning (kdpart), the growth of the variance
  by mixing as 2·D·t and precipitation and dissolution (wqsalt), and the theoretical value of numerical diffusion (tracer).
  No test or example compares with measured water quality.

## References

The sources of the models, formulas and default values used in this chapter are collected in the references of [Water-quality models](wq_models.md#references).
