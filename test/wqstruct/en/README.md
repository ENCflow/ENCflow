# test/wqstruct — Water-quality substance carried with the water by structures and withdrawals

> English mirror of test/wqstruct/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Pumps, culverts and diversions of [structures](../../../docs/en/users_guide/structure.md), sinks (negative rates) of internal
sources in [boundary conditions](../../../docs/en/users_guide/boundary.md) and well pumping in
[groundwater](../../../docs/en/users_guide/gwflow.md) carry the same fraction of the water-quality substance as of the water
they take, at the concentration of the intake cell. What they take out of the model goes into `out_intake_g` of the ledger
`wq.csv` (the mechanism is in the [water quality](../../../docs/en/users_guide/wq.md) chapter, "Transfer by structures and
withdrawals"). This test starts the water of every compartment at 1 mg/L and checks that the concentration stays at 1
wherever the water moves, that the ledger closes, and that `out_intake_g` equals the volume of water that left × 1 g/m³.

In the configuration with surface withdrawals (param.txt), the concentration of every cell stays within 3.2e-5 of 1 at 1 h
and 2 h, and `out_intake_g` matches the 504 m³ of water that left to a relative 5e-13. In the configuration that draws from
below the surface (param_gw.txt), the groundwater concentration of the well cells deviates by up to 3.1e-4, and the
`out_intake_g` of the well is a relative 1.4e-4 below the pumped water (inside the tolerance of 1e-3).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup (param.txt): plan of the compartments, structures and withdrawals, and the section at i = 11](figs/setup.webp)

**Figure 1** Setup of param.txt. (a) Plan. Walls 10 m high divide 17 × 17 cells into 16 closed compartments (3 × 3 interior
cells each), and structures and withdrawals join the compartments. Open squares are intake cells, filled squares receiving
cells, and open circles withdrawals out of the domain. P1 is drawn around the west side outside the grid for readability, but
it pumps within the domain (A → B). Hatching marks cells with porosity gv < 1, narrow strips cells with a 2 m channel, and the
frame at the centre of J the pond. N is a control without structures, and O is dry at the start. (b) Section at i = 11.
Culvert K1 flows from D to E, and diversion V2 enters M.

![Setup (param_gw.txt): plan of the well and the pump drawing from the conduit, and the section at j = 3](figs/setup_gw.webp)

**Figure 2** Setup of param_gw.txt. (a) Plan. The compartments and initial depths are the same as in param.txt, and no porosity
is used. Well W1 in two cells of A pumps water from the soil layer out of the domain, and pump P1 sends water from the conduit
of one cell of C to three cells of B. (b) Section at j = 3 (subsurface schematic). The surface water infiltrates into the soil
layer by the Green-Ampt equation, so the soil water is also at 1 mg/L.

| Item | Value |
|---|---|
| Domain | 17 × 17 cells (Δx = Δy = 10 m). Cells with i or j equal to 1, 5, 9, 13 or 17 are walls, forming 16 compartments |
| Ground | floor of the compartments 0 m, walls 10 m (`data_wqstruct/z.txt`) |
| Initial state | depth 0 to 1.5 m by compartment (Figure 1). Concentration of the water in all compartments 1 mg/L (`wq_c0`) |
| Roughness n | 0.03 |
| Porosity (param.txt) | all cells of B 0.5, (15, 15) of Q 0.7 (`gv.txt`) |
| Channel width | 2 m at (4, 16) of B and (7, 3) of C (wfrac = 0.2; `width.txt`) |
| Pond (param.txt) | centre of J (3, 11), capacity 0.5 m (`rscap.txt`) |
| Soil layer (param_gw.txt) | 0.5 m thick, effective porosity 0.2 (capacity 0.1 m). Green-Ampt infiltration capacity 360 mm/h, no lateral flow |
| Conduit (param_gw.txt) | capacity 0.5 m at (7, 3) of C, full at the start. Concentration of the conduit water 1 mg/L (`wq_gwc_conc`) |
| Duration | 2 h (Δt = 0.5 s). Maps every hour (bil, single precision), ledger every 10 min |

