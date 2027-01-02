# test/suspend — Conservation of suspended sediment, and the balance of entrainment and settling in a uniform channel

> English mirror of test/suspend/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks suspended sediment (`f_suspend = 1` in `&list_geomorph`). A water mound collapses in a closed basin,
and for the sand entrained from the bed the test checks the conservation of the total solids and the co-update of the
bed and the soil layer (configurations 1 and 2). In a uniform channel fed with clear water, it checks that the
concentration matches the value of the equilibrium-concentration formula and that the deficit from equilibrium
decreases downstream by the ratio of the discrete prediction (configurations 3 and 4). The formulas are in
[Sediment transport](../../../docs/en/users_guide/sediment.md) §4.

The residual of the total solids is 0 for both equilibrium formulas. In the
channel, the equilibrium concentration matches the formula built independently by the check script within 1.4e-6 and
1.5e-6 (limit 1e-5), and the decay rate of adaptation matches the discrete prediction with ratios 0.999985 and
0.999997 (1.2 % and 1.0 % faster than the continuous solution).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan and section of the closed basin, long profile and cross-section of the channel](figs/setup.webp)

**Figure 1** Setup. (a) The closed basin of configurations 1 and 2. Walls surround it, and a water mound sits in the
middle of still water. (b) Section along the central row. A cosine mound 1 m high with a radius of 15 m sits on still
water 0.5 m deep. (c) Long profile of the channel of configurations 3 and 4. Clear water enters at the north end and
leaves freely at the south end. The bars are the judged reaches; below 400 m the reach includes the drawdown toward
the outlet and is not judged. (d) Channel cross-section. Dry ground 2 m above the bed lies on both sides of the 1-cell
channel.

| Item | Configurations 1, 2 (bore in a closed basin) | Configurations 3, 4 (uniform channel) |
|---|---|---|
| Domain, grid | 101 m × 101 m (101 × 101 cells, Δx = 1 m) | 3 m × 1000 m (3 × 1000 cells, Δx = Δy = 1 m) |
| Terrain | flat (z₀ = 0) | the middle column is the channel, bed slope 0.002 (higher in the north); dry ground at bed +2 m on both sides (`make_eq.py`) |
| Boundaries | walls on all four sides | segment inflow Q = 0.469545 m³/s at the north end (clear water), free outflow on the south edge, walls elsewhere |
| Initial state | still water 0.5 m + water mound (`wave_hump`; +1 m at the centre, radius 15 m) | Manning uniform depth h_n = 0.5 m in the channel only |
| Roughness n | 0.03 | 0.03 |
| Soil layer | erodible layer sd₀ = 10 m, porosity λ = 0.4 | same |
| Sediment size | d = 0.2 mm, τ*c = 0.05 | same |
| Scalar transport | MUSCL (`f_scalar_scheme = 3`, default) | same |
| morfac | 1 (update every step) | 1e-8 (bed changes do not alter the flow; the exchange with the water column runs in hydraulic time) |
| Run time | dt = 0.1 s, 8 s; judged on the final state | dt = 0.2 s, 3600 s; output at 1200, 2400 and 3600 s |
| Time integration of the flow | default | four-stage recomputation, `f_adaptive_runge = 1` (keeps the bore at the start of the flow stable with this time step) |

| Configuration | File | Equilibrium formula `f_esform` | Settling velocity $`w_f`$ | β | Items judged |
|---|---|---|---|---|---|
| 1 | `param.txt` | 1: linear (`susp_esa = 1e-4`) | Rubey 0.02528 m/s | 1 | (1)–(3) |
| 2 | `param_ik.txt` | 2: Itakura–Kishi | Rubey 0.02528 m/s | 1 | (1)–(3) |
| 3 | `param_eq.txt` | 1: linear (`susp_esa = 1e-4`) | 0.02 m/s (given directly) | 1.5 | (0)–(2) |
| 4 | `param_eq_ik.txt` | 2: Itakura–Kishi | Rubey 0.02528 m/s | 1 | (0)–(2) |

