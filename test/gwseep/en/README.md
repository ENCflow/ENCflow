# test/gwseep — ledger closure of the groundwater pathway of water quality (infiltration → lateral flow → seepage)

> English mirror of test/gwseep/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A water-quality substance (`fn_wq`) enters the groundwater with the infiltrating water, is carried by the lateral groundwater
flow and returns to the surface with seepage
([“Transport through groundwater” in the water-quality chapter](../../../docs/en/users_guide/wq.md#transport-through-groundwater-infiltration--lateral-flow--seepage)).
This case runs that pathway for 90 minutes on a slope with walls on all four sides. It compares the identities of the ledger
`wq.csv` that follow from conservation (groundwater mass = cumulative infiltration − cumulative seepage, surface + groundwater =
the initial 4000 g), and checks that the surface concentration stays at the initial 100 mg/L and that the groundwater mass does
not move with the retardation factor `wq_rg = 1e12`. The
equations are in §4 of [water-quality models](../../../docs/en/users_guide/wq_models.md#4-infiltration-and-transport-through-groundwater).

The ledger closes within the printed digits of `wq.csv` (8 significant digits; relative 1.2e-8 or less). Almost all the
infiltration happens in the first 10 minutes, while the surface water runs down the slope (862.6 g at 90 min, 22 % of the
initial total mass); after that the groundwater of the soil layer on the slope seeps out under the ponded water at the east
end (252.9 g at 90 min). The concentration of the surface cells with water stays at the initial 100 mg/L at every output
(100.0000 in the 4 decimals printed in the maps). With `wq_rg = 1e12` the seepage is 7.2e-11 g (8.3e-14 of the infiltration).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: slope with walls on all sides, soil layer, paths of the mass](figs/setup.webp)

**Figure 1** Setup. (a) Plan. Water 0.05 m deep at 100 mg/L is placed on every cell of a 40 × 20 cell slope (gradient 0.1 down to
the east). (b) Long section. A soil layer 0.2 m thick lies below the ground surface. The surface water enters the soil layer at a
constant infiltration capacity, the groundwater in the soil layer flows along the slope, and it seeps to the surface where the
soil layer is full. (c) Paths of the mass. Infiltration carries the mass at the surface concentration, and lateral flow and
seepage carry it at 1/R of the groundwater concentration (R is the retardation factor `wq_rg`).

| Item | Value |
|---|---|
| Domain and grid | 40 × 20 cells, Δx = Δy = 1 m. Ground level from 3.9 m at the west end to 0 m at the east end (gradient 0.1; `data_gwseep/z.txt`). Walls on all four sides |
| Initial state | depth 0.05 m (every cell), concentration 100 mg/L. Total mass 4000 g, total water 40 m³. No groundwater |
| Infiltration | Green-Ampt (`f_gwvertical = 2`), K_sv = 360 mm/h, ψ_f = 0 (constant infiltration capacity) |
| Soil layer and lateral flow | soil layer 0.2 m, specific yield 0.2 (storage capacity 0.04 m, 32 m³ over the domain). Nonlinear Boussinesq (`f_gwlateral = 1`), K_sh = 36,000 mm/h, updated every step |
| Water quality | no decay, settling or external load. Carried by infiltration (`f_wq_infil` default 1) |
| Roughness and time step | n = 0.03, dt = 0.1 s |
| Output | `wq.csv` every 10 min. Maps of concentration C and depth H every 45 min (`dt_file = 2700`) and at the end |

| Configuration | param | R (`wq_rg`) | Duration | Results | Items judged |
|---|---|---|---|---|---|
| Base | `param.txt` | 1 (default) | 90 min | `result/` | 1, 2, 4 |
| Immobilization | `param_rg.txt` | 1e12 | 30 min | `result_rg/` | 3 |

## Theory

**Mass balance.** With walls on all four sides and no decay or external load, the mass only moves between the surface water and
the groundwater in the soil layer. The surface mass $`M_s`$, the groundwater mass $`M_g`$, the cumulative infiltration
$`F_{in}`$ and the cumulative seepage $`F_{out}`$ satisfy the following identities.

```math
\frac{dM_g}{dt} = \frac{dF_{in}}{dt} - \frac{dF_{out}}{dt},
\qquad
M_g(0) = 0
\quad\Longrightarrow\quad
M_g(t) = F_{in}(t) - F_{out}(t)
```

```math
M_s(t) + M_g(t) = M_0 = C_0\,h_0\,A = 100 \times 0.05 \times 800 = 4000\ \mathrm{g}
```

**Entrainment equations.** The infiltration $`f_x`$ carries the column mass of the surface in the same proportion as the water,
and the lateral groundwater discharge $`q`$ and the seepage $`f_s`$ carry $`1/R`$ of the groundwater concentration
$`c_g/h_g`$. $`R`$ is the retardation factor of linear equilibrium sorption[^freeze79], and the substance moves at $`1/R`$ of the
groundwater velocity. The equations below are the form for this setup, which uses neither Kd partitioning nor building porosity
(the general form is in wq_models.md §4).

```math
\Delta c_q = -\,c_q\,\frac{f_x}{h + f_x},
\qquad
q_m = \frac{1}{R}\,\frac{c_{g,up}}{h_{g,up}}\,q,
\qquad
\Delta c_g^{\,seep} = -\frac{1}{R}\,c_g\,\frac{f_s}{h_g + f_s}
```

**The concentration does not change.** All water starts at the same concentration $`C_0`$ and every path carries the mass as
“amount of water × concentration”, so for $`R = 1`$ the solution of the continuity equations keeps the surface and groundwater
concentrations at $`C_0`$ everywhere. A computed concentration that departs from $`C_0`$ shows a mismatch between the updates
of the water and of the mass (item 4). Infiltration carries the mass before the lateral groundwater flow, so the groundwater
concentration that the lateral flow and seepage carry includes both the water that infiltrated in the same step and its mass
([water-quality models §4](../../../docs/en/users_guide/wq_models.md#4-infiltration-and-transport-through-groundwater)).

```math
\frac{c_q}{h} = \frac{c_g}{h_g} = C_0 \quad (R = 1)
```

**Immobilization.** As $`R \to \infty`$, lateral flow and seepage carry no mass, and the mass that infiltrated stays in the cell
it entered. The seeping water is clean, so the ponded surface water is diluted.

```math
F_{out} \to 0,
\qquad
M_g(t) \to F_{in}(t)
\qquad
(R \to \infty)
```

**Movement of the water.** The infiltration capacity $`K_{sv}`$ = 360 mm/h = 1e-4 m/s takes 0.05 m of water into the soil in
500 s. The surface water runs down the slope and gathers at the east end, and on its way down it also infiltrates into the soil
layer of the slope. The storage capacity of the soil layer, 0.2 × 0.2 = 0.04 m, is smaller than the depth of the ponded water,
so the soil layer under the ponded water becomes full. When a full cell loses water to the lateral flow, the loss is refilled
from the ponded water in the same step and the cell stays full
([groundwater models §4](../../../docs/en/users_guide/gwflow_models.md#4-lateral-flow-f_gwlateral--1)). The groundwater of the
soil layer on the slope flows east and seeps out of the full soil layer under the ponded water. The Green-Ampt
equation[^green11] reduces to the constant infiltration capacity $`K_{sv}`$ for $`\psi_f = 0`$, and the lateral flow is Darcy
flow by the nonlinear Boussinesq equation[^boussinesq04] ([groundwater](../../../docs/en/users_guide/gwflow.md)).

| Symbol | Meaning | Unit |
|---|---|---|
| $`M_s`$, $`M_g`$ | surface and groundwater mass (`mass_surface_g`, `mass_gw_g`) | g |
| $`F_{in}`$, $`F_{out}`$ | cumulative mass of infiltration and seepage (`to_gw_g`, `seep_g`) | g |
| $`M_0`$, $`C_0`$, $`h_0`$, $`A`$ | initial total mass, initial concentration (100), initial depth (0.05), area (800) | g, mg/L, m, m² |
| $`c_q`$, $`h`$ | surface mass per unit area and depth | g/m², m |
| $`c_g`$, $`h_g`$ | groundwater mass per unit area and depth of the groundwater column | g/m², m |
| $`f_x`$, $`f_s`$, $`q`$ | infiltration and seepage in one step, lateral groundwater discharge | m, m, m²/s |
| $`q_m`$ | mass flux carried by lateral flow | g/(m·s) |
| $`R`$ | retardation factor (`wq_rg`) | — |
| $`K_{sv}`$, $`\psi_f`$ | vertical saturated hydraulic conductivity, capillary pressure head at the wetting front | mm/h, m |

## Pass criteria

`Run.sh` makes four judgements, and the case passes when all of them hold. Items 2–4 are `Check_gwseep.py`; items 2 and 3 use
the last row of `wq.csv` (5400 s for the base, 1800 s for immobilization). The relative tolerance 1e-6 matches the printed
digits of `wq.csv` (8 significant digits).

**1. Agreement with the reference** (`param.txt`; `../Scripts/Run_case.sh`, `Compare_ref.sh`). Each number of `result/Log.txt`
and `result/wq.csv` is compared with the number at the same position in `reference/`, and every printed digit must agree
(ULP = 0). $`a`$ is the run value, $`b`$ the reference value and $`q`$ the last printed digit of that number.

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) = 0
```

**2. Ledger closure and active transport** (base, t = 5400 s; `Check_gwseep.py closure`).

```math
\left| (F_{in} - F_{out}) - M_g \right| \le 10^{-6}\,F_{in},
\qquad
\left| (M_s + M_g) - 4000 \right| \le 10^{-6} \times 4000,
\qquad
F_{in} > 0,
\quad
F_{out} > 0
```

**3. Immobilization** (`param_rg.txt`, R = 1e12, t = 1800 s; `Check_gwseep.py immobile`).

```math
\left| M_g - F_{in} \right| \le 10^{-6}\,F_{in},
\qquad
F_{out} \le 10^{-6}\,F_{in}
```

**4. Surface concentration** (base; `Check_gwseep.py conc`). On every cell deeper than 1 mm (the default of the dry threshold
`dd`) of the maps of concentration C and depth H in `result/` (0, 45 and 90 min and the last step; text rasters). Cells with a
depth of `dd` or less are not checked, because their concentration is written as 0 (in this configuration every cell with water
is deeper than 1 mm):

```math
\left| C - C_0 \right| \le 10^{-5}\,C_0 = 10^{-3}\ \mathrm{mg/L}
```

A correct computation deviates only by rounding, which is 0 in the printed maps (4 decimals). The tolerance leaves room for the
rounding of other builds. The concentration map with R = 1e12 is not judged. Water conservation (`S_total` in Log.txt) is
compared with the reference as a number of Log.txt in item 1.

## Results

![Results: stored mass, cumulative transfers, quantities judged, concentration of the ponded water](figs/gwseep.webp)

**Figure 2** (a) Stored mass in the base configuration. ◇ is cumulative infiltration − cumulative seepage, □ the sum of surface
and groundwater. (b) Cumulative infiltration and seepage (R = 1e12 up to 30 min; × is its groundwater mass). (c) The quantities
of items 2 and 3 at each output time. The grey band is the tolerance; the last row is judged. (d) Concentration of the base
configuration at 90 min (item 4; the colour range is the tolerance, 100 ± 1e-3 mg/L), (e) concentration with R = 1e12 at
30 min. Both enlarge the east end where the water gathers (x = 33–40 m); white cells have no water.

| Item | Quantity | Computed | Tolerance | Result |
|---|---|---|---|---|
| 1 | `Log.txt`, `wq.csv` | identical to the reference | ULP = 0 | pass |
| 2 | to_gw − seep − mass_gw | 862.60505 − 252.86693 − 609.73812 = 0 | 8.6e-4 g | pass |
| 2 | mass_surface + mass_gw | 3390.2619 + 609.73812 = 4000.0000 g (difference 2e-5 g) | 4000 ± 4e-3 g | pass |
| 2 | to_gw, seep | 862.60505 g, 252.86693 g | positive | pass |
| 3 | mass_gw − to_gw (R = 1e12) | 862.57527 − 862.57527 = 0 | 8.6e-4 g | pass |
| 3 | seep (R = 1e12) | 7.17e-11 g (8.3e-14 of to_gw) | 8.6e-4 g | pass |
| 4 | deviation of the surface concentration from 100 mg/L | 0 (4 maps; 800, 120, 120 and 120 cells deeper than 1 mm) | 1e-3 mg/L | pass |

- The surface mass falls to 3138 g at the 10 min output (groundwater 862 g), then rises with seepage and is 3390.3 g at
  90 min. At the 45 and 90 min outputs the water stands only on the six east columns (i = 35–40, 120 cells), and its level
  rises from 0.5214 m to 0.5325 m. The 14 digits of `S_total` in `Log.txt` do not move.
- Of the cumulative infiltration of 862.6 g, 862.55 g infiltrates in the first 10 min, and after that 0.032 g or less per
  10 min. The seepage per 10 min is 0.6, 24.4, 37.2, 38.1, 36.5, 34.0, 31.0, 27.5 and 23.5 g, peaking at 30–40 min. It is the
  water that flows from the soil layer of the slope to under the ponded water and seeps out.
- The residuals of the identities are 1.2e-8 or less (relative) at every output (0 at the last, 90 min). They are of the size
  of the rounding of the printed `wq.csv` (the 8th digit), with a margin of more than 80 times to the tolerance 1e-6.
- With R = 1e12, the groundwater mass equals the cumulative infiltration in every digit, and the seepage is 8.3e-14 of the
  infiltration (the same order as 1/R = 1e-12 times the seepage of 62.2 g at 30 min with R = 1). The seeping water is clean, so
  the ponded water at 30 min is diluted in the two columns at its west edge. The westernmost column of the ponded water
  (i = 35, 1.7 cm deep) is at 10.9–11.0 mg/L, the next column (i = 36) at 76.5–93.6 mg/L, and the four columns east of them at
  99.0–99.99 mg/L (Figure 2 (e)). This is because the groundwater flowing from the slope seeps out at the west edge, where it
  enters the full soil layer. The water moves in the same way whatever R is (the S columns of `Log.txt` have the same values at
  15 and 30 min in both configurations), so the cumulative infiltration at 30 min being 0.0092 g smaller than with R = 1
  (862.5753 g against 862.5845 g) comes from the diluted ponded water infiltrating.
- The concentration of the surface cells with water is 100.0000 mg/L in every map at 0, 45 and 90 min (item 4). The mean
  groundwater concentration (`mass_gw_g` divided by the water amount of `S_grnd` in `Log.txt`) is 99.9999999, 99.9999994 and
  100.0000001 mg/L at 30, 60 and 90 min, and the surface mean (computed the same way with `S_surf`) is 100.0000000, 99.9999998
  and 100.0000006 mg/L; their deviations from 100 mg/L are of the size of the printed rounding (1e-8 or less, relative). If
  infiltration carried the mass after the lateral groundwater flow, the lateral flow would carry the water that infiltrated in
  the same step without its mass, so the water and the mass would move out of step: in this configuration the surface cells
  with water would reach 100.0069 mg/L and the groundwater mean 99.9975 mg/L (the deviations are proportional to the time step
  and halve when the step is halved to 0.05 s; developer.md §30.13).
- In runs that change one advection rule at a time (computations not in Run.sh: `fn_enc = '-'` and one of
  `f_advection_bend = 1`, `f_advection_donor = 3`, `f_advection_lateral = 1` and `f_dry_head_cap = 3` added to `param.txt` and
  run serially; developer.md §114), the cumulative infiltration and seepage at 90 min change by −0.10 % and −0.21 % with
  `f_advection_bend = 1` and by 0.02 % or less with the others, and the ledger closes in the same way.

## Limitations

- When a full cell of the soil layer under the ponded water loses water to the lateral flow, the loss is refilled from the
  ponded water in the same step and the cell stays full
  ([groundwater models §4](../../../docs/en/users_guide/gwflow_models.md#4-lateral-flow-f_gwlateral--1)). This refill is
  ENCflow's own treatment and does not depend on the Green-Ampt infiltration capacity; it does not represent the rate at which
  water enters the full soil layer under the ponded water. In the cells that are not refilled (channel cells with a σ cross
  section or with river-bed conductance, cells with zero infiltration capacity, and frozen cells), a numerical oscillation in
  which full and not-full cells swap every step can remain (this configuration has no such cells; developer.md §198).
- Only the surface concentration maps are judged (item 4; the maps are printed with 4 decimals). The concentration maps are
  not part of the reference comparison (it compares `Log.txt` and `wq.csv`).
- The groundwater concentration maps (`Cg`, `Hg`) are not written (`f_out_hg` is not used). The mean groundwater concentration
  is a quantity derived from `S_grnd`.
- R takes only the two extremes 1 and 1e12; the time at which seepage returns late for an intermediate R is not checked. That a
  development run with R = 2 reduced the seepage, increased the groundwater mass and closed the ledger is recorded in
  developer.md §30.5 (a computation not in Run.sh).
- That a restart round trip (a 3-hour run saved and resumed at 1.5 hours) gives a bit-identical final concentration field is
  also recorded in developer.md §30.5 (a computation not in Run.sh).
- Decay (`wq_thalf`, `wq_k20`), Kd partitioning and water passing through the weathered bedrock layer (layer 2) or the conduit
  layer are not treated. Kd partitioning is checked in [test/kdpart](../../kdpart/en/README.md), dams and ponds in
  [test/damwq](../../damwq/en/README.md), and coupling with sewers in [test/sewer_wq](../../sewer_wq/en/README.md).

## How to run

```
make
./Run.sh            # serial (about 1 minute or less). Compares with the reference (ULP = 0), judges items 2 and 4, runs param_rg.txt and judges item 3
./Run_MPI.sh 2      # MPI (2 ranks; ./Run_MPI.sh 4 for 4 ranks)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (English version: python3 Fig.py en, in en/figs/)
```

`Run_MPI.sh N` compares the `Log.txt` and `wq.csv` of an N-rank run with the same serial reference under the same condition
(ULP = 0) and judges items 2 and 4 (it does not run `param_rg.txt` and does not judge item 3). The nightly CI
(`.github/workflows/nightly.yml`) runs `./Run.sh` and `./Run_MPI.sh` with 1, 2 and 4 ranks. The reference is recreated with
`./Run.sh -u` only after a person has checked the results (absolute rule 1 of CLAUDE.md).

| File | Contents |
|---|---|
| `param.txt` | base configuration (R = 1, 90 min) |
| `param_rg.txt` | immobilization configuration (R = 1e12, 30 min; not compared with the reference) |
| `data_gwseep/z.txt` | ground level (40 × 20, gradient 0.1) |
| `Run.sh`, `Run_MPI.sh` | run and judgements (items 1–4 serial, items 1, 2 and 4 with MPI) |
| `Check_gwseep.py` | item 2 (`closure`), item 3 (`immobile`) and item 4 (`conc`) |
| `reference/` | the `Log.txt`, `wq.csv` and `param.txt` compared against, and the build record (`env/`) |
| `Fig.py` | Figures 1 and 2 |
| `result/`, `result_rg/` | results (`wq.csv`, maps of concentration C and depth H) |

## Related documents

- [Water quality](../../../docs/en/users_guide/wq.md) — “Transport through groundwater” and the columns of the ledger `wq.csv`
- [Water-quality models](../../../docs/en/users_guide/wq_models.md) §4 — equations of infiltration entrainment and transport through groundwater, retardation factor
- [Groundwater](../../../docs/en/users_guide/gwflow.md) — Green-Ampt and lateral flow
- developer.md §30.5 (implementation and verification record of the groundwater pathway), §30.13 (infiltration carries the mass
  before the lateral groundwater flow), §114 (defaults of the four advection rules), §198 (oscillation of the soil layer under
  ponded water, and refill of full cells)
- [test/kdpart](../../kdpart/en/README.md), [test/damwq](../../damwq/en/README.md), [test/sewer_wq](../../sewer_wq/en/README.md)

## References

[^freeze79]: Freeze, R. A. and Cherry, J. A. (1979): *Groundwater*. Prentice-Hall. (retardation factor of linear equilibrium sorption)
[^green11]: Green, W. H. and Ampt, G. A. (1911): Studies on soil physics, 1. The flow of air and water through soils. *J. Agric. Sci.*, 4, 1–24. (the Green-Ampt infiltration equation)
[^boussinesq04]: Boussinesq, J. (1904): Recherches théoriques sur l'écoulement des nappes d'eau infiltrées dans le sol et sur le débit des sources. *J. Math. Pures Appl.*, 10, 5–78. (the nonlinear Boussinesq equation of groundwater)
