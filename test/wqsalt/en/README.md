# test/wqsalt — Water-quality additions for salinity and the time-series input of potential evapotranspiration, checked against analytical solutions and conservation

> English mirror of test/wqsalt/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks, in 16 configurations, the features that let [water quality](../../../docs/en/users_guide/wq.md) handle
substances concentrated by evaporation (salt and the like) — horizontal mixing `wq_diff`, precipitation and dissolution
`wq_csat` and `wq_kdis`, the concentration of water entering from the sea `wq_sea_conc` and the map of the initial
concentration `fn_wq_c0` — and the time-series input `f_evmodel = 5` of [evapotranspiration](../../../docs/en/users_guide/forcing.md#evapotranspiration-list_evap)
(developer.md §145). Every configuration keeps the water still, or makes its motion irrelevant to the result, and compares
with analytical solutions, formulas and conservation. There is no comparison with a reference (no regression).

The variance increment of a substance in still water agrees with the theoretical 400 m² to a relative 2.6e-9 in two
dimensions and within 4.0e-8 along rivers narrower than the cell, dissolution
with a rate agrees with the analytical solution within 1.6e-11 of the solubility, and the ledger closures are off by at most
3.0e-8 (water entering from the sea). The smallest margin to a tolerance is the check of the amount of rain that soaks in
(1.4 % from the nominal 36 mm against a tolerance of 3 %). Among the properties that are not judged, the output
concentration exceeds the solubility by up to 1.7 % (sat), and the cumulative evaporation in the middle of a cycle is
larger than the integral by half a step (evts).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup 1: the ten configurations of horizontal mixing and the initial-concentration map](figs/setup.webp)

**Figure 1** Configurations of horizontal mixing and the initial-concentration map. (a) mix: a substance is injected for
10 s at the centre of still water of 81 × 81 cells. The dashed circle is 3σ at 600 s (theory); the cloud does not reach the
walls. (b) mixflow: the water sloshes from a step in the depth, and the concentration is 100 mg/L everywhere. (c) mixwall:
the injection is west of the dry ridge in column 21. (d) mixgv: the porosity of the east half (hatched) is 0.5. (e) mixwd:
column 13 is a 2 m wide channel (the blue strip in the grey column); the plan-area fraction 0.1 of the cells at both ends is
the value in A0000 written by the model. (f) c0map: different initial concentrations west and east of the ridge. (g) mixbank:
column 21 is channel cells (dark blue), and levees (virtual walls; orange lines) with a crest of 2 m stand on the edges of
both banks. (h) mixsea: the east half (hatched) is computed cells under the sea-side mask, and a seawall with a crest of 2 m
stands on its edges with column 20. (i) mixplot: bunds 2 m high stand on the edges around paddy plots 1 and 2. The outer ring
of one cell (dotted) is non-paddy cells holding water. In (g)–(i) the water surface is below the crest, and no water flows
over the walls. (j) mixriv: dry land holds three rivers 2 m wide (the plan draws them twice as wide), with an injection in the
middle of each. In the close-ups, the orange dots and lines are cell centres and links, and the numbers are plan-area
fractions (river width × length of the river in the cell ÷ cell area). ★ marks point sources; the white lines in the
sections and close-ups are cell boundaries.

![Setup 2: configurations and forcing of precipitation, dissolution, the sea and evapotranspiration](figs/setup_salt.webp)

**Figure 2** Configurations of precipitation, dissolution, water entering from the sea and evapotranspiration. (a) sat: the
depth in time. Precipitation starts below the dashed depth, and the water dries up at 5 h. (b) dis and disk: precipitate at
the bottom of fresh water (dotted; the thickness is schematic) and the probes P1 and P2 of disk. (c) inf: rain falls on
precipitate on dry ground and soaks into a bucket-type soil layer. Two wells pump the water of the layer. (d) Rain and
pumping of inf (pumping as rate ÷ cell area). (e) sea: the westmost column is sea under the sea mask, and the land is dry
ground 1 m high. (f) The tide level of sea and the times of the judged maps. (g) evts: a triangular series of potential
evapotranspiration repeated twice by the cyclic forcing of 12 h.

| Item | Value |
|---|---|
| Grid | Δx = Δy = 10 m. The domain size depends on the configuration (table below) |
| Terrain | Flat. mixwall and c0map have a 2 m high ridge in column 21 (`z_ridge.txt`); in mixriv everything but the rivers is ground 2 m high (`z_rivers.txt`); the land of sea is 1 m high |
| Virtual walls | All crests are at an elevation of 2 m. mixbank: levees (`bank0`) on both banks of the channel in column 21 (`rw_col21.txt`); mixsea: a seawall (`seawall0`) on the edges adjoining the sea-side mask (columns 21–40; `seaside_east.txt`); mixplot: bunds (`pd_hlev`) around the paddy plots (representation B; `plot_halves.txt`) |
| Boundaries | Closed domain. Only in sea, the westmost column is sea under the sea mask (`sw_sea.txt`) |
| Roughness n | 0.03 |
| Substance | One substance without decay or settling |
| Output | Maps as bil (single precision). Ledger `wq.csv` (8 significant digits), evaporation `evap.csv` (sat, evts), probes (disk), `Log.txt` |

Cell (i, j) is the i-th column from the west and the j-th row from the north (1-based).