Compartment (r, c) counts r = 0 to 3 from the north and c = 0 to 3 from the west; its interior cells are i = 4c+2 to 4c+4 and
j = 4r+2 to 4r+4 (`make_data.py`).

| Name | Kind | Intake side | Receiving side | Rate | What it checks |
|---|---|---|---|---|---|
| P1 | pump (within the domain) | (3, 3) and (4, 4) of A | 3 cells of B (porosity 0.5; one cell with a 2 m channel) | 0.05 m³/s | receiving basis gv·wfrac |
| P2 | pump (out of the domain) | channel cell (7, 3) of C | out of the domain | 0.03 m³/s | intake basis wfrac, out_intake_g |
| P3 | pump (from the pond) | pond (3, 11) of J | (7, 15) of K | 0.01 m³/s | carrying from the pond pool |
| P4 | pump (into an empty compartment) | cell (15, 15) of Q with porosity 0.7 | 3 cells of O (dry at the start) | 0.02 m³/s | intake basis gv, distribution to dry cells |
| K1 | culvert (forward) | upstream D (11, 4); depth 1.5 m | downstream E (11, 6); 0.5 m | section 0.3 × 0.3 m | upstream → downstream |
| K2 | culvert (reverse) | upstream F (15, 4); 0.5 m | downstream G (15, 6); 1.5 m | section 0.3 × 0.3 m | downstream → upstream (the upstream side receives) |
| V1 | diversion (out of the domain) | (3, 7) of H | out of the domain | 0.02 m³/s | out_intake_g |
| V2 | diversion (within the domain) | (7, 11) of L; 1.5 m | (11, 15) of M; 0.5 m | 0.03 m³/s | diversion with a destination |
| S1 | internal source sink | (6, 7) and (8, 7) of I | out of the domain | 0.02 m³/s in total | out_intake_g |
| W1 (param_gw.txt) | well (soil layer) | (3, 3) and (4, 4) of A | out of the domain | 0.004 m³/s in total | carrying groundwater mass, out_intake_g |
| P1 (param_gw.txt) | pump (from the conduit) | conduit (7, 3) of C | 3 cells of B | 0.005 m³/s | fixed concentration of the conduit water (in_gwc_g) |

param_gw.txt does not use porosity (`fn_gv`). The porosity basis is checked with the surface withdrawals of param.txt.

## Theory

**Moving the same fraction.** When a withdrawal takes a depth $`\Delta h`$, it removes the same fraction $`f`$ of the column
mass $`c_q`$ (mass per unit area of the water column) of the intake cell as of its water. This treats the intake cell as fully
mixed and carries the mass at the intake-cell concentration — the same equal-fraction transfer as for infiltration
entrainment, and a simplification specific to ENCflow (developer.md §30.10).

```math
f = \min\left(\frac{\Delta h}{h_b},\ 1\right) f_d,
\qquad
\Delta m = f\,c_q\,g_v\,w_f\,A
```

A transfer with a destination splits $`\Delta m`$ equally over the $`n_d`$ receiving cells, like the water, and adds it to their
surface water.

```math
\Delta c_{q,\mathrm{dest}} = \frac{\Delta m / n_d}{g_{v,\mathrm{dest}}\,w_{f,\mathrm{dest}}\,A}
```

A pump drawing from a pond takes the same fraction from the pond pool, a pump drawing from the conduit treats the conduit water
as the fixed concentration $`C_{\mathrm{gwc}}`$ (ledger column `in_gwc_g`), and a well carries the concentration of the soil
groundwater. If the concentration $`C = c_q/h`$ is 1 mg/L everywhere, the intake cell keeps $`(1-f)c_q/((1-f)h)`$, unchanged,
and the receiving cells only mix water at 1, so every cell stays at 1. A wrong basis $`g_v w_f A`$ would shift the intake or
receiving concentration by factors such as $`1/g_v`$ or $`1/w_f`$ (the cells with porosity 0.5 and 0.7 and with the
channel-width factor 0.2 are there to catch this).

