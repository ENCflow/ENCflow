# test/wash — Raindrop and sheet erosion (f_wash): operation and conservation

> English mirror of test/wash/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks hillslope erosion (`f_wash = 1` in `&list_geomorph`). A water mound collapses in a closed basin under
uniform rain, and while the sediment detached by raindrop and sheet erosion is carried as suspended sediment
(`f_suspend`), the test checks that the total solids are conserved, that the bed and the soil layer move by the same
amount, and that erosion is active. The formulas are in [Sediment transport](../../../docs/en/users_guide/sediment.md)
§5.

The residual of the total solids is 0 (exact in floating point) and the co-update difference is 2.2e-14 m. The
suspended sediment in the far field, where there is no flow, matches the explicit recursion of raindrop erosion and
settling to machine precision (a comparison that is not part of the judgement).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, central-row section and the sediment exchange in a cell](figs/setup.webp)

**Figure 1** Setup. (a) Plan. A closed basin with walls on all sides; a water mound sits in the middle of still water
and uniform rain falls everywhere. (b) Section along the central row. A cosine mound 1 m high with a radius of 15 m sits
on still water 0.5 m deep. (c) Sediment exchange in one cell. Raindrop erosion $`E_r`$ and sheet erosion $`E_f`$ put
the sediment detached from the bed into the column $`h_s`$, and entrainment $`E_s`$ and settling $`D`$ of suspended
sediment exchange it between the bed and $`h_s`$.

| Item | Value |
|---|---|
| Domain, grid | 101 m × 101 m (101 × 101 cells, Δx = 1 m), flat (z₀ = 0), walls on all four sides |
| Initial state | still water 0.5 m + water mound (`wave_hump`; +1 m at the centre, radius 15 m) |
| Rain | 50 mm/h, uniform over the domain, from t = 0 |
| Roughness n | 0.03 |
| Soil layer | erodible layer sd₀ = 10 m, porosity λ = 0.4 |
| Hillslope erosion | `wash_kr = 0.01` (raindrop), `wash_kf = 1e-5 m/s` (sheet), `wash_tausc = 0.05` (default) |
| Suspended sediment | equilibrium formula 1 (`susp_esa = 1e-4`, τ*c = 0.05), d = 0.2 mm, β = 1, $`w_f`$ by the Rubey formula (0.02528 m/s) |
| morfac | 1 (update every step) |
| Run time | dt = 0.1 s, 8 s; judged on the final state |

The flow and suspended-sediment settings are those of configuration 1 of [test/suspend](../../suspend/en/README.md);
the differences are the rain and `f_wash`.

## Theory

**Detachment rate.** In wet cells ($`h > d_d`$) outside channels, raindrop erosion and sheet erosion detach sediment
from the bed.

```math
E = k_r\,P + k_f\,\max\!\left(\frac{\tau_*}{\tau_{*c}} - 1,\ 0\right)
```

$`E`$ is the detachment rate measured as solid volume (m/s), $`P`$ the rainfall intensity reaching the ground,
$`k_r`$ (`wash_kr`) the volume detached per unit rainfall, and $`k_f`$ (`wash_kf`) the coefficient of sheet erosion,
linear in the excess shear. It is ENCflow's simplification that rewrites USLE-type empirical rules with grid
quantities, and the coefficients are empirical values that need calibration (the defaults are the values of this case).

**Where the detached sediment goes.** The detached amount enters the suspended sediment of the water column, and the
same amount is taken from the bed and the soil layer. The suspended sediment is entrained, settles and is advected with
the same formulas as in [test/suspend](../../suspend/en/README.md).

```math
\Delta h_s = E\,\Delta t_w + w_f\left(C_{eq} - \beta C\right)\Delta t_w,
\qquad
\Delta z = \Delta s_d = -\frac{\texttt{morfac}}{1-\lambda}\,\Delta h_s
```

With `morfac = 1`, every term only moves solids between the bed and the water column, so the total solids of the closed
basin do not change.

```math
\sum h_s + (1-\lambda)\sum (z - z_0) = 0,
\qquad
(s_d - s_{d0}) - (z - z_0) = 0
```

