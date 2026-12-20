# test/conduit — analytical equilibrium of the conduit continuum layer (f_gwconduit), and conservation and symmetry of the full coupling

> English mirror of test/conduit/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case verifies the conduit continuum layer, which represents sub-grid conduit networks such as sewers as an
equivalent continuum ([groundwater chapter](../../../docs/en/users_guide/gwflow.md#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit)).
What `Run.sh` judges is schematic experiment A. Uniform ponded water on a flat closed domain drains through inlets into
the conduit layer, and after the conduits fill the confined head comes to equilibrium with the surface water level; this
equilibrium is compared with the analytical value (agreement to all 14 digits shown in the Log), and the Log is compared
with the reference. Schematic experiments B and C are manual checks (`./Run_lat.sh`; neither `Run.sh` nor the CI runs
them). The inlets are limited to the central 3 × 3 cells, and lateral flow in the conduit layer, infiltration and leakage
are all active; they check mass conservation and the symmetry of the distributions (a self-check without an analytical
solution).

In A the surface depth first falls along the analytical solution of the weir law (relative difference at most
1.5×10⁻⁴), the conduits are full at 98.5 s, the 100 s row agrees with the equilibrium value 0.04895104895105 m, and
nothing moves afterwards. The values for B and C come from running `./Run_lat.sh` by hand (computations not included in
Run.sh): the distributions at 120 s are point- and transpose-symmetric with zero deviation, and the centre of the conduit
layer is pressurized beyond its capacity of 0.05 m, up to 0.0610 m.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plans of A and of B and C, schematic vertical section, piecewise head](figs/setup.webp)

**Figure 1** Setup. (a) Plan of schematic experiment A. Every cell of the closed 42 m square domain has inlets at a
uniform density (black dots). (b) Plan of schematic experiments B and C. Inlets are only in the central 3 × 3 cells;
pressurization is judged at the centre cell. (c) Schematic vertical section. The conduit layer is a continuum from the
bottom $`z_b = -2`$ m to the crown at $`-1`$ m; after filling, a pseudo slot carries the confined head. The soil layer,
leakage and inflow, and lateral flow in the conduit layer exist only in B and C. (d) Piecewise head. The equilibrium of
A is the intersection of the conduit head with the line of the surface water level.

| Item | Schematic experiment A (`param.txt`) | Schematic experiments B (`param_lat.txt`) and C (`param_latgw.txt`) |
|---|---|---|
| Domain and grid | 42 m × 42 m, 21 × 21 cells (Δx = Δy = 2 m), flat (z = 0), roughness 0.05, walls on all sides | Same |
| Initial | Uniform ponding h₀ = 0.1 m, empty conduit layer | Same |
| Inlets | Uniform in all cells, N = 0.01 per m² (one per 100 m²) | Only in the central 3 × 3 cells, N = 0.05 per m² (`data_conduit/inlet.txt`) |
| Conduit layer | Capacity c = 0.05 m, depth 2 m, unconfined storage coefficient s_y = 0.05, pseudo slot s_slot = 0.001, no lateral flow | Same except s_slot = 0.01. Lateral flow by the √ law (conductance density 2×10⁻³ m²/s, linearization width ε_h = 0.05 m) |
| Inlet coefficients | Weir c_w = 2.66 m^(3/2)/s, orifice c_o = 0.15 m² | Same |
| Soil layer | None (impervious surface) | 0.5 m thick, Green-Ampt infiltration 10 mm/h (constant with suction 0), conduit ⇔ soil exchange 20 mm/h. C also has lateral flow in the soil layer (360 mm/h, diagonal share 1/3) |
| Time | dt = 0.05 s, 150 s. The conduit layer is updated every step | dt = 0.05 s, 120 s. The groundwater system every 0.25 s |
| Output | Log every 10 s (all significant digits), distributions H and Hgc every 50 s | Log every 10 s, distributions every 60 s |

| Configuration | Difference | Pass criteria |
|---|---|---|
| A | Uniform inlets, no lateral flow. Has an analytical equilibrium | Regression (Log.txt), A1–A5 |
| B | Central inlets, lateral flow in the conduit layer, infiltration, leakage | B1–B4 |
| C | B plus lateral flow in the soil layer (`gw_diagratio = 1/3`) | B1–B4, C1 |

## Theory

**Piecewise head.** The conduit head $`H`$ follows from the conduit storage $`h_{gc}`$ (depth per unit cell area) as a
piecewise-linear function. The pressurized flow after filling is a continuum version of the Preissmann slot[^cunge64].

```math
H = z_b + \frac{h_{gc}}{s_y}\quad(h_{gc} \le c),
\qquad
H = z_b + \frac{c}{s_y} + \frac{h_{gc} - c}{s_{slot}}\quad(h_{gc} > c)
```

In this case the head at the crown is $`z_b + c/s_y = -2 + 1 = -1`$ m.

**Inlet inflow.** When the surface water level $`z + h`$ is above the conduit head, water flows in at the inlet density
$`N`$ times the single-inlet formula: the weir law while unconfined, the orifice law when full.

```math
q_{in} = N\,c_w\,h^{3/2}\quad(h_{gc} < c),
\qquad
q_{in} = N\,c_o\sqrt{2g\,(z + h - H)}\quad(h_{gc} \ge c)
```

The inflow in one step is capped by the amount that equalizes the surface water level and the conduit head (to prevent
oscillations from overshooting; developer.md §46.4). The coefficients $`c_w`$ and $`c_o`$ are empirical values
([groundwater models](../../../docs/en/users_guide/gwflow_models.md) §6).

**Analytical solution of experiment A.** The domain is closed and every cell is the same, so there is no lateral flow,
each cell follows the same ordinary differential equation, and $`h + h_{gc} = h_0`$ holds. While unconfined only the weir
law acts, so the surface depth has a closed form.

```math
\frac{dh}{dt} = -N c_w h^{3/2}
\quad\Longrightarrow\quad
h(t) = \left(h_0^{-1/2} + \frac{N c_w t}{2}\right)^{-2},
\qquad
t_{full} = \frac{2}{N c_w}\left[(h_0 - c)^{-1/2} - h_0^{-1/2}\right] = 98.5\ \mathrm{s}
```

When the conduits are full ($`h_{gc} = c`$), the surface water level is still 1.05 m above the crown head, and more water
flows in by the orifice law. The confined head rises $`1/s_{slot} = 1000`$ times faster, so within a few steps it catches
up with the surface water level and stops at the equalization cap. The equilibrium follows from equal level and head
and from mass conservation (the intersection in Figure 1 (d)).

```math
z + h = z_b + \frac{c}{s_y} + \frac{h_{gc} - c}{s_{slot}},
\quad
h + h_{gc} = h_0
\quad\Longrightarrow\quad
h_{gc,eq} = \frac{h_0 - z_b - c/s_y + c/s_{slot}}{1 + 1/s_{slot}} = \frac{51.1}{1001}\ \mathrm{m},
\quad
h_{eq} = \frac{49}{1001}\ \mathrm{m}
```

**Self-check of experiments B and C.** There is no analytical solution. The lateral flux in the conduit layer is the
√ law, the form of turbulent conduit flow (a continuum version of Mode 2 of MODFLOW-CFP[^shoemaker08]).

```math
q_k = C_k\,f_e\,\sqrt{\frac{\lvert H_c - H_n\rvert}{\Delta s_k}}\ \mathrm{sign}(H_c - H_n),
\qquad
C_k = \min(c_{nd,c},\,c_{nd,n})\,L_k
```

Where the head difference is below $`\varepsilon_h`$ the law is linearized. Inlets, lateral flow, infiltration and
leakage only move water within the closed domain, so the total $`S_{total}`$ should stay at $`h_0`$. The domain, the inlets
and the initial depth are point-symmetric and unchanged when x and y are swapped, so if the discretization has no
directional bias the distributions keep these two symmetries.

**Stability limit of the conduit layer (C).** The upper limit of the explicit lateral flow is set by the sum of the edge
conductances and is shown on screen at initialization ([groundwater models](../../../docs/en/users_guide/gwflow_models.md) §6).

```math
\Delta t_{\lim} = \frac{\Delta x\,\Delta y}{2\,\max(1/s_y,\ 1/s_{slot})\,\sum_k C_k\sqrt{1/(\Delta s_k\,\varepsilon_h)}} = 0.518\ \mathrm{s}
```

The passage widths $`L_k`$ of the conduit layer are built with its own diagonal share `gwc_diagratio` (default
$`2/(2+\sqrt2)`$; all 8 equal). Built with the soil layer's share of 1/3, $`\Delta t_{\lim}`$ would be 0.457 s, so the same line
in C as in B confirms that the conduit widths are not dragged along by the soil-layer share (developer.md §98).

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$, $`h_0`$ | Surface depth and its initial value (0.1) | m |
| $`h_{gc}`$ | Conduit storage (per unit cell area; output Hgc, Log S_grnd) | m |
| $`H`$ | Conduit head | m |
| $`z`$, $`z_b`$ | Ground elevation (0) and conduit bottom (z − 2) | m |
| $`c`$ | Capacity of the conduit layer (0.05) | m |
| $`s_y`$, $`s_{slot}`$ | Unconfined storage coefficient (0.05) and pseudo-slot storage coefficient (A 0.001, B and C 0.01) | — |
| $`N`$ | Inlet density | per m² |
| $`c_w`$, $`c_o`$ | Weir coefficient per inlet (2.66: overflow coefficient 1.77 m^(1/2)/s × inlet perimeter 1.5 m) and orifice coefficient (0.15) | m^(3/2)/s, m² |
| $`t_{full}`$ | Time at which the weir law fills the conduits | s |
| $`q_k`$, $`C_k`$ | Lateral flux and conductance of edge $`k`$ | m³/s, m²/s |
| $`c_{nd}`$ | Conductance density (2×10⁻³) | m²/s |
| $`L_k`$, $`\Delta s_k`$ | Passage width of the edge and distance between cell centres | m |
| $`f_e`$ | Mean filling ratio $`\min(h_{gc}/c, 1)`$, capped on the upstream side | — |
| $`\varepsilon_h`$ | Linearization width of the √ law (0.05) | m |

## Pass criteria

**What Run.sh judges (A and S).** `Run.sh` runs A and compares `result/Log.txt` with `reference/Log.txt` through
`Compare_ref.sh` (ULP = 0, RTOL = 0, ATOL = 0). For each numeric token the difference
$`d`$ passes if $`d \le \mathrm{ATOL} + \mathrm{RTOL}\cdot\max(\lvert a\rvert, \lvert b\rvert)`$ or if the number of quanta of the last
printed digit is at most ULP; here every token must agree as printed. The numbers of rows and columns must also
agree, and if `param.txt` differs from the reference the comparison stops as impossible. Then `Check_conduit.py A
result` judges the items below. $`S_{surf}`$, $`S_{grnd}`$ and $`S_{total}`$ are the values in each Log row; the tolerance
$`10^{-13}`$ is the rounding of the 14 digits shown in the Log (half a quantum, $`5\times10^{-15}`$) plus a margin.

**A1. Reaches 150 s.** The time of the last row satisfies $`\lvert t - 150\rvert < 10^{-6}`$ s.

**A2. The total is conserved** (all 16 rows).

```math
\max_{\mathrm{rows}} \left|S_{total} - h_0\right| < 10^{-13}
```

**A3. Monotonic approach to the equilibrium without overshoot.** For adjacent rows $`k`$ and $`k+1`$

```math
S_{surf}^{k+1} \le S_{surf}^{k} + 10^{-13},
\quad
S_{grnd}^{k+1} \ge S_{grnd}^{k} - 10^{-13},
\quad
\min_k S_{surf}^{k} \ge h_{eq} - 10^{-13},
\quad
\max_k S_{grnd}^{k} \le h_{gc,eq} + 10^{-13}
```

**A4. The last row (150 s) equals the equilibrium.**

```math
\left|S_{surf} - h_{eq}\right| < 10^{-13},
\qquad
\left|S_{grnd} - h_{gc,eq}\right| < 10^{-13}
```

**A5. The distributions at 150 s are uniformly the equilibrium.** In every cell of the 3rd output (`H0003.txt`,
`Hgc0003.txt`; 21 × 21), $`\lvert H - h_{eq}\rvert \le 5\times10^{-5} + 10^{-9}`$ and $`\lvert Hgc - h_{gc,eq}\rvert \le 5\times10^{-5} + 10^{-9}`$
(the distributions are written with 4 decimals, so the tolerance is half a quantum plus a margin).

**S1, S2. Input errors stop the run at start-up** (developer.md §188). `Run.sh` runs two settings that must stop and
checks that each ends with a nonzero exit code and prints the `ERROR:` line below.

- S1 (`param_stop_inlet.txt`): there is no inlet-density map and the uniform inlet density is negative
  (`gwc_inlet = -0.01`). It stops with `list_gwflow_conduit: gwc_inlet must be >= 0`.
- S2 (`param_stop_leak1.txt`): exchange with the soil layer is requested (`gwc_leak_layer = 1`) although no model runs
  layer 1 as a soil layer (`f_gwvertical = 2`, `f_gwlateral = 1` or `f_gwlayer2 = 1`). The soil-depth array is
  allocated through a distributed soil depth (`f_sdtype = 1`). It stops with
  `gwflow_conduit: gwc_leak_layer=1 requires a soil model for layer 1`.

**Manual checks (B and C; computations not included in Run.sh).** `Run_lat.sh` runs B and C and judges each with
`Check_conduit.py B` (no comparison with a reference). Neither `Run.sh` nor the CI runs it.

**B1. Reaches 120 s.** The time of the last row satisfies $`\lvert t - 120\rvert < 10^{-6}`$ s.

**B2. The total is conserved** (all 13 rows). The inequality is the same as A2.

**B3. The distributions are point- and transpose-symmetric.** In every cell of the 2nd output (`Hgc0002.txt`,
`H0002.txt` at 120 s) the written values are exactly equal ($`a_{j,i}`$ is the value in row $`j`$, column $`i`$; $`j, i = 0, \dots, 20`$).

```math
\max_{j,i}\left|a_{j,i} - a_{20-j,\,20-i}\right| = 0,
\qquad
\max_{j,i}\left|a_{j,i} - a_{i,j}\right| = 0
```

**B4. The centre is pressurized.** The centre cell has $`Hgc_{10,10} > c = 0.05`$ m (the confined branch was used).

**C1. The stability line of the conduit layer is the same as in B.** The screen line `gwflow_conduit: dt limit` is
identical as a string between B (`Screen_lat.log`) and C (`Screen_latgw.log`) (judged by `Run_lat.sh`).

## Results

![Results: storage time series of experiment A, distance to the equilibrium, difference from the weir-law solution](figs/equilibrium.webp)

**Figure 2** Schematic experiment A. (a) Storage in the Log. The surface falls along the weir-law solution (black
solid line) and reaches the analytical equilibrium (dashed) within a few steps after filling. (b) Distance to the
equilibrium and to the initial value (log scale). The grey band is the tolerance of items A2–A4. The difference of
1×10⁻¹⁵ from 100 s on is the rounding of the Log, and the difference of the total is 0 in every row. (c) Relative
difference of the surface depth from the weir-law solution while unconfined (not judged).

![Results: distributions of experiments B and C at 120 s, and profiles from the centre](figs/lateral.webp)

**Figure 3** Schematic experiments B and C at 120 s (results of running `./Run_lat.sh` by hand; computations not
included in Run.sh). (a) Conduit storage of B. The black line is the contour of the
capacity 0.05 m; inside it the layer is pressurized. (b) Surface depth of B. (c) Storage profiles from the centre cell
along the axis (row 10) and along the diagonal; filled markers are B, open markers C.

| Item | Computed | Theory / reference | Verdict |
|---|---|---|---|
| A: S_surf at 150 s | 0.04895104895105 m | h_eq = 49/1001 = 0.04895104895105 m | Pass (A4) |
| A: S_grnd at 150 s | 0.05104895104895 m | h_gc,eq = 51.1/1001 = 0.05104895104895 m | Pass (A4) |
| A: max difference of S_total from h₀ (16 rows) | 0 | below 1e-13 | Pass (A2) |
| A: monotonicity | No overshoot. First row equal to the equilibrium: 100 s | Full at 98.5 s (weir law) | Pass (A3) |
| A: distributions at 150 s | H 0.0490, Hgc 0.0510 (all cells) | h_eq and h_gc,eq to 4 decimals | Pass (A5) |
| A: regression | `result/Log.txt` byte-identical to the reference | ULP = 0 | Pass |
| S: stops at start-up | Exit code 1 and the expected message for both settings | Stop | Pass (S1, S2) |
| B: max difference of S_total from h₀ (13 rows) | 0 | below 1e-13 | Pass (B2; manual check) |
| B: symmetry deviation (Hgc, H) | 0, 0 | 0 | Pass (B3; manual check) |
| B: Hgc at the centre | 0.0610 m | above 0.05 m | Pass (B4; manual check) |
| C: conservation, symmetry, centre | 0, 0, 0, 0.0610 m | Same as B | Pass (B2–B4; manual check) |
| C: stability line | 0.5184 s (same line as B) | Equal to the line of B | Pass (C1; manual check) |

- The surface depth in A is slightly below the weir-law solution while unconfined; the relative difference grows with
  time to −1.5×10⁻⁴ at 90 s (Figure 2 (c)). It is the first-order time error of the explicit step (dt = 0.05 s): solving
  the same equation with forward Euler (dt = 0.05 s) reproduces the relative difference at 10–90 s to 5 significant digits,
  and halving dt halves the difference (a computation not included in Run.sh). It is not judged.
- After A reaches the equilibrium there is no oscillation, and S_surf and S_grnd stay constant in the 14 digits shown.
  This is the effect of capping the inflow at the equalization amount (developer.md §46.4).
- The distributions of B and C (which differ only in the soil-layer lateral flow) are the same to the 4 decimals written,
  and S_surf differs by 1.2×10⁻¹¹ m at 120 s. Within 120 s the soil-layer lateral flow has only this much effect, so the
  point of C is item C1 (the conduit widths are not dragged along by the soil-layer share).
- The head at the centre of B is $`-1 + (0.0610 - 0.05)/0.01 \approx 0.10`$ m, nearly balancing the surface water level of
  0.1005 m (with Hgc written to 4 digits, the head has a range of ±0.005 m).
- The surface depth has undulations of 0.0934–0.1005 m at 120 s (Figure 3 (b)). The cause of these undulations has not
  been isolated (not judged).
- Compared at the same distance, the spreading from the centre is slightly larger along the diagonal (0.0241 m at
  5.66 m, against 0.021 m by linear interpolation of the axis values at 4 m and 6 m). The cause has not been isolated.
  Item B3 only confirms that there is no directional bias and does not judge whether the spreading is circular (isotropy).

## Limitations

- A has no lateral flow, so it only confirms the inlet laws, the pseudo slot, the equalization cap and the equilibrium.
  The magnitude of the lateral flow in the conduit layer (√ law, conductance density) is not compared with theory in B
  and C either.
- The symmetry in B3 is compared on the written distributions (4 decimals); symmetry in finer digits is not judged.
- The weir and orifice coefficients are empirical values; this case does not confirm the real capacity of inlets.
- Agreement after save → restart is not judged automatically (it is recorded in developer.md §46.4; a computation not
  included in Run.sh). The comparison of MPI runs of B and C with the serial run is not automatic either; the Logs are
  compared by the procedure in the comments of `Run_lat_MPI.sh`.
- Other cases that use the conduit layer: sewer overflow and water quality in [test/sewer_wq](../../sewer_wq/en/README.md),
  negative conduit bottoms and outfalls to the sea in [test/coastal_drain](../../coastal_drain/en/README.md), sinkholes of dissolution in
  [test/dissol](../../dissol/en/README.md). Field-scale examples are [examples/qanat](../../../examples/qanat/en/README.md) (collection by adits) and
  [examples/sewer_hybrid](../../../examples/sewer_hybrid/en/README.md) (urban sewers).

## How to run

```
make
./Run.sh            # A (about 1 s of CPU on one thread). Compare with the reference → Check_conduit.py A → stops S1, S2
./Run_MPI.sh 2      # MPI run of A (N ranks, default 2). Compared with the serial reference at ULP = 0
./Run_lat.sh        # B and C (about 5 s of CPU) → Check_conduit.py B and the equality of the stability lines
./Run_lat_MPI.sh 2  # MPI run of B and C (N ranks, default 2)
python3 Fig.py      # draw Figures 1–3 into figs/ (python3 Fig.py en draws the English versions into en/figs/)
```

A is compared with the reference (regression), and `Compare_ref.sh` and `Check_conduit.py A` decide pass or fail.
`Run.sh` judges S1 and S2 by the exit code and the message on the screen (`Run_MPI.sh` does not run them).
`Run_MPI.sh N` runs A with N ranks (2 by default), compares `result/Log.txt` with the serial reference under the same
condition (ULP = 0) and then judges `Check_conduit.py A`. B and C have no reference;
`Check_conduit.py B` and the comparison of the stability lines in `Run_lat.sh` decide. `Run_lat_MPI.sh N` runs B and C
with N ranks and makes the same judgement. The comparison with the serial run is not automatic; it follows the procedure
in the script's comments (keep a copy of the serial `result_lat/Log.txt` and compare it with diff after the MPI run).
`Run.sh` does not run B and C, so Figure 3 (`lateral.webp`) can be drawn after `./Run_lat.sh` (without those results `Fig.py`
says so and skips it). The CI on every push runs A serially and with MPI np = 2; the nightly CI runs A serially and
with MPI np = 1, 2 and 4. B and C are not run in CI.

| File | Contents |
|---|---|
| `param.txt` | Schematic experiment A |
| `param_lat.txt`, `param_latgw.txt` | Schematic experiments B and C |
| `param_stop_inlet.txt`, `param_stop_leak1.txt` | Settings that stop at start-up (S1, S2) |
| `data_conduit/inlet.txt` | Inlet density for B and C (0.05 per m² only in the central 3 × 3) |
| `Run.sh` | Regression of A, `Check_conduit.py A`, and the stops S1 and S2 |
| `Run_MPI.sh` | MPI regression of A and `Check_conduit.py A` |
| `Run_lat.sh`, `Run_lat_MPI.sh` | Runs of B and C, `Check_conduit.py B`, comparison of the stability lines |
| `Check_conduit.py` | Pass criteria (A1–A5, B1–B4) |
| `Fig.py` | Figures 1–3 |
| `reference/` | Reference `Log.txt` of A |
| `result/`, `result_lat/`, `result_latgw/` | Results of A, B and C (Log.txt, distributions of H, Hgc and others) |

## Related documents

- [Groundwater chapter](../../../docs/en/users_guide/gwflow.md#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit) — parameters of the conduit continuum layer (capacity, depth, storage coefficients, inlets, flux law, outfalls)
- [Groundwater models](../../../docs/en/users_guide/gwflow_models.md) §6 — piecewise head, √ law, inlet formulas, stability limit
- developer.md §46 (design, formulation, verification) and §98 (passage widths shared by groundwater layers and the diagonal share of the conduit layer) (in Japanese)
- [test/sewer_wq](../../sewer_wq/en/README.md), [test/coastal_drain](../../coastal_drain/en/README.md), [test/dissol](../../dissol/en/README.md)

## References

[^cunge64]: Cunge, J. A. and Wegner, M. (1964): Intégration numérique des équations d'écoulement de Barré de Saint-Venant par un schéma implicite de différences finies. *La Houille Blanche*, 1, 33–39. (Preissmann slot)
[^shoemaker08]: Shoemaker, W. B., Kuniansky, E. L., Birk, S., Bauer, S. and Swain, E. D. (2008): Documentation of a Conduit Flow Process (CFP) for MODFLOW-2005. *USGS Techniques and Methods*, 6-A24.
