# test/sewer_wq — regression of the sanitary risk of sewer surcharge (water quality × conduit continuum layer)

> English mirror of test/sewer_wq/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This regression case follows heavy rain filling a sewer network until sewage spouts from the inlets, and the coliforms
in that sewage spreading over the ground and dying off. It uses the
[conduit continuum layer](../../../docs/en/users_guide/gwflow.md#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit)
and the fixed supply-side concentration approximation of the water quality module
([water quality chapter](../../../docs/en/users_guide/wq.md#sanitary-risk-of-sewer-surcharge-with-the-conduit-continuum-layer)).
The pipe network has the same form as run D of [examples/sewer_hybrid](../../../examples/sewer_hybrid/en/README.md) (one
trunk main and a branch network, with per-cell storage coefficients), made into a self-contained 1-hour case. There is
no analytical solution; what `Run.sh` judges is that the water balance in `Log.txt` and the mass ledger in `wq.csv`
agree with the reference, and the conservation laws (total water, ledger closure and cumulative die-off).

The rain of 100 mm/h × 30 minutes (51.66 mm in total) exceeds the mean pipe capacity of 16.0 mm, and sewage starts to
spout from the inlets at 13–14 minutes. In 1 hour 2.0008×10⁷ units (2.0×10¹³ CFU) of coliforms come
out onto the ground; 94.2 % stay on the surface, 5.6 % die off and 0.24 % go back into the pipes through the inlets.
At 60 minutes the contamination stays in the 7 columns at the low east end (x ≥ 330 m). The total water matches the
held cumulative rain within the last printed digit of the Log, and the ledger closes within the print rounding
(`Check_sewer_wq.py`).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, rainfall, profile along the trunk row](figs/setup.webp)

**Figure 1** Setup. (a) Plan. A closed domain (walls on all sides) on a uniform slope down to the east. Every cell has
branch pipes and one inlet, and the trunk main runs along row iy = 11 (y = 105 m). The cell at the east end of the
trunk has 10 inlets instead of an outfall. The black dots are the probes and the dashed lines are ground contours.
(b) Rain, uniform over the domain. (c) Profile along the trunk row, showing the trunk main (bottom z − 5 m, height
1.0 m) and the branches of the other rows (bottom z − 2 m, height 0.4 m). The pipes start empty.

| Item | Value |
|---|---|
| Domain and grid | 400 m × 210 m, 40 × 21 cells (Δx = Δy = 10 m). Uniform slope down to the east (gradient 0.005, z = 7.975 → 6.025 m), roughness 0.03, walls on all sides |
| Rain | Uniform over the domain. 100 mm/h for 0–30 minutes, lowered to 0 over 30–31 minutes (`prval`). Intensity updated every minute (`dt_prupdate = 1`) |
| Conduit layer | Every cell has branch pipes (D = 0.4 m, bottom z − 2 m) and one inlet (0.01 per m²). The trunk main (D = 1.0 m, bottom z − 5 m) occupies ix = 2–38 of row iy = 11. The end of the trunk at ix = 38 has 10 inlets (0.1 per m²). Empty at the start |
| Conduit maps | `data_sewer/*_T.txt`. Capacity c is 0.01257 m for branches and 0.09111 m for trunk cells (16.0 mm on average over the domain), conductance density 0.208 and 2.398 m²/s, unconfined storage coefficient s_y = c/D 0.0314 and 0.0911, pseudo-slot s_slot = s_y/5 |
| Conduit coefficients | Lateral flow by the square-root law (linearization width 0.1 m); inlets with weir c_w = 2.66 m^(3/2)/s and orifice c_o = 0.15 m². Impervious surface, no exchange between layers. Updated every step |
| Water quality | Concentration of spouted water `wq_gwc_conc` = 1e4 units/m³ (sewage at 10⁶ CFU/100 mL; 1 unit = 10⁶ CFU); the substance in water entering the inlets is removed to the pipe side (`f_wq_gwc_in = 1`); first-order decay `wq_k20` = 2.303 /day (T90 = 1 day). Rain concentration and initial mass are 0 |
| Time | dt = 0.1 s, 1 hour. The lateral flow of the conduit layer is split automatically into 3 substeps to stay within its explicit limit of 0.0372 s |
| Output | Log every 5 minutes (all significant digits), `wq.csv` and probes every minute, maps (H, Hgc, C and others) every 30 minutes |
| Probes | 1 end of the trunk (38, 11), 2 middle of the trunk (20, 11), 3 branches far from the trunk (20, 5). iy counts rows from the north edge |

## Theory

**Conduit layer and spouting.** The conduit head $`H`$ follows from the conduit storage $`h_{gc}`$ (depth per unit cell
area) as a piecewise-linear function. The pressurized flow after filling is a continuum version of the Preissmann
slot[^cunge64]. Water is exchanged with the surface at the inlet density $`N`$ times the single-inlet formula, and when
the conduits are full and $`H`$ exceeds the surface water level $`z + h`$, water spouts from the inlets.

```math
H = z_b + \frac{h_{gc}}{s_y}\quad(h_{gc} \le c),
\qquad
H = z_b + \frac{c}{s_y} + \frac{h_{gc} - c}{s_{slot}}\quad(h_{gc} > c)
```

```math
q_{in} = N\,c_w\,h^{3/2}\quad(\text{unconfined}),
\qquad
q_{in} = N\,c_o\sqrt{2g\,\Delta H}\quad(\text{full}),
\qquad
q_{out} = N\,c_o\sqrt{2g\,\Delta H}\quad(\text{confined and } H > z + h)
```

Both inflow and spouting are capped in one step by the amount that equalizes the heads. Lateral flow follows the
square-root law of turbulent pipe flow (a continuum version of Mode 2 of MODFLOW-CFP[^shoemaker08]). The sources of
these formulas and coefficients are in [groundwater models](../../../docs/en/users_guide/gwflow_models.md) §6, and
[test/conduit](../../conduit/en/README.md) compares the equilibrium with the analytical solution.

**Fixed supply-side concentration approximation.** The budget of the substance inside the pipes is not solved; the
spouted water is taken to be sewage at a fixed concentration $`C_{sew}`$, and the load $`q_{out}C_{sew}`$ is put onto the
ground. Water entering the inlets takes the substance at the surface concentration $`c`$ with it to the pipe side
(`f_wq_gwc_in = 1`). The substance on the ground moves with the flow and decreases by first-order decay; the exact
exponential factor is applied every step ([water quality models](../../../docs/en/users_guide/wq_models.md) §2 and §6).

```math
c^{\,n+1} = c^{\,n}\,e^{-k\,\Delta t},
\qquad
k = \frac{\ln 10}{T_{90}} = 2.303\ \mathrm{day}^{-1}\quad(T_{90} = 1\ \mathrm{day})
```

The level of the die-off rate of coliforms ($`T_{90}`$ of 0.5–2 days) is within the range of the standard textbook of
sanitary engineering[^chapra97].

**Mass ledger.** The domain is closed and there is no rain concentration, initial mass or infiltration, so the substance
has only 4 terms. The cumulative spouted mass $`I`$ (`in_gwc_g`), the mass going back into the pipes through the inlets
$`R`$ (`to_gwc_g`), the die-off $`D`$ (`decay_g`) and the mass on the surface $`M`$ (`mass_surface_g`) satisfy the
following ($`A`$ is the cell area).

```math
I(t) = R(t) + D(t) + M(t),
\qquad
I(t) = \int_0^t \sum_{\mathrm{cells}} q_{out}\,C_{sew}\,A\,dt',
\qquad
D(t) \approx \int_0^t k\,M\,dt'
```

**Total water.** The domain is closed, the surface is impervious and the pipes have no exit, so the sum $`S_{total}`$ of
the water on the surface and in the pipes equals the rain that has fallen. The run evaluates the rainfall intensity
$`I_p(t)`$ every minute ($`\Delta t_p`$) at the end time $`t_n + \Delta t`$ of the updating step, and holds it until the next
update (developer.md §82.2). The intensity for 30–31 minutes is the value at 0.1 s past 30 minutes,
$`100 \times (1 - 0.1/60) = 99.833`$ mm/h.

```math
S_{total}(t) = P_{\mathrm{held}}(t) = \sum_{n=0}^{m-1} I_p(t_n + \Delta t)\,\Delta t_p + I_p(t_m + \Delta t)\,(t - t_m),
\qquad
P_{\mathrm{held}}(t \ge 31\ \mathrm{min}) = 30 \times \frac{100}{60} + \frac{99.833}{60} = 51.66389\ \mathrm{mm}
```

Here $`t_n = n\,\Delta t_p`$ and $`m = \lfloor t/\Delta t_p \rfloor`$.

**Stability limit and substeps of the conduit layer.** The explicit limit of the lateral flow is set by the stiffness
of the confined state $`1/s_{slot}`$ and the sum of the edge conductances, and is printed on screen at initialization.
When the step exceeds it, the lateral flow is split into $`N_{sub}`$ substeps.

```math
\Delta t_{\lim} = \frac{\Delta x\,\Delta y}{2\,\max(1/s_y,\ 1/s_{slot})\,\max_{\mathrm{cell}}\sum_k C_k\sqrt{1/(\Delta s_k\,\varepsilon_h)}} = 0.0372\ \mathrm{s},
\qquad
N_{sub} = \left\lceil \frac{\Delta t}{\Delta t_{\lim}} \right\rceil = \left\lceil \frac{0.1}{0.0372} \right\rceil = 3
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$ | Surface water depth | m |
| $`h_{gc}`$ | Conduit storage (per unit cell area; Hgc in the output, S_grnd in the Log) | m |
| $`H`$, $`\Delta H`$ | Conduit head, and the difference between the head and the surface water level | m |
| $`z`$, $`z_b`$ | Ground elevation and pipe bottom (z − 2 for branches, z − 5 for the trunk) | m |
| $`c`$ | Capacity of the conduit layer (0.01257 for branches, 0.09111 for trunk cells) | m |
| $`s_y`$, $`s_{slot}`$ | Unconfined storage coefficient and pseudo-slot storage coefficient ($`s_y/5`$) | — |
| $`N`$ | Inlet density (0.01, 0.1 at the end of the trunk) | per m² |
| $`c_w`$, $`c_o`$ | Weir coefficient per inlet (2.66: overflow coefficient 1.77 m^(1/2)/s × inlet perimeter 1.5 m) and orifice coefficient (0.15) | m^(3/2)/s, m² |
| $`q_{in}`$, $`q_{out}`$ | Inflow into the inlets and spouting (per unit area) | m/s |
| $`c`$ (water quality) | Surface concentration (C in the output) | units/m³ |
| $`C_{sew}`$ | Concentration of spouted water (`wq_gwc_conc` = 1e4) | units/m³ |
| $`k`$, $`T_{90}`$ | First-order decay coefficient and the time for 90 % die-off | 1/day, day |
| $`I`$, $`R`$, $`D`$, $`M`$ | Cumulative spouted mass, mass back into the pipes and die-off, and the mass on the surface | units |
| $`P_{\mathrm{held}}`$ | Cumulative rain given by the run (intensity held for each minute) | mm |
| $`C_k`$, $`\Delta s_k`$ | Conductance of edge $`k`$ and the distance between the cell centres | m²/s, m |
| $`\varepsilon_h`$ | Linearization width of the square-root law (0.1) | m |

## Pass criteria

**What Run.sh judges.** The agreement with the reference (criterion 1) and the 3 conservation laws that
`Check_sewer_wq.py` checks from `result/` (criteria 2–4). It FAILs if any is not met. The rain time series, the time step
and the decay coefficient are read from `param.txt`.

**1. Agreement with the reference** (`../Scripts/Run_case.sh`, `Compare_ref.sh`). Each number of `result/Log.txt` and
`result/wq.csv` is compared with the number at the same position in `reference/`. $`a`$ is the run value, $`b`$ the
reference value, and $`q`$ the last printed digit of that number. Every numeric token (with a trailing % and the CSV
separator comma removed) must satisfy one of the following.

```math
\lvert a - b\rvert \le \mathrm{RTOL}\cdot\max(\lvert a\rvert, \lvert b\rvert)
\quad\text{or}\quad
\mathrm{round}\!\left(\frac{\lvert a - b\rvert}{q}\right) \le \mathrm{ULP},
\qquad
\mathrm{RTOL} = 0,\quad \mathrm{ULP} = 0
```

With RTOL = 0 and ULP = 0, the numbers must agree in every printed digit. Non-numeric tokens (such as time strings)
must agree as strings, and the numbers of rows and tokens must also agree. All columns are compared, including the Runge
column of `Log.txt` and the `in_gwc_g` column (the cumulative spouted mass) of `wq.csv`. If `param.txt` differs from
`reference/param.txt`, the comparison stops as impossible. The reference holds the values of the default build
(`OPT = strict` in `make.inc`); how the values change with `-Ofast` builds is in the Limitations section.

**2. Total water** (`Check_sewer_wq.py`). In all 13 rows of `Log.txt`, the difference between $`S_{total}`$ with all
significant digits and the held cumulative rain $`P_{\mathrm{held}}`$ (Theory section) is checked. The tolerance is 100
times the last printed digit, $`10^{-14}`$ m.

```math
\max_{t} \left\lvert S_{total}(t) - P_{\mathrm{held}}(t) \right\rvert \le 10^{-12}\ \mathrm{m}
```

**3. Ledger closure** (`Check_sewer_wq.py`). In all rows of `wq.csv`, the residual $`I - R - D - M`$ must lie inside the
sum of the print rounding of the 4 columns, and the other 22 columns of the ledger must be 0 in every row (the domain is
closed, and there is no concentration in the rain, no initial mass and no infiltration). $`q_X`$ is the last printed
digit (8 significant digits) of column $`X`$. If the ledger closes inside the computation, the residual of the printed
values cannot exceed this sum. The residual is drawn in Figure 2 (c).

```math
\left\lvert I - R - D - M \right\rvert \le \frac{q_I + q_R + q_D + q_M}{2}
```

**4. Cumulative die-off** (`Check_sewer_wq.py`). The ratio of $`D`$ at 60 minutes to
$`\int_0^{60\,\mathrm{min}} k\,M\,dt`$, computed with the trapezoidal rule from $`M`$ every minute, is checked. The
tolerance $`10^{-3}`$ is well above the present deviation (which includes the error of the trapezoidal rule on 1-minute
samples) and well below a mistake in the coefficient $`k`$ (such as days taken for hours).

```math
\left\lvert \frac{D(60\ \mathrm{min})}{\int_0^{60\,\mathrm{min}} k\,M\,dt} - 1 \right\rvert \le 10^{-3}
```

## Results

![Results: water balance, mass ledger, ledger closure, conduit head along x, concentration at 60 minutes, concentration at the probes](figs/sewer_wq.webp)

**Figure 2** Results. (a) Water balance (`Log.txt`). The black line is the held cumulative rain and the dotted line is
the mean pipe capacity. The large open markers are the reference. The pipe storage S_grnd exceeds the mean capacity
(confined) between 10 and 15 minutes, is largest at 26.5 mm in the row at 30 minutes, and after the rain drops to
24.3 mm as spouting continues. (b) Mass ledger (`wq.csv`; lines are the run, open markers the reference every 5 minutes). (c) Residual of
the ledger closure $`I - R - D - M`$ (criterion 3). The grey band is the sum of the print rounding of the 4 columns (8
significant digits). (d) Conduit head along x. Lines are the trunk row, dots the branch row at the north edge, the
grey solid and dashed lines the crowns of the trunk and the branches, and light blue the surface water at 60 minutes.
(e) Concentration at 60 minutes (white: C = 0) and the probes. (f) Concentration at the probes. The dotted line is the
concentration of spouted water.

| Item | Run | Reference value | Judgement |
|---|---|---|---|
| Regression: `Log.txt` | Byte-identical to the reference | ULP = 0, RTOL = 0 (all columns) | Pass (criterion 1) |
| Regression: `wq.csv` | Byte-identical to the reference | ULP = 0, RTOL = 0 (all columns) | Pass (criterion 1) |
| Total water S_total (all 13 rows) | 0.05166388888889 m in the rows at 35–60 minutes | Held cumulative rain (51.66389 mm from 31 minutes) | Pass (criterion 2): only the 20-minute row differs by 1 in the last digit (difference 6.7e−15 m); the other rows agree to all digits |
| Ledger closure I − R − D − M | +0.51 units at 60 minutes, largest magnitude 0.87 units (51 minutes) | Sum of the print rounding of the 4 columns (at most 1.05 units) | Pass (criterion 3): inside the rounding at all times (at most 0.86 of the sum); the other 22 columns are 0 in every row |
| Die-off D (60 minutes) and ∫kM dt (trapezoidal rule on M every minute) | Ratio 1.000014 | 1 (tolerance 1e−3) | Pass (criterion 4) |
| Cumulative spouted mass I (30, 40, 60 minutes) | 1.6930e7, 1.9975e7, 2.0008e7 units | — | — |
| Breakdown at 60 minutes (relative to I) | Surface 94.17 %, die-off 5.59 %, back into the pipes 0.244 % | Sums to 100 % | — |
| Printed stability limit of the conduit layer | 0.0372 s, 3 substeps | — | — |

- Spouting first appears in the ledger row at 14 minutes (the row at 13 minutes is 0). The spouted volume is $`I/C_{sew}`$ = 2000.8 m³, 23.8 mm on average over the domain (46 % of
  the rain).
- At 30 minutes the conduit head slopes down from 6.92 m in the west to 6.30 m in the east, and is above the ground in
  the 8 columns at x ≥ 320 m, where water spouts (Figure 2 (d)). In the west the head is below the ground and the inlets
  swallow the rain, so the surface is almost dry (only the 8 eastern columns have cells with a depth of 0.1 mm or more).
- At 60 minutes the head is level at 6.324–6.339 m over the whole domain and balances the surface of the water collected
  at the east end (6.025 + 0.307 = 6.33 m). The domain is closed, so the water does not leave; spouting and surface flow
  make a pond 0.307 m deep at the east end.
- The heads of the trunk row and the branch rows differ by 2 cm or less. Even so, the excess over the capacity
  (Hgc − c) at 30 minutes is 0.066 m on average in the trunk row and 0.008 m in the branches, 8 times different. The
  confined branch of the polyline gives $`h_{gc} - c = s_{slot}(H - z_b - c/s_y)`$, and the products of the pseudo-slot
  storage coefficients (trunk 0.0182, branches 0.0063) and the mean heights of the head above the crown (3.6 m and
  1.3 m), 0.066 m and 0.008 m, match this difference. The head in the trunk is not higher.
- At 60 minutes the contamination stays in the 7 eastern columns (x ≥ 330 m), at concentrations of 7517–9536 units/m³
  (100 times that in CFU/100 mL). Probes 2 and 3 only had a rain depth of at most 8–9 mm early in the rain (at 8 and 11
  minutes), and their concentration is 0 throughout.
- The concentration at probe 1 appears at 16 minutes, peaks at 9782 units/m³ at 21 minutes and is 8956 units/m³ at 60
  minutes. Of the 8.4 % fall from the peak, die-off alone explains 6.0 % ($`e^{-k \times 39\ \mathrm{min}}`$ = 0.940). The
  cause of the remaining fall of 2.5 % after removing die-off has not been isolated (not judged).
- The residual of the ledger closure grows to about ±0.9 units from the 25-minute row. The cumulative spouted mass and
  the surface mass exceed 10⁷ in the 24-minute row, so the last of the 8 printed digits becomes 1 unit, and the band of
  the summed rounding widens in the same way. The residual stays inside this band at all times (at most 0.86 of the
  band), so no conservation error is visible within what the print can show (Figure 2 (c)).

## Limitations

- There is no analytical solution, and the flow and the concentration fields are checked only by the agreement with the
  reference. The conservation laws (criteria 2–4) are checked within the printed digits, so the check of the ledger
  closure cannot tell an error smaller than the sum of the print rounding (about 1 unit once the cumulative values
  exceed 10⁷ units; a relative 5×10⁻⁸).
- The computation is sensitive to rounding around the time the sewer starts to spout, so with `-Ofast` builds
  (`OPT = fast` in `make.inc`) the water volume and the ledger change by a relative 5×10⁻⁶ or so from build to build
  (developer.md §10 and §169.2).
- The fixed supply-side concentration approximation does not represent transport and dilution inside the pipes (sewage
  swallowed by an upstream inlet coming out of a downstream outfall). It does not solve dilution by rain inside the
  pipes either, so for combined sewers the concentration of the overflow in wet weather is given directly as
  `wq_gwc_conc`. The decay coefficient is constant and does not represent changes with sunlight or water temperature
  ([water quality chapter](../../../docs/en/users_guide/wq.md#what-this-approximation-cannot-do)).
- The weir and orifice coefficients of the inlets are empirical values. With walls on all sides there is no receiving
  water, and the 10 inlets at the end of the trunk only return water to the ground in place of an outfall. The depth of
  the pond at the east end is a result of this closed layout.
- The piecewise head, the inlet formulas and the equilibrium of the conduit layer are checked by
  [test/conduit](../../conduit/en/README.md), sea outfalls and negative pipe bottoms by
  [test/coastal_drain](../../coastal_drain/en/README.md), and water quality transport through groundwater by
  [test/gwseep](../../gwseep/en/README.md). How to build the pipe network is shown in
  [examples/sewer_hybrid](../../../examples/sewer_hybrid/en/README.md).

## How to run

```
make
./Run.sh            # serial (about 25 s of CPU on one thread). Compares Log.txt and wq.csv with the reference (ULP = 0, RTOL = 0) and checks the conservation laws
./Run_MPI.sh 2      # MPI (N ranks, default 2). Compared with the same serial reference under the same condition, with the same conservation checks
python3 Fig.py      # draw Figures 1 and 2 into figs/ (python3 Fig.py en draws the English versions into en/figs/)
```

`Compare_ref.sh` (criterion 1) and `Check_sewer_wq.py` (criteria 2–4) decide pass or fail. `Run_MPI.sh N` compares
`Log.txt` and `wq.csv` of an N-rank run (2 by default) with the serial reference under the same condition (ULP = 0,
RTOL = 0, all columns) and checks the same conservation laws. The reference is regenerated with `./Run.sh -u` only
after a person has checked the results (absolute rule 1 of CLAUDE.md). The nightly CI runs the serial case, MPI
np = 1, 2 and 4 (release), and the bit-for-bit comparison of debug serial and np = 2. The CI on every push does not
run it.

| File | Contents |
|---|---|
| `param.txt` | Parameters (conduit layer, water quality, probes) |
| `data_sewer/` | Ground elevation `z.txt` and the per-cell maps of the conduit layer (`cap_T`, `cnd_T`, `bot_T`, `sy_T`, `slot_T`, `inlet`) |
| `Run.sh`, `Run_MPI.sh` | Run, comparison with the reference (`FILES="Log.txt wq.csv"`, ULP = 0, RTOL = 0, all columns) and check of the conservation laws |
| `Check_sewer_wq.py` | Check of the conservation laws (criteria 2–4) |
| `Fig.py` | Figures 1 and 2 |
| `reference/` | `Log.txt`, `wq.csv` and `param.txt` to compare with, and the build record (`env/`) |
| `result/` | Results (`Log.txt`, `wq.csv`, maps of H, Hgc, C and others every 30 minutes, `probes/`) |

## Related documents

- [Water quality chapter](../../../docs/en/users_guide/wq.md#sanitary-risk-of-sewer-surcharge-with-the-conduit-continuum-layer) — procedure for the sanitary risk of sewer surcharge, reading the units, representative values, what it cannot do
- [Water quality models](../../../docs/en/users_guide/wq_models.md) §2 and §6 — first-order decay, fixed supply-side concentration approximation
- [Groundwater chapter](../../../docs/en/users_guide/gwflow.md#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit), [groundwater models](../../../docs/en/users_guide/gwflow_models.md) §6 — parameters and formulas of the conduit continuum layer
- developer.md §10 and §169.2 (operation of the regression tests; the differences of this case between builds), §30 (fixed supply-side concentration in water quality), §46.5 (substeps and per-cell storage coefficients of the conduit layer)
- [examples/sewer_hybrid](../../../examples/sewer_hybrid/en/README.md), [test/conduit](../../conduit/en/README.md), [test/coastal_drain](../../coastal_drain/en/README.md)

## References

[^cunge64]: Cunge, J. A. and Wegner, M. (1964): Intégration numérique des équations d'écoulement de Barré de Saint-Venant par un schéma implicite de différences finies. *La Houille Blanche*, 1, 33–39. (Preissmann slot)
[^shoemaker08]: Shoemaker, W. B., Kuniansky, E. L., Birk, S., Bauer, S. and Swain, E. D. (2008): Documentation of a Conduit Flow Process (CFP) for MODFLOW-2005. *USGS Techniques and Methods*, 6-A24.
[^chapra97]: Chapra, S. C. (1997): *Surface Water-Quality Modeling*. McGraw-Hill. (standard textbook for decay, die-off and settling)