**Far field without flow.** Where the flow of the mound does not reach (beyond about 34 m from the centre),
$`\tau_* = 0`$ and neither sheet erosion nor entrainment acts. Only raindrop erosion and settling remain, and the
suspended sediment follows

```math
\frac{dh_s}{dt} = k_r P - \frac{\beta\,w_f}{h}\,h_s
\quad\Longrightarrow\quad
h_s = k_r P\,\tau\left(1 - e^{-t/\tau}\right),
\qquad
\tau = \frac{h}{\beta\,w_f}
```

with $`\tau`$ ≈ 19.8 s. In each step the computation first applies settling (the exchange of suspended sediment) and
then adds the raindrop detachment, so the discrete solution is the explicit recursion
$`h_s^{n+1} = (1 - \beta w_f \Delta t/h^{n+1})\,h_s^n + k_r P\,\Delta t`$ ($`h^{n+1}`$ is the depth including the
rain of that step). The settling velocity $`w_f`$ is the Rubey formula[^rubey33].

| Symbol | Meaning | Unit |
|---|---|---|
| $`E`$ | detachment rate (solid volume) | m/s |
| $`P`$ | rainfall intensity reaching the ground (50 mm/h = 1.389e-5) | m/s |
| $`k_r`$, $`k_f`$ | raindrop-erosion coefficient (0.01) and sheet-erosion coefficient (1e-5) | —, m/s |
| $`\tau_*`$, $`\tau_{*c}`$ | dimensionless shear stress and its critical value (0.05) | — |
| $`h`$, $`h_s`$, $`C`$ | water depth, suspended-sediment column, concentration $`h_s/h`$ | m, m, — |
| $`w_f`$, $`\beta`$ | settling velocity (0.02528) and near-bed concentration coefficient (1) | m/s, — |
| $`C_{eq}`$ | equilibrium concentration of suspended sediment (formula 1) | — |
| $`z`$, $`s_d`$ | bed elevation and soil thickness (initial $`z_0`$, $`s_{d0}`$) | m |
| $`\lambda`$ | porosity (0.4) | — |
| $`\tau`$ | settling time constant | s |

## Pass criteria

`Run.sh` makes one run, and `../suspend/Check_suspend.py save` judges the final state (`save/state.dat`, double
precision) over all cells. There is no comparison with a reference. The inequalities are those of configurations 1 and 2
of [test/suspend](../../suspend/en/README.md).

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

(3) is a lower bound that catches a run in which erosion does not act. The comparison of the far-field suspended
sediment with the analytical solution and the recursion is only drawn by `Fig.py` and is not part of the judgement.

## Results

![Results: erosion depth, suspended sediment, means by distance from the centre, judged values](figs/wash.webp)

**Figure 2** After 8 s. (a) Erosion depth. (b) Suspended sediment $`h_s`$. The dotted circle is the edge of the
initial mound. (c) Means by distance $`r`$ from the centre (log scale). The dotted lines are the raindrop-only
continuous solution: the far-field $`h_s`$ and the erosion depth obtained by dividing it by $`1-\lambda`$. (d) Judged
values. Grey is the pass region; the residual of the total solids is 0 and is placed at the left edge.

| Check | Value | Limit | Verdict |
|---|---:|---:|---|
| (1) total solids $`\lvert \sum h_s + (1-\lambda)\sum(z - z_0) \rvert`$ | 0.0 | < 1e-9 m·cell | pass |
| (2) co-update $`\max \lvert (s_d - s_{d0}) - (z - z_0) \rvert`$ | 2.2e-14 m | < 1e-10 m | pass |
| (3) activity max $`h_s`$ | 2.42 mm | > 1e-7 m | pass |
| (3) activity max $`\lvert z - z_0 \rvert`$ | 5.59 mm | > 1e-6 m | pass |

- Erosion concentrates in the ring of the collapsing mound's flow and is deepest at a radius of about 10 m (at most
  5.59 mm). The peak of $`h_s`$ is at a radius of about 17 m: the eroded sediment is carried outward with the wave.