**Withdrawals out of the model and the ledger.** The compartments are closed, so the only water leaving is what the
withdrawals take. The mass that leaves is the concentration times the volume, and the volume follows from the drop of the
total water storage.

```math
O_{\mathrm{intake}} = C\,V_{\mathrm{out}},
\qquad
V_{\mathrm{out}} = \left(S(0) - S(T)\right) A_{\mathrm{tot}}
```

From the nominal rates, $`V_{\mathrm{out}} = (0.03 + 0.02 + 0.02) \times 7200 = 504`$ m³ in param.txt (P2, V1, S1) and
$`0.004 \times 7200 = 28.8`$ m³ for the well of param_gw.txt. The mass drawn from the conduit is
$`I_{\mathrm{gwc}} = C_{\mathrm{gwc}}\,\Delta V_{\mathrm{gc}}`$ with $`\Delta V_{\mathrm{gc}} = 0.005 \times 7200 = 36`$ m³. The
ledger closes with $`O_{\mathrm{intake}}`$ counted as an outflow.

```math
M(t) = M(0) + \sum_k I_k(t) - \sum_k O_k(t)
```

**Depth change of the compartments.** When the water level inside a compartment is level, the change of its mean depth is the
net rate times the time divided by the effective area $`A_{\mathrm{eff}} = \sum g_v w_f A`$. A culvert flows until the levels
on both sides are equal.

```math
\Delta h = \frac{\pm q\,T}{A_{\mathrm{eff}}},
\qquad
\Delta h_{\mathrm{up}} = -\frac{\left(h_{\mathrm{up}} - h_{\mathrm{dn}}\right) A_{\mathrm{eff,dn}}}{A_{\mathrm{eff,up}} + A_{\mathrm{eff,dn}}}
```

Criterion 5 only looks at the direction and the size (at least 0.05 m). These formulas give the expected values in
Figure 3 (b).

**One-step lag of water drawn from a pond.** The substance in water that a pond absorbs during a step moves into the pond pool
after the step, so it is not in what is drawn during that step. Water drawn from a pond is lower in concentration by "absorption
of one step / pond storage", and the rest is higher by the same amount (mass is conserved; "limits" in the water-quality
chapter). With the pond full and absorption balancing pumping:

```math
\frac{\Delta C}{C} \approx -\frac{q\,\Delta t}{V_{\mathrm{rs}}} = -\frac{0.01 \times 0.5}{0.5 \times 100} = -1 \times 10^{-4}
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`c_q`$ | column mass (mass per unit area of the water column) | g/m² |
| $`C`$ | concentration $`c_q/h`$ | mg/L = g/m³ |
| $`h`$, $`h_b`$ | depth, and depth before the withdrawal | m |
| $`\Delta h`$ | depth withdrawn, change of the mean depth of a compartment | m |
| $`f`$ | fraction removed | — |
| $`f_d`$ | dissolved fraction (1 in this test without Kd partitioning) | — |
| $`g_v`$, $`w_f`$ | porosity and channel-width factor (channel width / Δx) | — |
| $`A`$ | cell area (100) | m² |
| $`\Delta m`$ | mass carried | g |
| $`n_d`$ | number of receiving cells | — |
| $`O_{\mathrm{intake}}`$ | cumulative withdrawals out of the model (`out_intake_g`) | g |
| $`V_{\mathrm{out}}`$ | volume of water that left | m³ |
| $`S`$ | total water storage in Log.txt (mean depth over the domain) | m |
| $`A_{\mathrm{tot}}`$ | area of the domain (28900) | m² |
| $`I_{\mathrm{gwc}}`$, $`C_{\mathrm{gwc}}`$ | cumulative mass entering from the conduit (`in_gwc_g`) and concentration of the conduit water | g, g/m³ |
| $`\Delta V_{\mathrm{gc}}`$ | volume of water drawn from the conduit | m³ |
| $`A_{\mathrm{eff}}`$ | effective area of a compartment | m² |
| $`q`$, $`T`$, $`\Delta t`$ | rate, duration, time step | m³/s, s, s |
| $`V_{\mathrm{rs}}`$ | pond storage (0.5 m × 100 m²) | m³ |
| $`M`$, $`I_k`$, $`O_k`$ | mass of the whole system, cumulative inputs and outflows of the ledger | g |

## Pass criteria

`Check_wqstruct.py` judges criteria 1 to 7. The maps are the outputs at 1 h (number 1) and 2 h (number 2).

**Regression** (param.txt). `result/Log.txt` and `result/wq.csv` are compared with the reference (`Compare_ref.sh`, ULP = 0). A
byte-identical file passes. Otherwise the numbers are compared one by one, and not even one unit in the last printed digit is
allowed. All columns are compared, including column 4 of Log.txt (the Runge percentage).

**1. The surface concentration stays at 1** (both configurations, at 1 h and 2 h). All cells deeper than 1 mm are checked.

```math
1 - 10^{-3} \le C \le 1 + 10^{-3}\ \mathrm{mg/L}
```

**2. The pond concentration stays at 1** (param.txt, at 2 h). $`M_{\mathrm{rs}}`$ is `mass_rs_g` in the ledger row at 7200 s,
and $`H_{\mathrm{rs}}`$ is the pond storage output Hrs at (3, 11).

```math
\left| \frac{M_{\mathrm{rs}}}{H_{\mathrm{rs}}\,A} - 1 \right| \le 10^{-3}
```

**3. The ledger closes** (both configurations, every row). The sums run over the 8 input columns (`in_point_g` to
`in_stage_g`), the 6 outflow and removal columns (`decay_g`, `to_gwc_g`, `out_sea_g`, `out_edge_g`, `out_stage_g`,
`out_intake_g`) and the 5 mass columns (`mass_*_g`).

```math
\max_t \frac{\left| M(0) + \sum_k I_k(t) - \sum_k O_k(t) - M(t) \right|}{M(0)} \le 10^{-6}
```

**4. The withdrawals out of the model equal the volume that left × 1 g/m³** (both configurations, last row). $`S`$ is the total
water storage in the first and last rows of Log.txt (S in param.txt, S_total in param_gw.txt), and $`A_{\mathrm{tot}}`$ =
28900 m². The tolerance is $`10^{-6}`$ for param.txt and $`10^{-3}`$ for param_gw.txt.

```math
\frac{\left| O_{\mathrm{intake}}(T) - V_{\mathrm{out}} \times 1\ \mathrm{g/m^3} \right|}{V_{\mathrm{out}} \times 1\ \mathrm{g/m^3}} \le 10^{-6}\ \text{or}\ 10^{-3},
\qquad
V_{\mathrm{out}} = \left(S(0) - S(T)\right) A_{\mathrm{tot}}
```

**5. The structures moved water** (param.txt, at 2 h). For each compartment, the change $`\Delta h`$ of the mean depth of the
3 × 3 interior cells is taken between outputs 0 and 2. $`s`$ is the expected direction: +1 for F, E, O, B, K and M, and −1 for
A, C, D, H, I, G, J, L and Q.

```math
s\,\Delta h \ge 0.05\ \mathrm{m}\quad (s = \pm 1),
\qquad
\left| \Delta h_{\mathrm{N}} \right| \le 10^{-6}\ \mathrm{m}
```

**6. The groundwater concentration stays at 1** (param_gw.txt, at 1 h and 2 h). On all cells whose groundwater depth $`H_g`$
exceeds 1 mm, the ratio to the groundwater mass $`C_g`$ (g/m²) is checked.

```math
\left| \frac{C_g}{H_g} - 1 \right| \le 10^{-3}
```

**7. The mass entering from the conduit equals the volume drawn × 1 g/m³** (param_gw.txt, at 2 h). $`\Delta V_{\mathrm{gc}}`$ is
the sum of the difference of the conduit storage Hgc between outputs 0 and 2, times 100 m².

```math
\frac{\left| I_{\mathrm{gwc}}(T) - \Delta V_{\mathrm{gc}} \times 1\ \mathrm{g/m^3} \right|}{\Delta V_{\mathrm{gc}} \times 1\ \mathrm{g/m^3}} \le 10^{-6}
```

## Results

![Results: surface concentration map, depth change of the compartments, values of the concentration and ledger checks](figs/result.webp)

**Figure 3** (a) Deviation from 1 of the surface concentration of param.txt at 2 h (colours ±1e-4; grey: walls). Only K, which
receives the water drawn from the pond, is slightly lower. (b) Change of the mean depth of the compartments (criterion 5). The
black ticks are the values expected from the nominal rates, and the dashed lines the threshold of criterion 5. (c) Minimum to
maximum of the concentration checks (criteria 1, 2, 6). The grey band is the tolerance (±1e-3). (d) Relative errors of the
ledger checks (criteria 3, 4, 7; logarithmic). The grey bars are the tolerance of each row.

| Item | Configuration | Computed | Tolerance | Verdict |
|---|---|---|---|---|
| Regression (Log.txt, wq.csv) | param.txt | identical | ULP = 0 | pass |
| 1. Surface concentration (1 h, 2 h) | param.txt | 0.999965 to 1.000000, 0.999975 to 1.000000 mg/L | 1 ± 1e-3 | pass |
| 2. Pond concentration (2 h) | param.txt | 1.000100 mg/L | 1 ± 1e-3 | pass |
| 3. Ledger closure | param.txt | 0 (in the printed digits) | ≤ 1e-6 | pass |
| 4. out_intake_g and the water that left | param.txt | 504.0000 g, 504.000000 m³ (relative 4.6e-13) | ≤ 1e-6 | pass |
| 5. Depth change of the compartments | param.txt | smallest size 0.080 m (J, K), N 0.000 m | ≥ 0.05 m, N ≤ 1e-6 m | pass |
| 1. Surface concentration (1 h, 2 h) | param_gw.txt | 1.000000 to 1.000014, 1.000000 to 1.000015 mg/L | 1 ± 1e-3 | pass |
| 6. Groundwater concentration (1 h, 2 h) | param_gw.txt | 0.999962 to 1.000310, 0.999965 to 1.000202 mg/L | 1 ± 1e-3 | pass |
| 3. Ledger closure | param_gw.txt | 3.9e-8 | ≤ 1e-6 | pass |
| 4. out_intake_g and the well pumping | param_gw.txt | 28.7960 g, 28.800000 m³ (relative 1.4e-4) | ≤ 1e-3 | pass |
| 7. in_gwc_g and the water drawn from the conduit | param_gw.txt | 36.000000 g, 36.000001 m³ (relative 4.0e-8) | ≤ 1e-6 | pass |

- The depth change of all 16 compartments matches the expected values of the formulas above within 1e-5 m (Figure 3 (b)).
  - For example, B receives 360 m³ over an effective area of 410 m² (8 cells with porosity 0.5 and 10 m² of the channel cell)
    and rises by 0.878 m.
  - The levels on both sides of the culverts (D and E, F and G) become equal within 2 h (±0.500 m).
- The surface concentration departs most from 1 at (7, 15) of K, which receives the water drawn from the pond (−3.2e-5 at 1 h,
  −2.2e-5 at 2 h). The pond concentration is 1.000100, the size of the one-step lag above (1e-4).
- In the initial output C0000 the surface concentration of the pond cell (3, 11) is 2.0 mg/L. Initialisation lets the pond take
  0.5 m of this cell's water, and its substance moves into the pond after the first step (`mass_rs_g` in the ledger goes from
  0 g to 50 g at 10 min). The criteria only look at the outputs at 1 h and 2 h.
- The 504.0000 g of `out_intake_g` in param.txt matches the 504.000000 m³ of water that left to a relative 5e-13, and the
  ledger closure residual is 0 in the printed digits.
- The deviations of the groundwater concentration in param_gw.txt are at the two well cells (3, 3) and (4, 4) (+3.1e-4 at 1 h,
  +2.0e-4 at 2 h) and at the channel cell (4, 16) (−3.8e-5).
  - The water pumped by the well is on average a relative 1.4e-4 below 1 in concentration (28.7960 g / 28.8 m³), and the
    0.0040 g left behind stays in the groundwater of the two well cells (20 m³ of water), giving +2.0e-4 (values from Cg and
    Hg at 2 h).
  - developer.md §30.10 treats this as the known deviation of infiltration entrainment, but this test does not isolate the
    cause. The tolerance of 1e-3 in criteria 4 and 6 is wide enough to allow this deviation.
- The 36.000001 m³ of water drawn from the conduit (from the single-precision map outputs) and the 36.000000 g of `in_gwc_g`
  match to a relative 4e-8.

## Limitations

- Transfers are instantaneous like the water; travel time, mixing and settling inside the conduit are not represented.
- Every compartment has the same concentration, so an error that carried the concentration of some cell other than the intake
  cell would not be caught. What is caught is an error in the fraction carried or in the basis ($`g_v w_f A`$).
- Kd partitioning is not used ($`f_d = 1`$). That only the dissolved part is carried with Kd enabled is not checked.
- Suspended sediment, the salt-water layer, driftwood and debris are not carried by structures and stay on the intake side. This
  test covers water quality only.
- Water drawn from a pond is lower in concentration by the absorption of one step / storage (1e-4 in this configuration).
- param_gw.txt does not use porosity, so withdrawals from below the surface in cells with porosity are not checked.
- There is no per-structure breakdown (`out_intake_g` is the total of withdrawals out of the model). That the release of an
  internal source (positive rate) is clean water is not checked either.

## How to run

```
make
./Run.sh            # serial (both configurations in about 11 s or less)
./Run_MPI.sh 2      # MPI (param.txt only; N ranks, default 2)
python3 Fig.py      # draw Figures 1 to 3 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