| Configuration | Feature | Conditions | Duration (Δt) | Criterion |
|---|---|---|---|---|
| mix | Horizontal mixing `wq_diff` | 81 × 81 cells, still water 1 m deep. 1000 g/s for 10 s at the centre (41, 41). D = 0.5 m²/s | 600 s (1 s) | 1 |
| mixflow | Same (sloshing water) | 40 × 20 cells. The water sloshes from a step of depth 1.2 m (west half) and 0.8 m (east half). Uniform concentration 100 mg/L. D = 5 m²/s | 300 s (0.5 s) | 2 |
| mixwall | Same (dry ridge) | 40 × 20 cells, water level 1 m. 10 kg at (5, 10) west of the ridge. D = 20 m²/s | 2 h (1 s) | 3 |
| mixbank | Same (channel levees) | The box of mixwall made flat, with column 21 as channel cells and levees on both banks. Water level 1 m. 10 kg at (5, 10). D = 20 m²/s | 2 h (1 s) | 4 |
| mixsea | Same (seawall) | The same flat box. Columns 21–40 are under the sea-side mask, with a seawall on the edges with column 20. Otherwise as mixbank | 2 h (1 s) | 4 |
| mixplot | Same (paddy bunds) | The same flat box. Plot 1 (columns 2–20) and plot 2 (columns 21–39), rows 2–19. No outlets and no percolation. Otherwise as mixbank | 2 h (1 s) | 4 |
| mixgv | Same (building porosity) | 24 × 12 cells, water level 1 m. Porosity 0.5 in the east half. 10 kg at (4, 6). D = 20 m²/s | 4 h (1 s) | 5 |
| mixwd | Same (channel width) | 24 × 12 cells, water level 1 m. Column 13 is a 2 m wide subgrid channel. 10 kg at (4, 6). D = 20 m²/s | 12 h (1 s) | 5 |
| mixriv | Same (in rivers narrower than the cell) | 41 × 48 cells, still water 1 m deep. Three subgrid channels 2 m wide: an east–west river (41 cells of row 3), a winding river (41 cells from (1, 21) to (41, 8), repeating east, east, northeast) and a diagonal river (31 cells from (6, 46) to (36, 16)). 1000 g/s for 10 s in the middle cell of each. D = 0.5 m²/s | 600 s (1 s) | 1 |
| sat | Solubility `wq_csat` (precipitation) | 10 × 10 cells, water 0.5 m deep at 100 g/L evaporating at 2400 mm/day (0.1 m/h). Solubility 300 g/L | 6 h (10 s) | 6 |
| dis | Instantaneous dissolution | 10 × 10 cells, fresh water 0.2 m. Precipitate at the bottom 100 (west half) and 30 kg/m² (east half). Solubility 300 g/L | 100 s (10 s) | 7 |
| disk | Dissolution rate `wq_kdis` | dis with k = 8.64 m/day (1e-4 m/s). Probes P1 (3, 5) and P2 (8, 5) | 6000 s (10 s) | 8 |
| inf | Dissolution by infiltrating water and the cap on the subsurface concentration | 10 × 10 cells, dry ground. Precipitate 100 (west) and 0.5 kg/m² (east). Rain of 36 mm/h for 1 h (a series lowered to 0 over the next minute), bucket-type infiltration (capacity 0.2 m). Wells at (3, 5) and (8, 5) pump 5e-4 m³/s each during 2–3 h (18 mm). R = 2 | 4 h (10 s) | 9 |
| sea | Concentration of water entering from the sea `wq_sea_conc` | 24 × 8 cells. Tide 0 → 2 m (5 min), 2 m until 15 min, 1.3 m at 20 min. Water entering at 35 g/L | 30 min (0.2 s) | 10 |
| c0map | Initial-concentration map `fn_wq_c0` | The same box as mixwall (water level 1 m). 100 mg/L west and 300 mg/L east of the ridge. D = 20 m²/s | 600 s (1 s) | 11 |
| evts | Time series of potential evapotranspiration `f_evmodel = 5` | 10 × 10 cells, water 1 m deep. A triangle 0 → 96 mm/day (0.25 day) → 0 (0.5 day) folded by the cyclic forcing of 12 h | 1 day (60 s) | 12 |

## Theory