## Theory

**Entrainment and settling.** The concentration $`C = h_s/h`$ is the solid volume per water volume. The column
$`h_s`$ is advected with the same edge discharges as the water, and the exchange with the bed is added cell by cell at
the morphological update.

```math
\Delta h_s = w_f\left(C_{eq} - \beta\,C\right)\Delta t_w,
\qquad
\Delta z = \Delta s_d = -\frac{\texttt{morfac}}{1-\lambda}\,\Delta h_s
```

The first term is entrainment $`E = w_f C_{eq}`$ and the second is settling $`D = w_f \beta C`$. The water column
advances in hydraulic time $`\Delta t_w`$ and the bed by `morfac` times that (the ledger separation of the MORFAC
method[^roelvink06]).

**Total solids and co-update.** With `morfac = 1` the exchange between the water column and the bed is exactly
antisymmetric, and advection in a closed basin keeps $`\sum h_s`$, so the total solids do not change beyond rounding.
The bed elevation $`z`$ and the soil depth $`s_d`$ move by the same amount.

```math
\sum h_s + (1-\lambda)\sum (z - z_0) = 0,
\qquad
(s_d - s_{d0}) - (z - z_0) = 0
```

**Equilibrium concentration.** It is computed from the dimensionless shear stress
$`\tau_* = n^2 \lvert\mathbf V_s\rvert^2/(s\,d\,(h\cos\theta)^{1/3})`$. With the default `f_gravity_correction = 2`, it is
evaluated with the speed along the slope $`\lvert\mathbf V_s\rvert^2 = V^2\,(1 + (\hat{\mathbf V}\cdot\nabla z)^2)`$ and the depth
normal to the ground $`h\cos\theta = h/\sqrt{1 + \lvert\nabla z\rvert^2}`$ (users guide sediment.md §1). In the channel the
slope along the flow and the steepest slope are the same $`S`$, so $`\tau_*`$ is $`(1 + S^2)^{7/6}`$ times the value from
the horizontal velocity and the vertical depth (1 + 4.7e-6 on the slope 0.002). Formula 1 is a simple formula for
calibration; its coefficient `susp_esa` is an empirical value with no value in the literature. Formula 2 is the
entrainment formula of Itakura and Kishi[^itakura80].

```math
C_{eq}^{(1)} = \texttt{esa}\left(\frac{\tau_*}{\tau_{*c}} - 1\right),
\qquad
C_{eq}^{(2)} = \frac{\max(q_{su}, 0)}{w_f},
\quad
q_{su} = K\left[\frac{\alpha_*}{s+1}\,\frac{s\,g\,d}{u_*}\,\Omega - w_f\right]
```

```math
\Omega = \frac{\tau_*}{B_*}\,\frac{e^{-a'^2}}{\sqrt{\pi}\,\mathrm{erfc}(a')} + \frac{\tau_*}{B_*\eta_0} - 1,
\qquad
a' = \frac{B_*}{\tau_*} - \frac{1}{\eta_0},
\qquad
u_* = \sqrt{\tau_*\,s\,g\,d}
```

$`K = 0.008`$, $`\alpha_* = 0.14`$, $`B_* = 0.143`$ and $`\eta_0 = 0.5`$ are the constants of the original formula.
With `susp_wf = 0` the settling velocity follows from the grain size by the Rubey formula[^rubey33].

```math
w_f = \left[\sqrt{\frac{2}{3} + \frac{36\nu^2}{s g d^3}} - \sqrt{\frac{36\nu^2}{s g d^3}}\right]\sqrt{s g d}
```

**Equilibrium and adaptation in a uniform channel (continuous solution).** In a steady, uniform flow with unit
discharge $`q = hV`$, the concentration at distance $`y`$ downstream of the clear-water inflow follows the equation
below and approaches the equilibrium concentration $`C_{eq}/\beta`$ over the distance $`L`$.