- The erosion is 4.9 times that of configuration 1 of [test/suspend](../../suspend/en/README.md) (entrainment only;
  at most 1.13 mm) under the same flow. Sheet erosion and entrainment are both proportional to the same
  $`\tau_*/\tau_{*c} - 1`$, and the ratio of the coefficients gives
  $`1 + k_f/(w_f\,\texttt{esa}) = 1 + 10^{-5}/(0.02528 \times 10^{-4})`$ = 4.96 times (a comparison of the logs of the
  two cases; a calculation not included in Run.sh).
- The far-field $`h_s`$ is 9.1576e-7 m and matches the explicit recursion with ratio − 1 = 2e-16. It is 0.21 % larger
  than the continuous solution 9.1386e-7 m because of the explicit time splitting, with the fraction settled per step
  $`\beta w_f \Delta t/h`$ ≈ 0.005. The far-field erosion depth 1.53e-3 mm is $`h_s/(1-\lambda)`$.
- The rain acts on all wet cells, so even the minimum of $`h_s`$ is positive (5.3e-7 m at the centre).

## Limitations

- The ground is flat, and erosion by flow over a slope (sheet flow) is not checked. Sheet erosion is driven here by the
  fast flow of the bore from the mound.
- The erosion depth itself is not compared with an analytical solution. The coefficients `wash_kr` and `wash_kf` are
  empirical and need calibration in real catchments.
- Channel cells (`fn_rw`) are excluded from hillslope erosion, but this case has no channel, and that distinction of
  the area of application is not checked.
- Outside channels, entrainment of suspended sediment $`E_s`$ and sheet erosion $`E_f`$ overlap conceptually. When
  both are used, manage them through calibration of the coefficients
  ([Sediment transport](../../../docs/en/users_guide/sediment.md) §5).
- Lateral spreading of the detachment depth `wet_lw` is checked in [test/wetlw](../../wetlw/en/README.md), and erosion
  of dry slopes without flowing water in [test/splash](../../splash/en/README.md).

## How to run

```
make
./Run.sh            # run → check (serial; a few seconds on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks, default 2); compares state.dat byte by byte with the serial result
python3 Fig.py      # draws Figures 1 and 2 into figs/ (python3 Fig.py en draws the English version into en/figs/)
```

`../suspend/Check_suspend.py` gives the verdict (there is no comparison with a reference). `Run.sh` copies `save/` to
`save_serial/`, and `Fig.py` reads `save_serial/`.
The nightly CI (rest-serial in `nightly.yml`) runs `Run.sh` (not `Run_MPI.sh`).
Hillslope erosion is a one-pass morphological process that does not read neighbours, and the state.dat of np = 1, 2, 4
was confirmed byte-identical to the serial result when it was implemented (developer.md §19.5).

| File | Contents |
|---|---|
| `param.txt` | parameters (rain 50 mm/h, `f_wash`, `f_suspend`) |
| `Run.sh`, `Run_MPI.sh` | run and check (MPI also compares bytes with the serial run) |
| `../suspend/Check_suspend.py` | checks (items (1)–(3); shared with test/suspend) |
| `Fig.py` | Figures 1 and 2 |
| `save/`, `save_serial/` | final state (`state.dat`) |
| `result/` | text outputs of H and Sd (0 and 8 s) and Log.txt |

## Related documents

- [Sediment transport](../../../docs/en/users_guide/sediment.md) §5 — formula of hillslope erosion and the width scale
  `wet_lw`
- [Sediment and Landform Change](../../../docs/en/users_guide/geomorph.md) — parameters `f_wash`, `wash_kr`, `wash_kf`
  and `wash_tausc`
- developer.md §19.5 (implementation and verification of hillslope erosion), §62 (default coefficients)
- [test/suspend](../../suspend/en/README.md), [test/wetlw](../../wetlw/en/README.md),
  [test/splash](../../splash/en/README.md)

## References

[^rubey33]: Rubey, W. W. (1933): Settling velocities of gravel, sand, and silt particles. *Am. J. Sci.*, 25, 325–338.