**Horizontal mixing.** `wq_diff` adds to advection a diffusive flux proportional to the concentration gradient
([explanation](../../../docs/en/users_guide/wq_models.md#7-horizontal-mixing) §7).

```math
\frac{\partial (v_h C)}{\partial t} + \nabla\cdot(\boldsymbol{q}\,C) = \nabla\cdot\left(D\,v_h\,\nabla C\right)
```

The discretization uses the 8-neighbour links: the flux of link $`k`$ (passage width $`l_k`$, centre distance
$`\Delta r_k`$) is $`D\,h_e\,(C_i - C_n)\,l_k/\Delta r_k`$ ($`h_e`$ is the shallower depth of the two sides, $`C_i`$ and
$`C_n`$ the concentrations on the two sides), acting only between land cells that both hold water. In still water of uniform
depth, $`\partial C/\partial t = D\nabla^2 C`$, and the variance of a diffusing cloud grows by $`2Dt`$ in each direction
while the covariance does not grow[^fischer79].

```math
\sigma_x^2(t_2) - \sigma_x^2(t_1) = \sigma_y^2(t_2) - \sigma_y^2(t_1) = 2D\,(t_2 - t_1),
\qquad
\sigma_{xy}(t_2) - \sigma_{xy}(t_1) = 0
```

This holds to rounding for the 8-neighbour discretization as well. The link weights $`w_k = l_k/\Delta r_k`$ are $`1 - d`$
for the 4 axial links and $`d/2`$ for the 4 diagonal links ($`d`$ is the diagonal share), so the sums that set the
second-moment increment of one step are isotropic whatever $`d`$ is (developer.md §145.2). While the cloud does not reach
the walls (3σ = 73 m at 600 s is much smaller than the domain half-width of 405 m), the increment agrees with the theory.

```math
\sum_{k=1}^{8} w_k \left(\frac{\Delta x_k}{\Delta x}\right)^2 = 2(1 - d) + 4\cdot\frac{d}{2} = 2,
\qquad
\sum_{k=1}^{8} w_k\,\Delta x_k\,\Delta y_k = 0
```

The flux is proportional to the concentration difference and is counted with the same value from both cells, so a uniform
concentration stays uniform even in sloshing water (mixflow), and dry cells pass no substance (mixwall). The edges of the
virtual walls — channel levees, seawalls and paddy bunds — pass no mixing either, even during overflow (mixbank, mixsea,
mixplot; advection counts what the water flowing over the wall carries). In cells with
building porosity the link area is multiplied by the smaller porosity of the two sides, and on links between a channel cell
and a non-channel cell also by the smaller plan-area fraction (a simplification of ENCflow's own). The mass of a cell is $`C\,a\,h\,A`$ ($`a`$ is the
fraction of the area open to water), so after a long enough time the concentration is the following value whatever the
porosity (mixgv: 10 kg ÷ 21600 m³ = 0.462963 mg/L; mixwd: 10 kg ÷ 27820 m³ = 0.359454 mg/L).

```math
C_\infty = \frac{I_{\mathrm{point}}}{\sum_i a_i\,h_i\,A}
```

In a river of width $`W`$ narrower than the cell (`fn_width`), the passage width of the links between channel cells is the
river width ($`l_k = W`$), and the water area of cell $`n`$ is the river width × the length of the river in the cell (half
the length of the link on each side, summed). The concentration of a river that runs as a single chain of cells follows the
one-dimensional equation below. The river width cancels, so the variance measured along the river $`\sigma_s^2`$ grows by
$`2Dt`$ whatever the width, the direction and the bends (mixriv). While the concentration at both ends is 0, this holds to
rounding for the discretization as well.

```math
W\,\frac{\Delta r_{n-1/2} + \Delta r_{n+1/2}}{2}\,h\,\frac{dC_n}{dt}
= D\,h\,W\left(\frac{C_{n-1} - C_n}{\Delta r_{n-1/2}} + \frac{C_{n+1} - C_n}{\Delta r_{n+1/2}}\right),
\qquad
\sigma_s^2(t_2) - \sigma_s^2(t_1) = 2D\,(t_2 - t_1)
```

**Concentration by evaporation and precipitation.** Evapotranspiration removes only water, and with `wq_csat` the part
above the solubility moves to the precipitate (the surface buildup pool)
([explanation](../../../docs/en/users_guide/wq_models.md#8-concentration-by-evaporation-precipitation-and-dissolution) §8).
Evapotranspiration acts after the water-quality step, so precipitation is set by the depth $`h_b`$ before the evaporation of
that step. When still water of depth $`h_0`$ and concentration $`C_0`$ evaporates at the rate $`e`$, the substance in the
water column $`m`$ and the precipitate $`B_{\mathrm{tot}}`$ follow the formulas below, and when $`h_b`$ falls to the threshold depth
$`d_d`$ (1 mm) or less, everything moves to the precipitate.

```math
m(t) = \min\left(m_0,\ C_s\,h_b\,A_{\mathrm{tot}}\right),
\qquad
h_b = h_0 - e\,(t - \Delta t),
\qquad
B_{\mathrm{tot}}(t) = m_0 - m(t)
```

Precipitation starts at 3.33 h, when the depth falls below $`C_0 h_0/C_s`$ = 0.167 m, and the water dries up at 5 h. The
depth at an output time is $`h = h_0 - e\,t`$, so the output concentration is
$`C = m/(h A_{\mathrm{tot}}) = C_s\,(1 + e\,\Delta t/h)`$, above the solubility by $`e\,\Delta t/h`$.

**Dissolution of the precipitate.** Unsaturated water dissolves the following amount when precipitate is present. It is the
first-order dissolution $`dC/dt = (k/v_h)(C_s - C)`$ with the mass-transfer coefficient $`k`$ (`wq_kdis`) solved exactly
within the step; without `wq_kdis`, $`k \to \infty`$ (instantaneous up to saturation). A dissolution rate proportional to
the difference from the saturation concentration is the standard treatment[^noyes1897].

```math
\Delta c_q = \min\left[(C_s v_h - c_q)\left(1 - e^{-k\,\Delta t/v_h}\right),\ B\right]
```

The concentration after instantaneous dissolution (dis) is $`\min(C_s,\ B_0/h_0)`$: 300 g/L in the west (40 kg/m² of
precipitate remains) and 150 g/L in the east (the precipitate runs out). Dissolution with a rate (disk) agrees with the
following analytical solution whatever the time step, as long as the depth and the precipitate are constant (a property of
the formula; Run.sh runs only Δt = 10 s); the east runs out of precipitate at 1386 s, $`\ln 2`$ times the time constant
$`h_0/k`$ = 2000 s.

```math
C(t) = \min\left[C_s\left(1 - e^{-k t/h_0}\right),\ \frac{B_0}{h_0}\right]
```

**Dissolution by infiltrating water and the cap on the subsurface concentration.** Water soaking into the ground dissolves
precipitate up to saturation and carries it to the subsurface mass pool. For rain on dry ground (infiltrating water at
concentration 0) without `wq_kdis`, the dissolution of a step is $`\min(C_s f_x,\ B)`$, and the total infiltration $`F`$
brings in $`m_{\mathrm{in}} = \min(B_0,\ C_s F)`$ (west: 300 g/L × 36.5 mm = 10.95 kg/m²; east: all of the 0.5 kg/m²).
Below ground, the concentration that moves with the water is $`\min(c_g/h_g,\ C_s)`$, and pumped water carries $`1/R`$ of it.
The subsurface mass $`c_g`$ and storage $`h_g`$ of a well cell advance as follows, with the total pumped water $`D_p`$ split
over $`N`$ steps.

```math
c_g^{n+1} = c_g^n - \frac{\min\left(c_g^n/h_g^n,\ C_s\right)}{R}\,\frac{D_p}{N},
\qquad
h_g^{n+1} = h_g^n - \frac{D_p}{N},
\qquad
c_g^0 = m_{\mathrm{in}},\quad h_g^0 = F
```

In the west the groundwater is exactly at the solubility; pumping removes water faster than substance and the concentration
rises above the solubility, but the moving concentration is capped at $`C_s`$, so the well carries out $`C_s D_p/R`$ =
2.7 kg/m². In the east the water is below the solubility, so the well carries out in proportion to the concentration.
Judging precipitation only by comparing the water-column concentration with the solubility, judging drying by the threshold depth,
and assuming that infiltrating water dissolves up to saturation are simplifications of ENCflow's own.

**Water entering from the sea.** Sea cells under the sea mask hold no mass (developer.md §30.8); with `wq_sea_conc`, faces
whose upstream side is a sea cell carry that concentration (the map C shows the given concentration at sea cells). There is
no other input, so the concentration of the water on land is $`C_{\mathrm{sea}}`$ everywhere, and the ledger closes as
follows.

```math
M_{\mathrm{surface}}(t) = I_{\mathrm{sea}}(t) - O_{\mathrm{sea}}(t)
```

**Initial-concentration map.** The initial water holds the concentrations of `fn_wq_c0`. The water does not move, mixing does
not cross the dry ridge, and there is no concentration difference within each side of the ridge, so the given values stay
unchanged.

**Time series of potential evapotranspiration.** `evap_val` is interpolated linearly at every step and folded by the cyclic
forcing $`t_{\mathrm{cycle}}`$. The water is 1 m deep and does not run out, so the cumulative evaporation is the integral of
the potential evapotranspiration: 24 mm per cycle and 48 mm per day (the storage height goes from 1 m to 0.952 m).

```math
E(T) = \int_0^T \mathrm{PET}(t)\,dt,
\qquad
E(12\ \mathrm{h}) = \frac{1}{2} \times 0.5\ \mathrm{day} \times 96\ \mathrm{mm/day} = 24\ \mathrm{mm}
```

The computed cumulative value equals $`E(T) + (\Delta t/2)\,\mathrm{PET}(T)`$ at every record time $`T`$ (the same as the
sum counted with the potential evapotranspiration at the end time of each step; a derived quantity checked on the 9 rows of
`evap.csv`). At the end of a cycle, where the potential evapotranspiration is 0, it equals the integral.

| Symbol | Meaning | Unit |
|---|---|---|
| $`C`$ | Concentration | mg/L = g/m³ |
| $`c_q`$ | Substance in the water column (per unit area) | g/m² |
| $`v_h`$, $`h`$ | Depth ($`v_h`$ is the rectangular equivalent that accounts for the cross-section shape; equal to $`h`$ in this test) | m |
| $`D`$ | Horizontal mixing coefficient | m²/s |
| $`\sigma_x^2`$, $`\sigma_y^2`$, $`\sigma_{xy}`$ | Variances in x and y and covariance of the distribution (with cell-centre coordinates) | m² |
| $`\sigma_s^2`$ | Variance along the river (distance summed over the link lengths) | m² |
| $`w_k`$, $`d`$ | Weight $`l_k/\Delta r_k`$ of link $`k`$, diagonal share | — |
| $`W`$, $`\Delta r_{n+1/2}`$ | River width (`fn_width`), centre distance between channel cells $`n`$ and $`n+1`$ | m |
| $`\Delta x_k`$, $`\Delta y_k`$ | Displacement to the neighbouring cell in the direction of link $`k`$ | m |
| $`a`$ | Fraction of the area open to water (porosity × channel plan-area fraction; output A0000) | — |
| $`A`$, $`A_{\mathrm{tot}}`$ | Cell area (100), domain area | m² |
| $`I_{\mathrm{point}}`$ | Injected mass (in_point_g of the ledger) | g |
| $`C_s`$ | Solubility (`wq_csat`) | mg/L |
| $`m`$, $`m_0`$ | Substance in the water column of the domain (mass_surface_g of the ledger) and its initial amount | g |
| $`B`$, $`B_0`$ | Precipitate (surface buildup pool; map B) and its initial amount | kg/m² |
| $`B_{\mathrm{tot}}`$, $`M_0`$ | Precipitate of the domain (mass_pool_g of the ledger), total initial precipitate | g |
| $`P`$, $`S`$ | Cumulative precipitation and dissolution (precip_g, dissol_g) | g |
| $`e`$ | Evaporation rate | m/s |
| $`h_0`$, $`h_b`$ | Initial depth, depth before the evaporation of the step | m |
| $`d_d`$ | Threshold depth | m |
| $`\Delta t`$ | Time step | s |
| $`k`$ | Mass-transfer coefficient of dissolution (`wq_kdis`) | m/s |
| $`F`$, $`f_x`$ | Total rain that soaked in, infiltration of a step | m |
| $`m_{\mathrm{in}}`$ | Substance that entered the ground | g/m² |
| $`c_g`$, $`h_g`$ | Subsurface mass pool (map Cg), subsurface storage (map Hg) | g/m², m |
| $`R`$ | Retardation factor of subsurface transport (`wq_rg`) | — |
| $`D_p`$, $`N`$ | Total water pumped from a well cell (as depth), its number of steps | m, — |
| $`O_{\mathrm{intake}}`$, $`T_{\mathrm{gw}}`$, $`M_{\mathrm{gw}}`$ | Cumulative amounts carried out by wells and brought below ground by infiltration, subsurface mass (out_intake_g, to_gw_g, mass_gw_g) | g |
| $`C_{\mathrm{sea}}`$ | Concentration of water entering from the sea (`wq_sea_conc`) | mg/L |
| $`I_{\mathrm{sea}}`$, $`O_{\mathrm{sea}}`$, $`M_{\mathrm{surface}}`$ | Cumulative amounts entering from and leaving to the sea, surface mass (in_sea_g, out_sea_g, mass_surface_g) | g |
| $`\mathrm{PET}`$, $`E`$ | Potential evapotranspiration, cumulative evaporation (as depth) | mm/day, mm |

## Pass criteria

`Run.sh` runs the 16 configurations serially, and `Check_cases.sh` calls `Check_wqsalt.py` with the arguments of each
configuration to judge criteria 1–12 below. The map number N is the output number (0 is the start; the times are in
`FILENUMBER.csv`). Ledger values are columns of `wq.csv`, from the last row unless stated otherwise.

**1. mix and mixriv: growth of the variance.** The increment $`\Delta`$ from map 1 (200 s) to map 3 (600 s) is computed in mix
from moments in cell-centre coordinates. $`\sum C`$ is the sum over the map (proportional to the mass, since the depth is a uniform 1 m).

```math
\frac{\left|\Delta\sigma_x^2 - 2D(t_2 - t_1)\right|}{2D(t_2 - t_1)} \le 10^{-5},
\qquad
\frac{\left|\Delta\sigma_y^2 - 2D(t_2 - t_1)\right|}{2D(t_2 - t_1)} \le 10^{-5},
\qquad
\frac{\left|\Delta\sigma_{xy}\right|}{2D(t_2 - t_1)} \le 10^{-5}
```

```math
\frac{\left|\sum C(t_2) - \sum C(t_1)\right|}{\sum C(t_1)} \le 10^{-6},
\qquad
\frac{\left|m - I_{\mathrm{point}}\right|}{I_{\mathrm{point}}} \le 10^{-12}
```

In mixriv, the variance along the river $`\sigma_s^2`$ is computed for each river with the distance $`s`$ summed over the link
lengths and the cell mass $`C\,a\,h\,A`$ as the weight ($`a`$ is the plan-area fraction of A0000). The change of the mass
$`M`$ of each river, the concentration on the land, the ledger and the total mass of the map are checked as well.

```math
\frac{\left|\Delta\sigma_s^2 - 2D(t_2 - t_1)\right|}{2D(t_2 - t_1)} \le 10^{-5},
\qquad
\frac{\left|M(t_2) - M(t_1)\right|}{M(t_1)} \le 10^{-6},
\qquad
\max_{\mathrm{land}} \left|C\right| = 0
```

```math
\frac{\left|m - I_{\mathrm{point}}\right|}{I_{\mathrm{point}}} \le 10^{-12},
\qquad
\frac{\left|\sum C\,a\,h\,A - I_{\mathrm{point}}\right|}{I_{\mathrm{point}}} \le 10^{-6}
```

**2. mixflow: a uniform concentration stays uniform.** Maps 1, 2 and 3 (100, 200 and 300 s), cells deeper than 1 cm,
$`C_0`$ = 100 mg/L.

```math
\max \left|C - C_0\right| \le 10^{-5}\,C_0
```

**3. mixwall: a dry ridge passes no mixing.** Map 2 (2 h). East is columns 22–40, west is columns 1–20.

```math
\max_{\mathrm{east}} \left|C\right| = 0,
\qquad
\frac{\max_{\mathrm{west}} C - \min_{\mathrm{west}} C}{\overline{C}_{\mathrm{west}}} \le 0.05,
\qquad
\frac{\left|\sum C\,h\,A - I_{\mathrm{point}}\right|}{I_{\mathrm{point}}} \le 10^{-6}
```

**4. mixbank, mixsea and mixplot: virtual walls pass no mixing.** Map 2 (2 h). Inside is the side enclosed by the wall
that holds the substance (all rows of columns 1–20 for mixbank and mixsea; plot 1 = columns 2–20 and rows 2–19 for mixplot),
and outside is every other cell (the channel, the sea side, plot 2 and the outer non-paddy ring).

```math
\max_{\mathrm{outside}} \left|C\right| = 0,
\qquad
\frac{\max_{\mathrm{inside}} C - \min_{\mathrm{inside}} C}{\overline{C}_{\mathrm{inside}}} \le 0.05,
\qquad
\frac{\left|\sum C\,h\,A - I_{\mathrm{point}}\right|}{I_{\mathrm{point}}} \le 10^{-6}
```

**5. mixgv and mixwd: mass is conserved across cells of different fractions, and the concentration becomes uniform.** Map 2
(mixgv 4 h, mixwd 12 h). $`a`$ is A0000, $`\overline{C}`$ is the mean concentration over all cells, and
$`C_\infty = I_{\mathrm{point}} / \sum a\,h\,A`$.

```math
\frac{\max C - \min C}{\overline{C}} \le 10^{-5},
\qquad
\frac{\left|\overline{C} - C_\infty\right|}{C_\infty} \le 10^{-5}
```

```math
\frac{\left|m - I_{\mathrm{point}}\right|}{I_{\mathrm{point}}} \le 10^{-12},
\qquad
\frac{\left|\sum C\,a\,h\,A - I_{\mathrm{point}}\right|}{I_{\mathrm{point}}} \le 10^{-6}
```

**6. sat: precipitation by evaporation.** All rows of the ledger (every 10 min). $`m_{\mathrm{f}}`$ is the formula for
$`m(t)`$ above ($`m_0`$ at t = 0, and 0 when $`h_b \le`$ 1 mm). In addition, at least 5 rows must be in the middle of
precipitation ($`0 < m_{\mathrm{f}} < m_0`$) and at least 3 rows after drying ($`m_{\mathrm{f}} = 0`$).

```math
\max_t \frac{\left|m - m_{\mathrm{f}}\right|}{m_0} \le 3\times 10^{-7},
\qquad
\max_t \frac{\left|m + B_{\mathrm{tot}} - m_0\right|}{m_0} \le 3\times 10^{-7},
\qquad
\max_t \frac{\left|P - S - B_{\mathrm{tot}}\right|}{m_0} \le 3\times 10^{-7}
```

**7. dis: instantaneous dissolution.** All cells of the west half (columns 1–5) and the east half (columns 6–10) of map 1
(100 s). $`B_{0,\mathrm{W}}`$ is the initial precipitate of the west.

```math
\frac{\left|C - \min(C_s,\ B_0/h_0)\right|}{C_s} \le 10^{-6},
\qquad
\frac{\left|B - \left(B_0 - \min(C_s,\ B_0/h_0)\,h_0\right)\right|}{B_{0,\mathrm{W}}} \le 10^{-6},
\qquad
\frac{\left|m + B_{\mathrm{tot}} - M_0\right|}{M_0} \le 3\times 10^{-7}
```

**8. disk: dissolution with a rate.** All records of the probes P1 and P2 (every 200 s; the time is the printed minutes
(5 decimals) rounded to a multiple of 200 s). In addition, at least 3 points must be rising, and in the east, where the
precipitate runs out, at least 3 points must be at the cap.

```math
\max_t \frac{\left|C(t) - \min\left[C_s\left(1 - e^{-k t/h_0}\right),\ B_0/h_0\right]\right|}{C_s} \le 10^{-9}
```

**9. inf: dissolution by infiltrating water and the cap on the subsurface concentration.** Map 1 (4 h). $`F`$ is the
subsurface storage Hg of the cell (1, 1), which has no well; it is first checked to be within 3 % of the nominal 36 mm. In
all cells of each half, $`c_{g,\mathrm{f}}`$ is $`c_g^N`$ of the formula above in the well cell and $`m_{\mathrm{in}}`$ in the
other cells, and $`h_{g,\mathrm{f}}`$ is $`F - D_p`$ in the well cell and $`F`$ in the other cells ($`B`$ is the map B in
g/m²).

```math
\frac{\left|F - 0.036\right|}{0.036} \le 0.03,
\qquad
\frac{\left|c_g - c_{g,\mathrm{f}}\right|}{C_s F} \le 2\times 10^{-6},
\qquad
\frac{\left|h_g - h_{g,\mathrm{f}}\right|}{F} \le 2\times 10^{-6},
\qquad
\frac{\left|B - (B_0 - m_{\mathrm{in}})\right|}{B_{0,\mathrm{W}}} \le 2\times 10^{-6}
```

For the ledger, the amount carried out by the wells $`O_{\mathrm{intake}}`$ must match the sum $`O_{\mathrm{f}}`$ of
$`(m_{\mathrm{in}} - c_g^N)A`$ over the two wells, the whole must close, and dissolution $`S`$ must equal infiltration
$`T_{\mathrm{gw}}`$ (what infiltrating water dissolves is counted in both).

```math
\frac{\left|O_{\mathrm{intake}} - O_{\mathrm{f}}\right|}{O_{\mathrm{f}}} \le 3\times 10^{-7},
\qquad
\frac{\left|m + B_{\mathrm{tot}} + M_{\mathrm{gw}} + O_{\mathrm{intake}} - M_0\right|}{M_0} \le 3\times 10^{-7},
\qquad
\frac{\left|S - T_{\mathrm{gw}}\right|}{T_{\mathrm{gw}}} \le 3\times 10^{-7}
```

**10. sea: concentration of water entering from the sea.** The concentration in land cells deeper than 1 cm (columns 2–24) and
in the sea cells (column 1) of maps 1, 2 and 3 (10, 20 and 30 min). The ledger uses all rows (every minute), and the last row
must show both flood and ebb ($`I_{\mathrm{sea}} > 0`$, $`O_{\mathrm{sea}} > 0.05\,I_{\mathrm{sea}}`$).

```math
\left|C - C_{\mathrm{sea}}\right| \le 10^{-5}\,C_{\mathrm{sea}},
\qquad
\frac{\max_t \left|I_{\mathrm{sea}} - O_{\mathrm{sea}} - M_{\mathrm{surface}}\right|}{\max_t I_{\mathrm{sea}}} \le 3\times 10^{-7}
```

**11. c0map: the initial-concentration map is kept.** Maps 0, 1 and 2 (0, 300 and 600 s). West is columns 1–20, east is
columns 22–40.

```math
\left|C_{\mathrm{west}} - 100\right| \le 10^{-5} \times 100,
\qquad
\left|C_{\mathrm{east}} - 300\right| \le 10^{-5} \times 300\ \mathrm{mg/L}
```

**12. evts: cumulative evaporation.** ev_total_m3 ($`V`$) of the rows of `evap.csv` nearest to half and to the end of the
run $`T_{\mathrm{end}}`$ = 1 day, and the last storage height $`S_{\mathrm{end}}`$ of `Log.txt`. $`E_{\mathrm{tot}}`$ = 0.048 m.

```math
\frac{\left|V(t) - (t/T_{\mathrm{end}})\,E_{\mathrm{tot}}\,A_{\mathrm{tot}}\right|}{E_{\mathrm{tot}}\,A_{\mathrm{tot}}} \le 3\times 10^{-7}\quad (t = T_{\mathrm{end}}/2,\ T_{\mathrm{end}}),
\qquad
\left|S_{\mathrm{end}} - (1.0 - E_{\mathrm{tot}})\right| \le 10^{-12}\ \mathrm{m}
```

## Results

![Results 1: growth of the variance, precipitation, dissolution, removal by wells, the sea ledger, cumulative evaporation minus the integral](figs/result.webp)

**Figure 3** Comparison with theory and formulas. (a) Variance of the distribution of mix, variance along the
rivers of mixriv, and the theoretical line of slope 2D. (b) Substance in the water column and precipitate of sat (per m²) with the formulas. (c) Probe concentrations of disk with
the analytical solution, and the concentration of dis at 100 s (triangles). (d) Cumulative removal by the wells of inf with
the formula. The dashed line is the formula without the concentration cap, for reference; the cap reduces the removal by the
west well. (e) Ledger of sea. (f) Cumulative evaporation of evts minus the integral. It returns to 0 at the end of each cycle
(the judged times).

![Results 2: values of all criteria and their tolerances](figs/result_check.webp)

**Figure 4** Values of all criteria (dots) and tolerances (grey bars, per row). Open circles are 0, drawn at the left end.
The rows "mixwall: concentration east" (east of the ridge), "mixbank, mixsea, mixplot: concentration outside" the wall and
"mixriv: concentration on the land" must be exactly 0.

| Configuration | Judged quantity | Computed | Tolerance | Verdict |
|---|---|---|---|---|
| mix | Variance increment (x, y) | 399.999999 m² (theory 400 m²; relative 2.6e-9) | ≤ 1e-5 | Pass |
| mix | Covariance increment / theoretical increment, mass of the map, ledger | 2.6e-18, 3.7e-9, 0 | ≤ 1e-5, 1e-6, 1e-12 | Pass |
| mixflow | Deviation of the concentration (sloshing with depths 0.849–1.212 m) | 0 (3 outputs) | ≤ 1e-5 × 100 mg/L | Pass |
| mixwall | Concentration east, spread of the concentration west, mass of the map | 0, 0 (uniform at 0.25 mg/L), 1.0e-8 | = 0, ≤ 0.05, ≤ 1e-6 | Pass |
| mixbank, mixsea, mixplot | Concentration outside the wall, spread of the concentration inside, mass of the map | 0, 0 (uniform at 0.25, 0.25 and 0.292398 mg/L), 1.0e-8, 1.0e-8 and 3.4e-8 | = 0, ≤ 0.05, ≤ 1e-6 | Pass |
| mixgv | Spread of the concentration, concentration vs injection ÷ volume, ledger, mass of the map | 0, 0.462963 mg/L (6.7e-9), 0, 6.7e-9 | ≤ 1e-5, 1e-5, 1e-12, 1e-6 | Pass |
| mixwd | Same | 0, 0.359454 mg/L (2.3e-8), 0, 2.3e-8 | Same | Pass |
| mixriv | Increment of the variance along the river (east–west, winding, diagonal) | 400.000016, 399.999998, 399.999995 m² (theory 400 m²; relative 4.0e-8, 3.8e-9, 1.2e-8) | ≤ 1e-5 | Pass |
| mixriv | Change of the mass of each river, concentration on the land, ledger, mass of the map | 2.7e-8 or less, 0, 0, 1.9e-8 | ≤ 1e-6, = 0, ≤ 1e-12, ≤ 1e-6 | Pass |
| sat | Difference from the formula, closure, precipitation − dissolution − precipitate | 6.7e-9, 6.0e-9, 0 (9 rows in the middle of precipitation, 7 rows after drying) | ≤ 3e-7 | Pass |
| dis | Concentration and remaining precipitate, closure | West 300.0 g/L and 40.0 kg/m², east 150.0 g/L and 0.0 kg/m² (difference 0), 0 | ≤ 1e-6, 3e-7 | Pass |
| disk | Difference of probes from the analytical solution / $`C_s`$ | West 1.6e-11 (31 rising points), east 1.5e-11 (7 rising, 24 at the cap) | ≤ 1e-9 | Pass |
| inf | Rain that soaked in | 36.500 mm (1.4 % from the nominal 36 mm) | ≤ 3 % | Pass |
| inf | Subsurface mass, storage and precipitate | 10.95 (west) and 0.50 kg/m² (east) entered the ground; 8.2500 and 0.3560 kg/m² in the well cells (Cg 1.5e-8, Hg 2.1e-8, B 1.6e-9) | ≤ 2e-6 | Pass |
| inf | Removal by wells, overall closure, dissolution = infiltration | 284.40 kg (1.4e-8), 7.8e-10, 0 | ≤ 3e-7 | Pass |
| sea | Deviation of the concentration, ledger | 0 (184 land cells, 3 outputs), 3.0e-8 (in 1.0096e9 g, out 8.0948e8 g) | ≤ 1e-5, 3e-7 | Pass |
| c0map | Deviation of the concentration | 0 (3 outputs) | ≤ 1e-5 | Pass |
| evts | Cumulative evaporation, storage height | 240.00000 m³ (12 h) and 480.00000 m³ (24 h), 0.952 m (difference 0) | ≤ 3e-7, 1e-12 m | Pass |

- The variance grows by 2D per second in both x and y, and the covariance does not grow (Figure 3 (a)). 3σ of the cloud at
  600 s is 73 m, with no effect from the walls.
- In the three rivers of mixriv, one fifth as wide as the cell, the variance along the river grows at the same rate. A
  computation that also multiplies the area of the links between channel cells by the plan-area fraction counts the river
  width twice: the increment falls to 80 m² in the east–west river (0.2 times, the plan-area fraction), 85 m² in the winding
  river and 113 m² in the diagonal river, and fails criterion 1 (values checked with an executable that multiplies the
  plan-area fraction).
- The concentrations of mixgv, mixwd and mixwall are already uniform to the single-precision spread (6e-8 for mixwall, 0 for
  the others) at the output before the judged map (2 h, 6 h and 1 h, against judged maps at 4 h, 12 h and 2 h). The criteria
  check conservation of mass and the final uniformity; the speed at which the substance crosses the porosity boundary or the
  channel column is not checked.
- The concentration outside the wall stays 0 in mixbank, mixsea and mixplot, and inside it is already uniform to the
  single-precision spread (6e-8 or less) at the 1 h output. A computation that does not stop mixing at the wall edges mixes
  the substance over the whole box in 2 h to a uniform 0.125 mg/L (10 kg ÷ 80000 m³) and fails the first formula of
  criterion 4 (values checked with an executable without the wall test on the edges).
- The substance in the water column of sat decreases along $`C_s h_b`$ from 3.33 h, when precipitation starts (Figure 3 (b)).
  The output concentration exceeds the solubility by up to 1.7 % (4.83 h, depth 1.7 cm). This is the size of
  $`e\,\Delta t/h`$, and the formula of the criterion includes it because it uses $`h_b`$ (derived quantity; not judged).
- dis reaches the formula value in the first step, and disk follows the analytical solution within 1.6e-11 of the
  solubility. The east levels off at 150 g/L at 1386 s, and the west is at 285 g/L at 6000 s (Figure 3 (c)).
- The west well of inf carries out only 2.7 kg/m² because the moving concentration is capped at the solubility, and
  8.25 kg/m² remains in the well cell. The east well carries out 0.144 kg/m². Without the concentration cap, the two wells
  would carry out 329.7 kg (a reference value from the formula; not run with ENCflow). The cap reduces the removal by 45 kg
  (Figure 3 (d)).
- The rain that soaks in at inf is 36.5 mm. Rain is updated every minute (6 steps) to the value at the end time of that
  step, so the 60 min value of 36 mm/h is used for the steps up to 60 min 50 s, and the update at 61 min makes it 0
  (36 mm/h × 3650 s = 36.5 mm; no value in the middle of the ramp is used). The first formula of criterion 9 compares with
  the nominal 36 mm, so its margin is small (1.4 % against 3 %); the other formulas use the 36.5 mm read from the subsurface
  storage of the cell without a well.
- In sea, 1010 t of substance enters from the sea and 810 t leaves to the sea, and 200 t remains on land at 30 min
  (Figure 3 (e)). The land depth at 30 min is 0.301–0.316 m, not yet still water at the tide level of 1.3 m (depth 0.3 m,
  substance 193 t). The criteria do not require equilibrium.
- The cumulative evaporation of evts equals the integral at the end of each cycle (12 h, 24 h) and is larger by
  $`(\Delta t/2)\,\mathrm{PET}`$ in between (at most 0.033 mm, at 6 h and 18 h; Figure 3 (f)). The criteria look only at the
  ends of the cycles.

## Limitations

- Mixing is checked in still water and in water sloshing in a closed box. The apparent mixing in a flowing river, where it
  overlaps with numerical diffusion, is not checked (the size of numerical diffusion is in
  [test/tracer](../../tracer/en/README.md)). The coefficient is uniform over the domain.
- The open fraction of links with porosity and of links between a channel cell and a non-channel cell (the smaller of the two
  sides) is a rough simplification; what is checked is conservation of mass and the final uniformity. Mixing in rivers
  narrower than the cell is checked only for rivers of constant width that run as a single chain of cells (changes of width,
  confluences and channel cells two or more abreast are not checked). Mixing in cells with a cross-section shape σ is not
  checked.
- Virtual walls are checked in still water below the crest. A wall during overflow (mixing does not pass; only what the
  water flowing over it carries moves) and an open breach (not a wall) are not checked.
- Maps are written in single precision and the ledger `wq.csv` with 8 significant digits, so differences computed from maps
  or the ledger are not visible below about a relative 1e-8.
- The solubility is one constant; changes with temperature or other ions, reactions between substances and the order of
  precipitation are not represented. Concentration does not act on the flow. The output concentration can exceed the
  solubility by $`e\,\Delta t/h`$ (more just before drying).
- Dissolution is checked in water of constant depth. The substance of a thin film at or below the threshold depth moves to the
  precipitate, so with `wq_kdis` the release of substance is delayed in cells at the wet–dry edge (developer.md §145.3).
- inf is a bucket type without lateral flow; dissolution by infiltrating water with `wq_kdis`, and the concentration cap on
  lateral flow and seepage, are not checked (the cap is checked with well pumping).
- The concentration of water entering from the sea is one value and cannot vary in space or time. Groundwater exchanges no
  water with sea cells (except at the sea-side boundary of the fresh–salt two-layer model), so only water entering over the
  surface counts.
- evts uses only one uniform series, and the cumulative value in the middle of a cycle is larger than the integral by
  $`(\Delta t/2)\,\mathrm{PET}`$.
- Save and restart are not checked. Run_MPI.sh compares N ranks with 1 rank, not with the result of the serial build.

## How to run

```
make
./Run.sh            # serial (16 configurations, about 45 s or less)
./Run_MPI.sh 2      # MPI (N ranks; default 2, up to 4)
python3 Fig.py      # draws Figures 1–4 into figs/ (python3 Fig.py en draws the English versions into en/figs/)
```

`Run.sh` runs the 16 configurations (`param_<name>.txt`) in turn (screen output to `Screen.log`) and stops if any of them
ends abnormally. `Check_cases.sh` then judges criteria 1–12, and PASS means all of them pass. There is no reference.
`Run_MPI.sh` runs the 16 configurations on N ranks; the 11 configurations with transport across band boundaries (mix,
mixflow, mixwall, mixbank, mixsea, mixplot, mixgv, mixwd, mixriv, sea, c0map) are also run on 1 rank with the same executable (`result_<name>_np1`), and
`Log.txt`, `wq.csv` and the last concentration map `C9998.bil` are compared byte by byte between N ranks and 1 rank. It then
judges criteria 1–12. `Fig.py` reads the results of Run.sh.

| File | Content |
|---|---|
| `param_<name>.txt` | Settings of the 16 configurations |
| `data_wqsalt/` | Inputs (stepped depth, ridge terrain, precipitate, sea mask, initial concentration, porosity, channel mask and channel width, terrain of the three rivers, sea-side mask, paddy plot numbers) |
| `make_data.py` | Regenerates `data_wqsalt/` |
| `Run.sh`, `Run_MPI.sh` | Runs and checks |
| `Check_cases.sh` | Checks of all configurations (calls `Check_wqsalt.py` with the arguments of each configuration) |
| `Check_wqsalt.py` | Body of the checks (Python standard library only) |
| `Fig.py` | Figures 1–4 |
| `result_<name>/` | Results (maps C, H, B, Cg, Hg, A; ledger `wq.csv`; evaporation `evap.csv`; probes; `Log.txt`) |

## Related documents

- [Water quality](../../../docs/en/users_guide/wq.md) — horizontal mixing, concentration by evaporation with precipitation and dissolution, the concentration of water entering from the sea and the initial concentration, transport through groundwater
- [Water-quality explanation](../../../docs/en/users_guide/wq_models.md) §7 (horizontal mixing) and §8 (concentration by evaporation, precipitation and dissolution)
- [Evapotranspiration](../../../docs/en/users_guide/forcing.md#evapotranspiration-list_evap), [tide and sea level](../../../docs/en/users_guide/tide.md), [groundwater](../../../docs/en/users_guide/gwflow.md) (well pumping)
- Virtual walls: [channel levees](../../../docs/en/users_guide/channel.md#levees-virtual-walls), [seawall](../../../docs/en/users_guide/geoinfo.md#seawall), [bunds of paddy plots](../../../docs/en/users_guide/paddy.md#resolved-plots-b)
- developer.md §145 (design and test results), §237.10 (mixing in rivers narrower than the cell), §30.8 (treatment of sea cells)
- [test/tracer](../../tracer/en/README.md), [test/wqbound](../../wqbound/en/README.md), [test/saltledger](../../saltledger/en/README.md),
  examples [examples/terminal_lake](../../../examples/terminal_lake/en/README.md) and [examples/irrigation_salt](../../../examples/irrigation_salt/en/README.md)

## References

[^fischer79]: Fischer, H. B., List, E. J., Koh, R. C. Y., Imberger, J. and Brooks, N. H. (1979): *Mixing in Inland and Coastal Waters*. Academic Press.
[^noyes1897]: Noyes, A. A. and Whitney, W. R. (1897): The rate of solution of solid substances in their own solutions. *J. Am. Chem. Soc.*, 19, 930–934.
