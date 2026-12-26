# test/suspbeta — Settling coefficient from the vertical concentration profile, pickup formulas, and grain roughness (f_suspbeta, f_esform = 3 and 4, sed_rn)

> English mirror of test/suspbeta/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks four settings of `&list_geomorph` for suspended sediment: the one that takes the settling
coefficient β (the ratio of the concentration at the bed to the depth-mean concentration) from the vertical concentration
profile that the strength of the flow sets (`f_suspbeta = 1`), the van Rijn pickup function with damping in strong flows
(`f_esform = 3`), the one that takes the equilibrium concentration from a transport formula for rivers (`f_esform = 4`), and
the one that evaluates the shear stress that moves the sand with the roughness of the grains (`sed_rn`). In uniform-flow channels, the suspended sediment is compared with the equilibrium
concentration of the formulas and with the predicted rate of approach to it. A closed box checks the conservation of
solids, and a pool with uniform roughness checks that `sed_rn` gives the same result as the constant ratio `fluv_taufac`.
The formulas are in §3 and §4 of the [sediment-transport explanation](../../../docs/en/users_guide/sediment.md).

The equilibrium concentration agrees with the formula within a relative 5.1e-6 at all 27 points (9 configurations ×
3 channels), and the decay rate of the adaptation agrees with the discretised prediction within 3.7e-4. β covers 1.003 to
73, and the pickup function is evaluated both with and without the damping. The river formula also reproduces the numbers of the
example printed in its source to the printed digits. The residual of the total solid in the closed box is 1.7e-18 m·cell, and the `sed_rn` and `fluv_taufac` runs of each pair
differ by at most 7.2e-16 m. This verifies that the formulas are built into the model correctly; it does not compare the
formulas themselves with measured concentration profiles (see Limitations).

**Contents**