```math
q\,\frac{dC}{dy} = w_f\left(C_{eq} - \beta C\right)
\quad\Longrightarrow\quad
C = \frac{C_{eq}}{\beta}\left(1 - e^{-y/L}\right),
\qquad
L = \frac{q}{\beta\,w_f}
```

The decay rate of the deficit per cell is $`\lambda_c = \beta w_f \Delta y/q`$. With the values of this test,
$`L`$ = 15.7 m (configuration 3) and 18.6 m (configuration 4).

**Adaptation (discrete prediction).** When the deficit decreases downstream by a constant ratio $`\rho`$, the
gradient ratio of the van Leer limiter in MUSCL[^vanleer79] is constant at $`1/\rho`$, and the face value is a
linear weighting of the upwind and downwind values. The condition that one step of advection (first) and the explicit
exchange (second) keeps this distribution fixes $`\rho`$ (derivation in developer.md §19.11).

```math
(1-b)\left[1 + 2c\,\frac{1-\rho}{1+\rho}\right] = 1
\quad\Longrightarrow\quad
\rho = \frac{1-k}{1+k},
\qquad
k = \frac{b}{2c(1-b)},
\qquad
\lambda_d = -\ln\rho
```

$`b = w_f\beta\Delta t/h`$ is the fraction settled in one step (0.012, 0.0101), and $`c = q\Delta t/(h\Delta y)`$
is the Courant number (0.188). $`\lambda_d`$ exceeds $`\lambda_c`$ by about 1 % mainly because of the time
splitting of the explicit exchange (a factor of about $`1/(1-b)`$).

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$, $`V`$ | water depth and velocity | m, m/s |
| $`h_s`$, $`C`$ | suspended-sediment column and concentration $`h_s/h`$ | m, — |
| $`z`$, $`s_d`$ | bed elevation and soil depth (initial $`z_0`$, $`s_{d0}`$) | m |
| $`\lambda`$ | porosity (0.4) | — |
| $`w_f`$ | settling velocity | m/s |
| $`\beta`$ | near-bed concentration coefficient (`susp_beta`) | — |
| $`C_{eq}`$ | equilibrium concentration | — |
| $`\tau_*`$, $`\tau_{*c}`$ | dimensionless shear stress and its critical value (0.05) | — |
| $`s`$, $`d`$ | submerged specific gravity (1.65) and grain size (0.2 mm) | —, m |
| $`\nu`$ | kinematic viscosity (1e-6) | m²/s |
| $`q`$, $`L`$ | unit discharge (0.469545) and adaptation length | m²/s, m |
| $`\lambda_c`$, $`\lambda_d`$ | decay rate per cell (continuous, discrete) | — |
| $`\Delta t`$, $`\Delta y`$ | time step and grid spacing along the channel | s, m |

## Pass criteria

`Run.sh` runs the four configurations and judges each with `Check_suspend.py`. There is no comparison with a
reference.

**Configurations 1 and 2** (`Check_suspend.py save`). The final state (`save/state.dat`, double precision) is judged
over all cells.

```math
\text{(1)}\ \left|\sum h_s + (1-\lambda)\sum (z - z_0)\right| < 10^{-9}\ \mathrm{m\cdot cell},
\qquad
\text{(2)}\ \max\left|(s_d - s_{d0}) - (z - z_0)\right| < 10^{-10}\ \mathrm{m}
```

```math
\text{(3)}\ \max h_s > 10^{-7}\ \mathrm{m}
\quad\text{and}\quad
\max\left|z - z_0\right| > 10^{-6}\ \mathrm{m}
```

(3) is a lower bound that catches a run in which no sand is entrained. $`\min h_s`$ is printed for reference only
and is not judged.

