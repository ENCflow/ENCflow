# test/kdpart — equilibrium partitioning (Kd) between dissolved and particulate phases and the ledger of particulate settling

> English mirror of test/kdpart/README.md. The Japanese file is the master copy.

[日本語](../README.md)

`wq_kd` partitions a sorbing substance in equilibrium between the dissolved phase and the particulate phase (attached to
suspended sediment)
([“Two-phase partitioning of sorbing substances” in the water-quality chapter](../../../docs/en/users_guide/wq.md#two-phase-partitioning-of-sorbing-substances-kd-eg-heavy-metals)).
This case checks that the 400 g injected from a point source is divided among the surface, the groundwater and the surface
buildup pool with no excess or deficit (closure of the ledger), and that increasing Kd 1000-fold increases settling and
decreases infiltration (monotonicity). A point source at the centre and a constant infiltration are superposed on the collapse
of a water mound that entrains suspended sediment (the same as [test/suspend](../../suspend/en/README.md)). The equations are
in §3 of [water-quality models](../../../docs/en/users_guide/wq_models.md#3-settling).

After 8 s with Kd = 200 L/kg, 399.34 g of the 400 g remains at the surface, 0.613 g has settled and 0.0446 g has infiltrated.
With Kd = 2e5 L/kg, settling increases to 36.5 g (60 times) and infiltration decreases to 0.0280 g (0.63 times). In both cases
the sum of the three is 400 g within the printed digits of `wq.csv` (8 significant digits; relative 2.7e-8 or less). The
judgement looks only at the direction of the changes; the amounts of settling and infiltration themselves are not compared with
an analytical solution.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: water mound and point source, section, paths of the mass](figs/setup.webp)

**Figure 1** Setup. (a) Plan. Water 0.5 m deep is placed on a flat floor with walls on all four sides, with a water mound at the
centre. The point source is the central cell. (b) Section through the centre. The water mound collapses and spreads in all
directions, entraining the sand on the floor. The movable layer below the floor also serves as the soil layer of infiltration.
(c) Paths of the mass. Of the mass at the surface, only the dissolved phase $`f_d`$ infiltrates, and the particulate phase
$`1 - f_d`$ sinks into the surface buildup pool at the settling velocity of the suspended sediment.

| Item | Value |
|---|---|
| Domain and grid | 101 × 101 cells, Δx = Δy = 1 m, flat floor (z = 0), walls on all four sides |
| Initial water | Water 0.5 m deep with a cosine-shaped water mound of +1 m at the centre (radius 15 m; initial user routine `wave_hump`). The same as test/suspend |
| Suspended sediment | `f_suspend = 1`, equilibrium concentration formula `f_esform = 1`, d50 = 0.2 mm (settling velocity 0.0253 m/s; Rubey's formula[^rubey33]), `susp_tausc = 0.05`, `susp_esa = 1e-4`, `susp_beta = 1`, movable layer 10 m, porosity 0.4 |
| Infiltration | Green-Ampt (`f_gwvertical = 2`), K_sv = 36 mm/h, ψ_f = 0 (constant infiltration capacity). The soil layer is 10 m, the same as the movable layer. No lateral flow |
| Water quality | 50 g/s at the point source (51, 51) (400 g in 8 s). `f_wq_settle = 1` (settling goes to the surface buildup pool). No washoff (resuspension) or decay |
| Roughness and time | n = 0.03, dt = 0.1 s, 8 s. `wq.csv` every 1 s, maps at 8 s |

| Configuration | param | Kd (`wq_kd`) | Result | Items judged |
|---|---|---|---|---|
| Base | `param.txt` | 200 L/kg | `result/` | 1, 2, 3 |
| Kd × 1000 | `param_hi.txt` | 2e5 L/kg | `result_hi/` | 2, 3 |

## Theory

**Mass balance.** The domain has walls on all four sides and there is no decay. Settling is an internal transfer to the surface
buildup pool, and there is neither washoff (return from the pool to the water) nor lateral groundwater flow. The sum of the
surface mass $`M_s`$, the groundwater mass $`M_g`$ and the pool mass $`M_p`$ equals the mass $`I`$ injected from the point
source, and the groundwater and pool masses equal the cumulative infiltration $`F_{gw}`$ and the cumulative settling $`F_{set}`$.

```math
M_s(t) + M_g(t) + M_p(t) = I(t) = 50\,t\ \mathrm{g},
\qquad
M_g = F_{gw},
\qquad
M_p = F_{set}
```

**Equilibrium partitioning.** In each cell and each step, the dissolved fraction $`f_d`$ is obtained from the mass
concentration of suspended sediment $`C_{ss}`$ and the partition coefficient $`K_d`$ (wq_models.md §3). $`\rho_s`$ is the
density of the sand, 2650 kg/m³ from the submerged specific gravity 1.65 (the default of `fluv_sgrav`). Cells without suspended
sediment have $`f_d = 1`$.

```math
f_d = \frac{1}{1 + K_d\,C_{ss}},
\qquad
C_{ss} = \frac{\rho_s\,h_s}{v_h},
\qquad
K_d\,[\mathrm{m^3/kg}] = 10^{-3}\,\texttt{wq\_kd}\,[\mathrm{L/kg}]
```

**Infiltration and settling.** Infiltration carries only the dissolved phase (the particulate phase does not enter the soil and
remains at the surface), and the particulate phase sinks at the settling velocity of the suspended sediment $`w_f`$.

```math
\Delta c_q^{\,gw} = -\,f_d\,c_q\,\frac{f_x}{h + f_x},
\qquad
\Delta c_q^{\,set} = -\,(1 - f_d)\,c_q\,\min\!\left(\frac{w_f\,\Delta t}{v_h},\ 1\right)
```

**Monotonicity.** In cells with suspended sediment, raising $`K_d`$ lowers $`f_d`$, so from the same state more mass settles and
less is carried by infiltration. In cells without suspended sediment $`f_d = 1`$ is kept, so however much $`K_d`$ is raised,
infiltration does not become 0.

```math
\frac{\partial f_d}{\partial K_d} = -\frac{C_{ss}}{(1 + K_d\,C_{ss})^2} \le 0
```

**Minimal configuration in ENCflow.** The transported state is the single $`c_q`$. The two phases move at the speed of the
water and differ only in the vertical exchanges (infiltration and settling). The partitioning is not coupled with the erosion
and deposition fluxes of the suspended sediment (K1 of developer.md §30.6). Guide values of $`K_d`$ from the literature are in
wq_models.md §3.

| Symbol | Meaning | Unit |
|---|---|---|
| $`M_s`$, $`M_g`$, $`M_p`$ | mass at the surface, in the groundwater and in the surface buildup pool (`mass_surface_g`, `mass_gw_g`, `mass_pool_g`) | g |
| $`I`$ | cumulative mass injected from the point source (`in_point_g`) | g |
| $`F_{gw}`$, $`F_{set}`$ | cumulative infiltration and settling (`to_gw_g`, `settle_g`) | g |
| $`f_d`$ | dissolved fraction | — |
| $`K_d`$ | equilibrium partition coefficient (`wq_kd`) | L/kg |
| $`C_{ss}`$, $`h_s`$, $`\rho_s`$ | mass concentration of suspended sediment, thickness of the sediment column, density of the sand | kg/m³, m, kg/m³ |
| $`c_q`$, $`h`$, $`v_h`$ | mass per unit area at the surface, water depth, base depth of the concentration | g/m², m, m |
| $`f_x`$, $`w_f`$ | infiltration in one step, settling velocity of the suspended sediment | m, m/s |

## Pass criteria

`Run.sh` judges the following three items, and the case passes when all of them are satisfied. Items 2 and 3 are in
`Check_kdpart.py` and use the last row of `wq.csv` (8 s). The relative tolerance 1e-6 matches the printed digits of `wq.csv`
(8 significant digits).

**1. Agreement with the reference** (`param.txt`; `../Scripts/Run_case.sh`, `Compare_ref.sh`). The numbers in `result/Log.txt`
and `result/wq.csv` are compared with the numbers at the same positions in `reference/`, and all printed digits must agree
(ULP = 0). $`a`$ is the computed value, $`b`$ the reference value and $`q`$ the last printed digit of the number.

```math
\mathrm{round}\!\left(\frac{|a - b|}{q}\right) = 0
```

**2. Closure of the ledger and activity of partitioning and infiltration** (both configurations; `Check_kdpart.py closure`).

```math
\left| (M_s + M_g + M_p) - I \right| \le 10^{-6}\,I,
\qquad
F_{set} > 0,
\quad
F_{gw} > 0,
\quad
M_p > 0
```

**3. Monotonicity** (`Check_kdpart.py monotonic`; lo is `param.txt` and hi is `param_hi.txt`).

```math
F_{set}^{\,hi} > F_{set}^{\,lo},
\qquad
F_{gw}^{\,hi} < F_{gw}^{\,lo}
```

The dissolved fraction $`f_d`$ and the concentration of suspended sediment are not judged (the Run.sh runs do not output the map
of suspended sediment `Hs`).

## Results

![Results: stored masses, closure of the ledger, maps of the concentration and the surface buildup pool](figs/kdpart.webp)

**Figure 2** (a) Stored masses (logarithmic axis). Solid lines are Kd = 200 L/kg, dashed lines Kd = 2e5 L/kg, and + is the
cumulative input. The groundwater and pool masses equal the cumulative infiltration and settling. (b) The closure residual of
item 2 at each output time. The grey band is the tolerance; the last row is judged. (c)(d) Concentration C at 8 s (dissolved
plus particulate), (e)(f) surface buildup pool B (1 kg/ha = 0.1 g/m²). A 17 m square around the point source is enlarged;
white cells are 0 and + is the point source.

| Item | Quantity | Kd = 200 L/kg | Kd = 2e5 L/kg | Tolerance | Result |
|---|---|---|---|---|---|
| 1 | `Log.txt`, `wq.csv` | identical to the reference | (not compared) | ULP = 0 | pass |
| 2 | mass_surface + mass_gw + mass_pool | 399.34285 + 0.044573537 + 0.61257526 (difference from in_point 1.2e-6 g) | 363.43713 + 0.027956131 + 36.534915 (difference 1.1e-6 g) | 400 ± 4e-4 g | pass |
| 2 | settle, to_gw, mass_pool | 0.61257526, 0.044573537, 0.61257526 g | 36.534915, 0.027956131, 36.534915 g | positive | pass |
| 3 | settle | 0.61257526 g | 36.534915 g (60 times) | increases | pass |
| 3 | to_gw | 0.044573537 g | 0.027956131 g (0.63 times) | decreases | pass |

- At 8 s the substance stays within ±7 cells of the point source (C > 0 in 141 cells and 125 cells), and the concentration in
  the source cell is 890 mg/L. The source cell holds 59 % of the surface mass with Kd = 200 L/kg and 65 % with 2e5 L/kg.
- The closure residual is relative 2.7e-8 or less at every output, the size of the rounding of the printed digits of `wq.csv`.
  In every row, `mass_gw_g = to_gw_g` and `mass_pool_g = settle_g` agree in all digits, and `wash_g` is 0. The sum of the pool
  map B (× 0.1 g/m² × 1 m²) matches `mass_pool_g` (0.6127 g and 0.6126 g, 36.5347 g and 36.5349 g).
- Increasing Kd 1000-fold changes settling only 60 times and infiltration only 0.63 times. In a run that outputs the map of
  suspended sediment `Hs` (a computation not in Run.sh: `f_out_hs = 1` and `f_output_mode = 3` are added to `param.txt`, the
  case is run serially, and $`C_{ss} = \rho_s h_s/h`$ is obtained from the float32 `Hs` and `H`), $`C_{ss}`$ in the source cell
  is nearly 0 at 9e-6 kg/m³, and the suspended sediment is dense in a ring 10–20 m from the point source (around 2.4 kg/m³, at
  most 2.6 kg/m³). Within the reach of the substance (cells with C > 0), $`C_{ss}`$ is 0–1.5 kg/m³, and $`f_d`$ weighted by the
  surface mass is 0.995 with Kd = 200 L/kg and 0.71 with Kd = 2e5 L/kg. With Kd = 200 L/kg, $`f_d`$ = 0.5 needs
  $`C_{ss}`$ = 5 kg/m³, and $`f_d`$ in this run is 0.65 or more in every cell.
- With either Kd, the pool B is smaller in the source cell than around it (Figure 2 (e)(f); the source cell has 0.0001 and
  0.0520 kg/ha, the 8 neighbouring cells 0.031–0.467 and 10.5–56.0 kg/ha). This agrees with $`C_{ss}`$ at 8 s being nearly 0 in
  the source cell (the separate run above), so that hardly any particulate phase forms there.

## Limitations

- Items 2 and 3 look only at the closure and the direction of the changes. The amounts of settling and infiltration are not
  compared with an analytical solution; they are only fixed by item 1 (the reference with Kd = 200 L/kg). The results with
  Kd = 2e5 L/kg are not compared with a reference.
- The 0.613 g that settle cannot be read as a physical amount. Most of it is the substance that the numerical diffusion of the
  grid spreads to where there is suspended sediment. With one third of the grid spacing and of the time step it becomes 0.058 g,
  with one fifth 0.025 g (calculations not in Run.sh, with the point source on the same square of 1 m).
- The Run.sh runs do not output the map of suspended sediment, so the dissolved fraction $`f_d`$ cannot be checked from the
  result files (the values above come from a separate run). At 8 s the substance does not reach the ring of dense suspended
  sediment, and a state in which the partitioning acts strongly (most of the surface mass particulate) is not tested.
- The shape of the spreading is not checked. The point source is one cell and the substance spreads over only a few cells, so
  the eight arms in Figure 2 (c)–(f) are a bias of the grid directions (the limits in
  [numerical diffusion of diagonal links §3.5](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-flux)). At 8 s there is 5.9 g in each
  neighbour of the point source to the north, south, east and west and 24 g in each diagonal neighbour. In transport without
  mixing, with particles moved by the same velocities, there is 30 g and 10 g (a computation not in Run.sh, without
  infiltration and settling).
- Washoff (`wq_wash_kf`) is not used, so the resuspension cycle of `f_wq_settle = 1` is not checked. There is no lateral
  groundwater flow either, and the substance in the groundwater does not move.
- The partitioning is not strictly coupled with the erosion and deposition fluxes of the suspended sediment (the metal-to-sand
  ratio of the bed exchange layer) (K2; developer.md §30.6, [docs/wq_metal_plan.md](../../../docs/wq_metal_plan.md) §5, in
  Japanese).
- That a restart round trip (saved at 4 s and continued to 8 s) is bit-identical in the C, H and B maps and the Log is a record
  in developer.md §30.6 (a computation not in Run.sh).

## How to run

```
make
./Run.sh            # serial (about 10 s or less). Compares with the reference (ULP = 0), judges item 2, runs param_hi.txt and judges items 2 and 3
./Run_MPI.sh 2      # MPI (2 ranks; ./Run_MPI.sh 4 for 4 ranks)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (English version: python3 Fig.py en, in en/figs/)
```

`Run_MPI.sh N` compares the `Log.txt` and `wq.csv` of an N-rank run with the same serial reference under the same condition
(ULP = 0) and judges item 2 for `param.txt` (it does not run `param_hi.txt` and does not judge item 3). The
nightly CI (`.github/workflows/nightly.yml`) runs `./Run.sh` and `./Run_MPI.sh` with 1, 2 and 4 ranks. The reference is
recreated with `./Run.sh -u` only after a person has checked the results (absolute rule 1 of CLAUDE.md).

| File | Contents |
|---|---|
| `param.txt` | base configuration (Kd = 200 L/kg) |
| `param_hi.txt` | Kd × 1000 configuration (2e5 L/kg; not compared with the reference) |
| `Run.sh`, `Run_MPI.sh` | run and judgements (items 1–3 serial; item 1 and item 2 of `param.txt` with MPI) |
| `Check_kdpart.py` | item 2 (`closure`) and item 3 (`monotonic`) |
| `reference/` | the `Log.txt`, `wq.csv` and `param.txt` compared against, and the build record (`env/`) |
| `Fig.py` | Figures 1 and 2 |
| `result/`, `result_hi/` | results (`wq.csv`, maps of concentration C, surface buildup pool B and depth H) |

## Related documents

- [Water quality](../../../docs/en/users_guide/wq.md) — “Two-phase partitioning of sorbing substances”, `wq_kd`, `f_wq_settle`, the columns of the ledger `wq.csv`
- [Water-quality models](../../../docs/en/users_guide/wq_models.md) §3 — equations of the dissolved fraction and particulate settling, literature values of Kd
- [Sediment transport models](../../../docs/en/users_guide/sediment.md) §4 — suspended sediment (`f_suspend`) and the settling velocity
- developer.md §30.6 (implementation and verification record of Kd equilibrium partitioning), [docs/wq_metal_plan.md](../../../docs/wq_metal_plan.md) §5 (in Japanese)
- [test/suspend](../../suspend/en/README.md) (conservation of suspended sediment in the same collapse of a water mound), [test/gwseep](../../gwseep/en/README.md) (the groundwater pathway)

## References

[^rubey33]: Rubey, W. W. (1933): Settling velocities of gravel, sand, and silt particles. *Am. J. Sci.*, 25, 325–338. (settling velocity of suspended sediment)