- [Set-up](#set-up)
- [Theory](#theory)
- [Criteria](#criteria)
- [Results](#results)
- [Limitations](#limitations)
- [Running](#running)
- [Related documents](#related-documents)

## Set-up

![Layout: cross-section and long profile of the three channels, vertical concentration profiles, plan of the pool](figs/setup.svg)

**Figure 1** Layout. (a) Cross-section of the one-cell-wide channels A, B and C; the dry ground between them only separates
the flows. (b) Long profile and the judged sections. (c) Vertical concentration profiles. The circles are the ratio β of the
concentration at the bed to the depth mean; the weaker the flow and the heavier the sand (the larger $`a`$), the more the
sand gathers near the bed. (d) Plan of the pool in which `sed_rn` and `fluv_taufac` are compared. A mound of water
collapses in front of the northern and western banks, washes the bank foot and flows out to the east.

| Item | Channels (bp, lo, hi, rn, mix, vr, vm, rv, rvm) | Closed box (cons) | Pool (pairs pool and pmix) |
|---|---|---|---|
| Domain, grid | 7 m × 260 m (7 × 260 cells, 1 m) | 101 m × 101 m (101 × 101 cells, 1 m) | 41 m × 41 m (41 × 41 cells, 1 m) |
| Terrain | three channels with a slope of 0.002 and dry ground between them (+2 m) | flat | flat floor; the 6 northern rows and 6 western columns are a bank, +1.2 m |
| Initial state | uniform depth: A 0.1 m, B 0.05 m, C 0.1 m | still water 0.5 m and a mound of water 1 m high | still water 0.4 m and a mound of water 0.6 m high |
| Roughness n | A 0.030, B 0.020, C 0.015 | 0.03 | 0.025 (uniform) |
| Boundaries | uniform-flow discharge $`q`$ = 0.03212, 0.01517, 0.06423 m²/s from the north, free outflow to the south | walls on all sides | free outflow to the east, walls elsewhere |
| Sediment | suspended, 0.2 mm, simple formula (`f_esform = 1`, `susp_esa` = 1e-4, $`\tau_{*c}`$ = 0.05); vr and vm: 0.1 mm, van Rijn pickup function (`f_esform = 3`, $`\tau_{*c}`$ = 0.095); rv and rvm: 0.2 mm, river transport formula (`f_esform = 4`); the bed is held still with `morfac` = 1e-8 | suspended, 0.2 mm, Itakura–Kishi (`f_esform = 2`), settling velocity from Rubey's formula | bed load (Ashida–Michiue). pool: 1 mm with bank erosion, abrasion of the bedrock and the cap at upward steps; pmix: mixed sizes 0.3, 1, 4 mm |
| Time | dt = 0.3 s, 1350 s (rv and rvm 1800 s) | dt = 0.1 s, 8 s | dt = 0.05 s, 20 s |

Each channel configuration takes one of the three ranges of the β formula or a combination of the settings.

| Configuration | $`w_f`$ (m/s) | $`c_k`$ | $`a`$ (A, C / B) | β (A, C / B) | `sed_rn` | Suspended sediment of the inflow | Items judged |
|---|---:|---:|---|---|---|---|---|
| bp | 0.005 | 0.2 (default) | 1.412 / 1.996 | 1.867 / 2.310 | — | clear water | 0, 1, 2 |
| lo | 0.02 | 200 | 0.0056 / 0.0080 | 1.003 / 1.004 | — | clear water | 0, 1 |
| hi | 0.002 | 0.0022 | 51.3 / 72.6 | 51.3 / 72.6 | — | clear water | 0, 1 |
| rn | 0.005 | 0.2 | as bp | as bp | 0.018 | equilibrium concentration (`inflow_cs_eq = 1`) | 0, 1, 3 |
| mix | 0.005 | 0.2 | as bp | as bp | 0.018 | clear water | 0, 1 |
| vr | 0.005 | 0.2 | as bp | as bp | 0.018 | equilibrium concentration (`inflow_cs_eq = 1`) | 0, 1, 3 |
| vm | 0.005 | 0.2 | as bp | as bp | 0.018 | clear water | 0, 1 |
| rv | 0.005 | 0.2 | as bp | as bp | — | equilibrium concentration (`inflow_cs_eq = 1`) | 0, 1, 3 |
| rvm | 0.005 | 0.2 | as bp | as bp | 0.018 (not used) | clear water | 0, 1 |

The values of $`c_k`$ in lo and hi serve to reach the ranges in which the computation of β switches to the series
($`a`$ < 0.01) and to the asymptote ($`a`$ > 40); they have no physical meaning. mix is a run with mixed grain sizes (0.2 mm
and 2 mm, fractions 0.4 and 0.6 in the exchange layer), in which size class 1 is suspended. The roughness of channel C,
n = 0.015, is below `sed_rn`; it checks that n is kept there even when a grain roughness is given.

vr and vm replace the pickup by the van Rijn pickup function. The dimensionless shear stress on the grains is 0.436 (A), 0.491
(B) and 1.212 (C), so there are channels in which the damping $`f_D`$ is 1 (A and B) and one in which it is below 1 (C). vr
takes the default 3.3e-4 of the coefficient $`\alpha`$ (left out of the parameters) and the equilibrium feed, vm a given
coefficient, 1.65e-4, and mixed grain sizes (0.1 mm and 2 mm, fractions 0.4 and 0.6).

rv and rvm take the equilibrium concentration from a transport formula for rivers. The velocity is 1.32 (A), 1.39 (B) and 2.64
(C) times the critical velocity. rv takes the default 0.012 of the coefficient $`\alpha`$ (left out of the parameters) and the
equilibrium feed, rvm a given coefficient, 0.008, and mixed grain sizes (0.2 mm and 2 mm, fractions 0.4 and 0.6). The formula does
not use the shear stress, so `sed_rn`, given in rvm, does not change the result.

## Theory

**Settling coefficient.** The settling to the bed, $`D = w_f\,c_b`$, is set by the concentration at the bed $`c_b`$, not by
the depth-mean concentration $`C = h_s/h`$. When the vertical diffusivity $`k_z = c_k\,\kappa_K\,u_*\,h`$ is uniform over the
depth, the equilibrium profile is the exponential $`c = c_b\,e^{-a z/h}`$ (eqs. (8) and (9) of Fujii et al.[^fujii09];
$`c_k`$ = 0.2), and its depth mean gives (eq. (10) of the same paper)

```math
\beta = \frac{c_b}{C} = \frac{a}{1 - e^{-a}},
\qquad
a = \frac{w_f\,h}{k_z} = \frac{w_f}{c_k\,\kappa_K\,u_*},
\qquad
u_* = \frac{\sqrt{g}\,n\,V}{h^{1/6}}
```

It approaches 1 for $`a \to 0`$ and $`a`$ for $`a \to \infty`$ (Figure 1 (c)). $`u_*`$ is evaluated with the flow roughness n.

**Grain roughness.** With `sed_rn` = $`n_s`$, the shear stress on the sand is evaluated with $`\min(n, n_s)`$. The $`\min`$
is an original safeguard that keeps the friction on the grains from exceeding the total resistance of the flow.

```math
\tau_{*s} = \frac{\min(n, n_s)^2\,V^2}{s\,d\,h^{1/3}}\,(1 + S^2)^{7/6},
\qquad
C_{eq} = \texttt{susp\_esa}\left(\frac{\tau_{*s}}{\tau_{*c}} - 1\right)F
```

$`(1 + S^2)^{7/6}`$ is the factor of the shear along the slope (`f_gravity_correction = 2`, the default); it is not applied
to $`u_*`$ in β. $`F`$ is the fraction of size class 1 for mixed grain sizes: 0.4 in mix, vm and rvm and 1 elsewhere.

**Pickup function.** In vr and vm, $`C_{eq}`$ is the pickup $`E`$ of eq. (5) of van Rijn et al. (2019)[^vanrijn19] divided
by the settling velocity.

```math
C_{eq} = \frac{E}{\rho_s w_f}\,F,
\qquad
\frac{E}{\rho_s} = \alpha\,\sqrt{s g d}\;D_*^{0.3}\,f_D\left(\frac{\tau_{*s}}{\tau_{*c}} - 1\right)^{1.5},
\qquad
D_* = d\left(\frac{s g}{\nu^2}\right)^{1/3},
\qquad
f_D = \min\left(1,\ \frac{1}{\tau_{*s}}\right)
```

With $`d`$ = 0.1 mm, $`D_*`$ = 2.53. $`\tau_{*c}`$ = 0.095 corresponds to $`0.24/D_*`$ of the Shields curve.

**River transport formula.** In rv and rvm, the depth-mean concentration at equilibrium $`C_e`$ comes from the suspended load
$`q_s`$ (volume of solids per unit width) of the simplified formula of van Rijn[^vanrijnsimple], for a flow without waves. The
critical velocity $`U_{cr}`$ is the one for sand up to 0.5 mm.

```math
C_e = \frac{q_s}{U h},
\qquad
q_s = \alpha\,U d\,M^{2.4} D_*^{-0.6},
\qquad
M = \frac{U - U_{cr}}{\sqrt{s g d}},
\qquad
U_{cr} = 0.19\,d^{0.1} \log_{10}\frac{2h}{d}
```

$`C_e`$ is a depth-mean concentration, so the pickup is set to $`w_f\,\beta\,C_e`$, which balances at $`C = C_e F`$ whatever the
value of β ($`C_{eq} = \beta\,C_e F`$). $`U`$ is the velocity multiplied by the square root of the factor of the shear along the
slope.

**Equilibrium and adaptation.** The exchange $`\Delta h_s = w_f(C_{eq} - \beta C)\Delta t`$ balances at
$`C = C_{eq}/\beta`$. From the discretised exchange and advection of one step (the form used in
[test/suspend](../../suspend/en/README.md) with β(u*) inserted), the deficit that starts at the clear-water inflow
is multiplied per cell by

```math
\rho = \frac{1 - k}{1 + k},
\qquad
k = \frac{b}{2\,c_q\,(1 - b)},
\qquad
b = \frac{w_f\,\beta\,\Delta t}{h},
\quad
c_q = \frac{q\,\Delta t}{h\,\Delta y}
```

(the continuous solution is $`e^{-w_f \beta \Delta y/q}`$).

**Equivalence.** With a uniform n, $`\tau_{*s} = (n_s/n)^2\,\tau_*`$, so for bed load `sed_rn` = $`n_s`$ and
`fluv_taufac` = $`(n_s/n)^2`$ are the same computation. The pairs of the pool use $`n_s`$ = 0.012 and
0.2304 = (0.012/0.025)².

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$, $`V`$, $`q`$ | depth, velocity, discharge per unit width | m, m/s, m²/s |
| $`h_s`$, $`C`$, $`c`$, $`c_b`$ | suspended sediment per unit area; concentration: depth mean, at height $`z`$, at the bed | m, —, —, — |
| $`w_f`$, $`u_*`$, $`k_z`$ | settling velocity, friction velocity, vertical diffusivity | m/s, m/s, m²/s |
| $`c_k`$, $`\kappa_K`$ | coefficient of the vertical diffusivity (`susp_ck`), von Kármán constant (0.4) | — |
| $`a`$, $`\beta`$ | exponent of the concentration profile, settling coefficient | — |
| $`n`$, $`n_s`$ | flow roughness, grain roughness (`sed_rn`) | s/m^(1/3) |
| $`\tau_{*s}`$, $`C_{eq}`$, $`F`$ | dimensionless shear stress on the grains, value of the equilibrium formula, fraction of size class 1 | — |
| $`E`$, $`\rho_s`$, $`\alpha`$ | pickup, density of the sand, coefficient of the pickup function or of the transport formula (`susp_esa`) | kg/(m²s), kg/m³, — |
| $`D_*`$, $`f_D`$, $`\nu`$ | dimensionless grain size, damping in strong flows, kinematic viscosity of water (10⁻⁶) | —, —, m²/s |
| $`C_e`$, $`q_s`$, $`U`$, $`U_{cr}`$ | in the river transport formula: depth-mean concentration at equilibrium, suspended load, depth-mean velocity, critical velocity | —, m²/s, m/s, m/s |
| $`S`$, $`\Delta y`$, $`\Delta t`$, $`\lambda`$ | bed slope (0.002), grid spacing (1 m), time step, porosity (0.4) | —, m, s, — |

## Criteria

`Check_suspbeta.py` examines the following from `save_<configuration>/state.dat` (depth, suspended sediment and bed in
double precision) and the velocity in `result_<configuration>/` (single precision). The formulas are evaluated with the
computed depth and velocity.

**0. Uniform and steady** (the 9 channel configurations, 10–120 m). $`h_n`$ is the uniform depth. rv and rvm are sensitive to the
velocity, so they run longer and are compared at 1200 s and 1800 s.

```math
\max\left|\frac{h}{h_n} - 1\right| \le 10^{-5},
\qquad
\max\left|\frac{h_s(900\ \mathrm{s})}{h_s(1350\ \mathrm{s})} - 1\right| \le 10^{-4}
```

**1. Equilibrium concentration** (9 configurations × 3 channels, 90–120 m; for rv and rvm 90–110 m, where the drawdown at the outlet
does not reach).

```math
\max\left|\frac{C\,\beta}{C_{eq}} - 1\right| \le 10^{-5}
```

**2. Rate of adaptation** (the 3 channels of bp; 10–20 m for A and B, 10–50 m for C). The mean decay rate over the section is
compared with the discretised prediction $`-\ln\rho`$.

```math
\left|\frac{\ln\left[(C_{eq}/\beta - C)_{j_1}/(C_{eq}/\beta - C)_{j_2}\right]}{(j_2 - j_1)\,(-\ln\rho)} - 1\right| \le 10^{-3}
```

**3. Equilibrium feed** (the 3 channels of rn, vr and rv, 2–120 m). The ratio of item 1 is within $`10^{-4}`$ right from the inlet.

**4. Conservation** (cons). The suspended sediment and the bed change are 0 at the start. The test also confirms that
sediment was entrained ($`\max h_s > 10^{-7}`$ m).

```math
\left|\sum h_s + (1-\lambda)\sum \Delta z\right| < 10^{-9}\ \mathrm{m \cdot cell},
\qquad
\max\left|\Delta s_d - \Delta z\right| < 10^{-10}\ \mathrm{m}
```

**5. Equivalence** (the pairs pool and pmix). The largest difference of the depth, the bed elevation and the soil-layer
thickness is at most $`10^{-12}`$ m. The test also confirms that the bed moved (floor $`> 10^{-4}`$ m; for pool also the bank
$`> 10^{-3}`$ m and the lowering of the bedrock $`> 10^{-6}`$ m).

**6. Example printed in the source**. The river transport formula programmed in the checker is evaluated for the row without waves of
Table 2 of its source (depth 5 m, velocity 1 m/s, grain size 0.25 mm). The critical velocity and the suspended load must agree with the
printed values within half of the last digit (0.005). This check finds errors made in copying the formula.

`Run.sh` also confirms that settings that cannot be combined stop at the start with a message that gives the reason
(`f_suspbeta = 1` with `susp_beta` ≠ 1, `f_suspbeta = 1` without suspended sediment, `sed_rn` with `fluv_taufac` ≠ 1 or
`f_taupart`, a negative `sed_rn`, a number of `f_esform` that does not exist, `f_esform` 3 or 4 with a negative `susp_esa`).
There is no comparison with a reference.

## Results

![Results: β from the equilibrium concentration, adaptation, judged values and limits, bed change in the pool](figs/result.svg)

**Figure 2** (a) β derived from the equilibrium concentration (27 points) and the formula. (b) Concentration from the inlet:
circles are the computation and lines the discretised prediction (drawn through the first value of the judged section). rn,
with the equilibrium feed, stays at 1 from the inlet. (c) Judged values and limits. (d) Bed change of the pool pairs along
the row through the centre of the mound of water.

| Item | Result (A, B, C) | Verdict |
|---|---|---|
| 0. Deviation from uniform flow; difference between the last two outputs (largest of the 9 configurations) | 4.4e-6; 3.5e-5 | pass |
| 1. Equilibrium concentration, bp | 2.8e-6, 4.6e-8, 1.6e-6 | pass |
| 1. Equilibrium concentration, lo | 1.2e-6, 3.6e-8, 3.5e-8 | pass |
| 1. Equilibrium concentration, hi | 3.5e-7, 5.1e-8, 5.1e-8 | pass |
| 1. Equilibrium concentration, rn | 3.2e-6, 4.8e-8, 4.3e-8 | pass |
| 1. Equilibrium concentration, mix | 3.2e-6, 4.8e-8, 1.6e-6 | pass |
| 1. Equilibrium concentration, vr | 4.5e-6, 6.6e-8, 2.9e-8 | pass |
| 1. Equilibrium concentration, vm | 4.5e-6, 6.7e-8, 1.6e-6 | pass |
| 1. Equilibrium concentration, rv | 5.1e-6, 1.3e-7, 6.2e-8 | pass |
| 1. Equilibrium concentration, rvm | 5.1e-6, 1.3e-7, 1.6e-6 | pass |
| 2. Rate of adaptation over the discretised prediction (bp) | 0.99971, 0.99964, 1.00010 | pass |
| 3. Equilibrium feed, rn | 4.0e-6, 2.1e-6, 4.1e-6 | pass |
| 3. Equilibrium feed, vr | 5.9e-6, 3.1e-6, 2.4e-6 | pass |
| 3. Equilibrium feed, rv | 1.5e-5, 7.2e-6, 7.2e-6 | pass |
| 4. Residual of the total solid; co-update difference (cons) | −1.7e-18 m·cell; 9.8e-15 m ($`\max h_s`$ = 1.7e-5 m) | pass |
| 5. Difference of the pool pair; largest change of the floor, bank and bedrock | 7.2e-16 m; 14 mm, 15 mm, 0.016 mm | pass |
| 5. Difference of the pmix pair; largest change of the floor | 2.2e-16 m; 0.34 mm | pass |
| 6. Printed example: critical velocity; suspended load ($`\alpha`$ = 0.012, 0.008) | 0.3815 m/s (printed 0.38); 0.618, 0.412 kg/s/m (printed 0.62, 0.41) | pass |

- In uniform flow $`u_* = \sqrt{g h S}`$, so A and C, which have the same depth, have the same $`a`$ and β although their
  roughness differs by a factor of 2. This confirms that β is built correctly from the flow roughness and the velocity.
- The rate of adaptation of bp is 0.301 (A), 0.868 (B) and 0.150 (C) per cell. It is 3–14 % larger than the continuous
  solution ($`w_f\beta\Delta y/q`$ = 0.291, 0.761, 0.145) because of the discretisation with 1 m cells and 0.3 s steps,
  which the discretised prediction includes.
- Measured from right behind the inlet (upstream of 10 m), the rate of adaptation is smaller than the prediction, because
  the gradient limiter of the MUSCL advection of the suspended sediment acts near the inlet (the first points of B and A
  in Figure 2 (b)).
- With `sed_rn` = 0.018, the dimensionless shear stress on the grains falls from 0.606 to 0.218 in A and from 0.303 to 0.245
  in B; C, with n = 0.015, stays at 0.606.
- The equilibrium concentration of the river transport formula grows with the excess over the critical velocity to the power of 2.4.
  In channel A, where the velocity is 1.3 times the critical one, a difference of 1 % in the velocity becomes about 10 % in the
  concentration. This is why the differences of rv and rvm are slightly larger than those of the other configurations.

## Limitations

- This verifies that the formulas are built into the model correctly. It does not examine whether the exponential profile
  and $`c_k`$ = 0.2 fit the concentration profiles of real tsunamis or rivers, or whether the transport from the grain
  roughness or the values of the pickup function and the river transport formula fit measurements. A comparison with a flume experiment of a tsunami is in
  the example [tsunami_dune](../../../examples/tsunami_dune/en/README.md).
- The formula of β assumes the equilibrium profile at once. The delay with which the profile approaches equilibrium when
  the flow weakens quickly is not represented.
- The values of $`c_k`$ in lo and hi only serve to reach the branches of the computation.
- The exchange is updated explicitly, and it swings around the equilibrium when the fraction settled in one update,
  $`b = w_f\beta\Delta t/h`$, exceeds 1. The largest value in this test is 0.87 (B of hi); values above 1 are not examined.
- For mixed grain sizes only size class 1 is suspended. The selection of size classes in combination with debris flow
  (`f_debris`) and the use of `sed_rn` with the wave-driven bed load (`f_wfsed`) are not exercised by this test.
- The equivalence is judged for a uniform roughness only. `sed_rn` with a roughness that varies in space is checked channel
  by channel in the suspended-sediment configurations rn and mix.

## Running

```
make
./Run.sh            # serial (14 runs; about 1 minute on 4 cores)
./Run_MPI.sh 2      # MPI (N ranks, default 2)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (python3 Fig.py en draws the English version into en/figs/)
```

`Check_suspbeta.py` judges the result (it needs numpy). `Run.sh` runs as many configurations at the same time as there are
cores, one thread each, and copies the final state to `save_<configuration>_serial/`. `Run_MPI.sh` also compares
`state.dat` of the MPI runs with those copies byte by byte.

| File | Content |
|---|---|
| `make_init.py` | terrain, depth and roughness of the channels and the pool; shares the dimensions with `Check_suspbeta.py` and `Fig.py` |
| `param_bp.txt` and 13 others | parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | generation of the input, the 14 runs, the judgement, and the settings that must stop |
| `Check_suspbeta.py` | judgement (items 0–6) |
| `Fig.py` | Figures 1 and 2 |

## Related documents

- [Sediment-transport explanation](../../../docs/en/users_guide/sediment.md) §3 ([grain roughness](../../../docs/en/users_guide/sediment.md#grain-roughness-sed_rn)) and
  §4 ([pickup in fast flows](../../../docs/en/users_guide/sediment.md#pickup-in-fast-flows-f_esform--3),
  [river transport formula](../../../docs/en/users_guide/sediment.md#river-transport-formula-f_esform--4),
  [settling coefficient and the vertical concentration profile](../../../docs/en/users_guide/sediment.md#settling-coefficient-and-the-vertical-concentration-profile-f_suspbeta))
- [Sediment and landform change](../../../docs/en/users_guide/geomorph.md) — parameters `f_esform`, `susp_esa`, `f_suspbeta`,
  `susp_ck`, `sed_rn`
- developer.md §212 (the settling coefficient, the grain roughness and this test), §214 (the pickup function) and §254 (the river
  transport formula; all in Japanese)
- [test/suspend](../../suspend/en/README.md) (equilibrium and adaptation of suspended sediment with a constant coefficient),
  [test/secsusp](../../secsusp/en/README.md) (the secondary-flow transport that uses the same concentration profile),
  [test/taupart](../../taupart/en/README.md) (the other partitions of the resistance)

## References

[^fujii09]: Fujii, N., Ikeno, M., Sakakiyama, T., Matsuyama, M., Takao, M. and Mukohara, T. (2009): Hydraulic experiment on flow and topography change in harbor due to tsunami and its numerical simulation. *J. JSCE, Ser. B2 (Coastal Eng.)*, 65(1), 291–295 (in Japanese). doi:10.2208/kaigan.65.291 (Eq. (8) is the exponential profile, eq. (9) is $`k_z = \kappa u_* (h + \eta) c_k`$ with $`c_k`$ = 0.2 following Fujii et al. 1998, and eq. (10) is the near-bed concentration. The printed eq. (10) lacks $`k_z`$ in the denominator; by dimensions it reads $`a/(1 - e^{-a})\,\bar C`$)
[^vanrijn19]: van Rijn, L. C., Bisschop, R. and van Rhee, C. (2019): Modified sediment pick-up function. *J. Hydraul. Eng.*, 145(1), 06018017. doi:[10.1061/(ASCE)HY.1943-7900.0001549](https://doi.org/10.1061/%28ASCE%29HY.1943-7900.0001549) (Eq. (5); with $`f_D`$ = 1 it is the formula of van Rijn 1984)
[^vanrijnsimple]: van Rijn, L. C.: Simple general formulae for sand transport in rivers, estuaries and coastal waters. <https://www.leovanrijn-sediment.com/papers/Formulaesandtransport.pdf> (eq. (3.5) for the critical velocity, eq. (6.3a) for the suspended load, and the example in Table 2; the original paper is van Rijn 2007, *J. Hydraul. Eng.*, 133(6), 668–689)