**Configurations 3 and 4** (`Check_suspend.py eq`, `eq_ik`). The channel column is read at cells $`j`$ = 1–1000
(distance downstream in m). $`h`$ and $`h_s`$ come from `save_eq*/state.dat` at 3600 s, $`V`$ from `V9998.bil`,
and the steadiness check uses `Hs0002.bil` (2400 s) and `Hs0003.bil` (3600 s). $`V_n = Q/h_n`$ = 0.939090 m/s.

```math
\text{(0)}\ \max_{20 \le j \le 350}\left|\frac{h_j}{h_n} - 1\right| \le 10^{-5},
\quad
\max_{20 \le j \le 350}\left|\frac{V_j}{V_n} - 1\right| \le 10^{-5},
\quad
\max_{1 \le j \le 350}\left|\frac{h_{s,j}(2400)}{h_{s,j}(3600)} - 1\right| \le 10^{-5}
```

```math
\text{(1)}\ \max_{250 \le j \le 350}\left|\frac{h_{s,j}/h_j}{C_{eq}(\tau_{*j})/\beta} - 1\right| \le 10^{-5},
\qquad
\tau_{*j} = \frac{n^2 V_j^2\,(1 + S^2)}{s\,d\,\left(h_j/\sqrt{1 + S^2}\right)^{1/3}}
```

$`S`$ = 0.002 is the slope of the channel. The check script computes $`\tau_*`$, $`C_{eq}`$ and the Rubey $`w_f`$ by
building the formulas above independently (it does not use the src functions).

```math
\text{(2)}\ \left|\frac{\lambda}{\lambda_d} - 1\right| \le 10^{-3},
\quad
\lambda = \frac{1}{50}\ln\frac{h_{s,eq} - h_{s,10}}{h_{s,eq} - h_{s,60}},
\quad
\frac{\max_j r_j - \min_j r_j}{\lambda} \le 10^{-4}
```

$`h_{s,eq}`$ is the mean of $`h_s`$ over 250–350 m, $`r_j = \ln[(h_{s,eq} - h_{s,j})/(h_{s,eq} - h_{s,j+1})]`$
($`j`$ = 10–59) is the decay rate of each cell, and the $`h`$ in $`\lambda_d`$ is the mean over 10–60 m.

## Results

![Results: erosion depth and suspended sediment of configurations 1 and 2, judged values](figs/suspend.webp)

**Figure 2** Configurations 1 and 2 after 8 s. (a) Erosion depth of configuration 1. (b) Suspended sediment
$`h_s`$ of configuration 1. The dotted circle is the edge of the initial mound. (c) Erosion depth (solid) and
$`h_s`$ (dashed) along the central row. (d) Judged values. Grey is the pass region; a residual of the total solids
that is 0 is placed at the left edge.

| Configuration | (1) total solids | (2) co-update | (3) max $`h_s`$ | (3) max $`\lvert z - z_0 \rvert`$ | Verdict |
|---|---:|---:|---:|---:|---|
| 1 linear | 0.0 | 9.9e-15 m | 0.49 mm | 1.13 mm | pass |
| 2 Itakura–Kishi | 0.0 | 1.4e-14 m | 1.12 mm | 2.53 mm | pass |

- The flow of the collapsing mound (largest velocity 1.32 m/s) scours the bed. Erosion reaches a radius of about
  32 m, is deep in the ring of radius 5–15 m, and peaks at a radius of about 10 m.
- After 8 s almost all the eroded sand is suspended in the water column. $`\sum h_s`$ is 0.885 m³ (configuration 1)
  and 2.09 m³ (configuration 2), equal to $`-(1-\lambda)\sum(z - z_0)`$.
  - Deposition is at most 8e-11 m and 1.1e-8 m, negligible. The settling time $`h/(\beta w_f)`$ ≈ 20 s is longer
    than the run, so the sand has not yet settled at 8 s.
  - The peak of $`h_s`$ is at a radius of about 17 m, outside the eroded ring: the entrained sand is carried outward
    with the wave.