Run.sh compares Log.txt and wq.csv of param.txt with the reference (regression) and applies criteria 1 to 5 with
`Check_wqstruct.py`. It then runs param_gw.txt and applies criteria 1, 3, 4, 6 and 7. Run_MPI.sh runs param.txt on N ranks,
compares Log.txt and wq.csv with the serial reference at ULP = 0, and then applies criteria 1 to 5. With two or more ranks, the
intake of P1 (compartment A) and its receiving cells (compartment B) lie in the bands of different ranks. Run_MPI.sh does not
run param_gw.txt. To check it with MPI, copy the serial `result_gw` aside and compare Log.txt and wq.csv of
`mpirun -np N ./encflow_mpi param_gw.txt` with it.

| File | Contents |
|---|---|
| `make_data.py` | writes the inputs in `data_wqstruct/` (ground level, initial depth, porosity, channel mask and channel width, pond, conduit capacity; the inputs are stored, so this is for regeneration) |
| `param.txt` | configuration with surface structures and withdrawals (compared with the regression reference) |
| `param_gw.txt` | configuration with withdrawals from below the surface |
| `Run.sh`, `Run_MPI.sh` | runs, regression and criteria |
| `Check_wqstruct.py` | criteria (`conc` for 1, `tank` for 2, `ledger` for 3, `intake` for 4, `active` for 5, `gwconc` for 6, `gwc` for 7) |
| `Fig.py` | Figures 1 to 3 |
| `reference/` | regression reference (param.txt, Log.txt, wq.csv) |
| `result/`, `result_gw/` | results (maps in bil: concentration C, depth H, pond Hrs, groundwater Cg, Hg, Hgc) |

## Related documents

- [Water quality](../../../docs/en/users_guide/wq.md) — transfer by structures and withdrawals, with its limits and accuracy
- [Structures](../../../docs/en/users_guide/structure.md), [boundary conditions](../../../docs/en/users_guide/boundary.md)
  (internal sources), [groundwater](../../../docs/en/users_guide/gwflow.md) (well pumping, conduit continuum layer)
- developer.md §30.7 (carrying mass with ponds) and §30.10 (water-quality mass carried by structures and withdrawals)
- [test/wqbound](../../wqbound/en/README.md), [test/damwq](../../damwq/en/README.md), [test/gwwidth](../../gwwidth/en/README.md)