- With the same flow, the Itakura–Kishi formula gives 2.2 times the erosion depth and 2.4 times the suspended total.
  Both are empirical formulas that need calibration, and the difference between the formulas shows directly in the
  amounts.
- The minimum of $`h_s`$ is a tiny negative value, −5.4e-55 m and −3.0e-53 m (rounding in advection; a known
  behaviour in developer.md §19.3).

![Results: adaptation and equilibrium of configurations 3 and 4](figs/result_eq.webp)

**Figure 3** Configurations 3 and 4 at 3600 s. (a) Deficit from equilibrium $`1 - h_s/h_{s,eq}`$. The dashed lines are
the discrete prediction and the dotted lines the continuous solution, both drawn from the value at 10 m. (b) Decay
rate of each cell divided by the discrete prediction. The grey band is the limit of item (2) (applied to the mean over
10–60 m). (c) Deviation of the depth from uniform flow (solid) and of the concentration from equilibrium (dashed).
(d) Judged values divided by their limits.

| Configuration | (0) uniform h, V | (0) steady | (1) equilibrium | $`C_{eq}`$ | (2) decay rate / discrete prediction | decay rate / continuous solution | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| 3 linear | 2.8e-6, 2.8e-6 | 2.3e-7 | 1.4e-6 | 5.9606e-3 | 0.999985 | 1.0125 | pass |
| 4 Itakura–Kishi | 2.8e-6, 2.8e-6 | 1.9e-7 | 1.5e-6 | 1.4673e-2 | 0.999997 | 1.0105 | pass |

- The decay rates are 0.0646893 and 0.0544050 per cell and match the discrete predictions 0.0646902 and 0.0544051
  within 1.5e-5 and 3e-6. The spread of the rates of the cells is 4.5e-5 and 6.7e-6 of the mean.
- Near the inflow the rate is smaller, because the boundary face and the face with no further-upwind cell are
  first-order upwind (0.62 of the prediction at the first face). The judgement measures from 10 m.
- Further downstream the deficit becomes small (1.6e-3 of equilibrium at 100 m in configuration 3), and the slight
  difference between the mean over 250–350 m used as the equilibrium value and the local equilibrium affects the
  rate. The rate of configuration 3 falls 0.07 % below the prediction at 100 m and 0.23 % at 120 m (Figure 3 (b)),
  outside the judged reach (10–60 m).
- The equilibrium deviation (1.4e-6, 1.5e-6) is about one seventh of the limit 1e-5. The $`\tau_*`$ of the check includes
  the factor of shear along the slope $`(1 + S^2)^{7/6}`$; without it the deviation would be 4.5e-6 and 3.3e-6.
  - The remaining deviation is negative in every cell over 250–350 m, with means of −6e-7 and −8e-7. It is not
    explained by the rounding of the output velocity (float32; relative 1.2e-7 in $`\tau_*`$) or by unsteadiness (the
    $`h_s`$ at 2400 s and 3600 s differ by at most 2.3e-7), and its source has not been isolated.
  - The smallest margin among the items is the uniformity of the decay of the deficit in configuration 3 (4.5e-5;
    0.45 of the limit 1e-4) (Figure 3 (d)).
- The water surface drops toward the free outflow at the downstream end, and below 450 m the depth deviation exceeds
  1e-5. In the last cell the depth is −15 % and −16 % from uniform flow and the concentration −12 % and −7 % from
  equilibrium. The judgement stops at 350 m.

## Limitations

- The bore in the closed basin (configurations 1 and 2) checks operation and conservation; the erosion depth itself is
  not compared with an analytical solution. Settling hardly acts within 8 s, so this configuration does not check
  redeposition. The settling rate is checked by the adaptation of configurations 3 and 4.
- The channel test uses a 1-cell channel, one grain size and a constant flow. The coupling in which bed changes feed
  back on the flow (with a large `morfac`) is not checked.
- The coefficients of the equilibrium formulas need calibration. `susp_esa = 1e-4` of formula 1 is the value of this
  case and has no support in the literature.
- The sediment inflow boundary is checked in [test/sedinflow](../../sedinflow/en/README.md), hillslope erosion (wash
  load) in [test/wash](../../wash/en/README.md), the coupling with sorption in [test/kdpart](../../kdpart/en/README.md),
  and the conservation of bedload in [test/fluvial](../../fluvial/en/README.md).

## How to run

```
make
./Run.sh            # config. 1 → check → config. 2 → check → configs. 3, 4 → check (serial; about 2 min or less on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks, default 2); compares state.dat of configs. 1, 3, 4 byte by byte with the serial results
python3 Fig.py      # draws Figures 1–3 into figs/ (python3 Fig.py en draws the English version into en/figs/)
```

`Check_suspend.py` gives the verdict (there is no comparison with a reference). `Run.sh` writes configurations 1 and
2 both to `save/` and copies configuration 1 to `save_serial/`. `Run_MPI.sh` overwrites `save/` with the MPI result of
configuration 1, so run `Fig.py` right after `Run.sh`.
The nightly CI (rest-serial in `nightly.yml`) runs `Run.sh` (not `Run_MPI.sh`).

| File | Contents |
|---|---|
| `param.txt`, `param_ik.txt` | configurations 1 and 2 (closed basin; equilibrium formulas 1 and 2) |
| `param_eq.txt`, `param_eq_ik.txt` | configurations 3 and 4 (uniform channel) |
| `make_eq.py` | writes the terrain and initial depth of configurations 3 and 4 (`zinit_eq.txt`, `hinit_eq.txt`) |
| `Run.sh`, `Run_MPI.sh` | input generation, the four runs and the checks (MPI also compares bytes with the serial runs) |
| `Check_suspend.py` | checks (items (1)–(3) for configurations 1 and 2, items (0)–(2) for configurations 3 and 4) |
| `Fig.py` | Figures 1–3 |
| `save_serial/`, `save/` | final states of configurations 1 and 2 (`state.dat`) |
| `save_eq*/`, `result_eq*/` | final states of configurations 3 and 4, and bil files of H, Hs, V and Sd (1200, 2400 and 3600 s) |

## Related documents

- [Sediment transport](../../../docs/en/users_guide/sediment.md) §1 (dimensionless shear stress and the slope factor),
  §4 (exchange formula of suspended sediment, equilibrium formulas, Rubey formula, adaptation length)
- [Sediment and Landform Change](../../../docs/en/users_guide/geomorph.md) — parameters `f_suspend`, `f_esform` and `susp_*`
- [Advection schemes](../../../docs/en/users_guide/advection.md) §7 — MUSCL for scalar transport (`f_scalar_scheme`)
- developer.md §19.3 (implementation of suspended sediment, ledger separation of MORFAC), §19.11 (configurations 3 and
  4 and the derivation of the discrete prediction), §62 (default coefficients), §93 (shear along the slope)
- [test/uniflow](../../uniflow/en/README.md) (uniform flow in the same channel), [test/tracer](../../tracer/en/README.md)
  (numerical diffusion of scalar transport)

## References

[^itakura80]: Itakura, T. and Kishi, T. (1980): Open channel flow with suspended sediments. *J. Hydraul. Div. ASCE*, 106(HY8), 1325–1343. (implemented in the form of eqs. (3)–(5) of chapter 4 of the iRIC textbook "Practical river hydraulics")
[^rubey33]: Rubey, W. W. (1933): Settling velocities of gravel, sand, and silt particles. *Am. J. Sci.*, 25, 325–338.
[^roelvink06]: Roelvink, J. A. (2006): Coastal morphodynamic evolution techniques. *Coastal Eng.*, 53, 277–287. (MORFAC)
[^vanleer79]: van Leer, B. (1979): Towards the ultimate conservative difference scheme V. A second-order sequel to Godunov's method. *J. Comput. Phys.*, 32, 101–136. (MUSCL and the limiter)
