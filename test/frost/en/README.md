# test/frost — Linear reduction of infiltration by frozen ground (f_gwfrost) and its analytical solution

> English mirror of test/frost/README.md. The Japanese file is the master copy.

[日本語](../README.md)

With [infiltration suppression by frozen ground](../../../docs/en/users_guide/gwflow.md#infiltration-suppression-by-frozen-ground-f_gwfrost1-list_gwflow_frost)
(`f_gwfrost = 1`, `&list_gwflow_frost`), the freezing index FI grows linearly under a constant air temperature, and the
reduction factor $`F_f = 1 - FI/FI_{\mathrm{full}}`$ applied to the infiltration capacity falls from 1 to 0. This
analytical test checks that the water that has entered the subsurface matches the discrete analytical solution. The
formulas are in
[groundwater models explained](../../../docs/en/users_guide/gwflow_models.md#8-infiltration-suppression-by-frozen-ground-f_gwfrost--1)
§8.

The subsurface storage matches the discrete analytical solution to the 14 printed digits at every row of Log.txt
(0.0179975 m at 3600 s), the surface water decreases by the same amount, and the total water stays at 0.05 m. The
reduction-factor map is 1, 0.5 and 0 in every cell at 0, 1800 and 3600 s. The output of a run restarted from the save at
1800 s matches the straight run, including at the restart time. Log.txt must match the reference bit for bit;
`Check_frost.py` judges the comparison with the analytical solution.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, cross-section and computation chain of the flat closed domain](figs/setup.webp)

**Figure 1** Setup. (a) Plan. A flat closed domain of 21 × 21 cells; every cell has the same conditions.
(b) Cross-section. At first there is 0.05 m of water on the surface and the subsurface is empty. The water enters the
soil at the constant infiltration capacity $`K_s`$ times the reduction factor $`F_f`$ (the surface water layer is drawn
exaggerated). (c) Chain of the computation. Every step adds to the freezing index from the air temperature, computes
the reduction factor and applies it to the infiltration capacity.

| Item | Value |
|---|---|
| Domain | 42 m × 42 m, 21 × 21 cells (Δx = Δy = 2 m). Flat ground, walls on all four sides |
| Soil | 1 m thick, specific yield 0.2 (capacity 0.2 m) |
| Infiltration | Green-Ampt, `gw_ksv_mmh = 36` ($`K_s`$ = 1e-5 m/s), `gw_psif = 0` (degenerates to a constant infiltration capacity). No lateral flow |
| Initial state | Surface water $`h_0`$ = 0.05 m (uniform), subsurface storage 0, freezing index 0 |
| Air temperature | −8.64 ℃ (`temp0` of `&list_meteo`; constant and uniform) |
| Frozen ground | `fro_fifull = 0.36` ℃·day (fully frozen at t = 3600 s), `fro_fmin = 0` (impervious when fully frozen). The rest at defaults (threshold temperature 0 ℃, no snow insulation) |
| Time | dt = 0.5 s, 3600 s |
| Output | Log.txt every 300 s (the S columns at full precision; `f_disp_debug = 1`), the reduction factor Ff and the subsurface storage Hg (text, 4 decimals) every 1800 s |

The default of `fro_fifull` is 20 ℃·day (the basis is in
[explained](../../../docs/en/users_guide/gwflow_models.md#8-infiltration-suppression-by-frozen-ground-f_gwfrost--1) §8);
the 0.36 of this case is a value for the analytical test, chosen so that the ground freezes fully in one hour.

## Theory

**Freezing index and reduction factor.** While the air temperature $`T_a`$ is below the threshold $`T_f`$, the freezing
index accumulates at the rate $`T_f - T_a`$ (in ℃·day; without snow the insulation factor is 1). The increment per step
is constant, so the reduction factor of step $`k`$ falls linearly and reaches exactly 0 after $`N`$ = 7200 steps
(3600 s). The frozen-ground computation runs before infiltration, so the infiltration of step $`k`$ uses
$`F_{f,k}`$.

```math
\Delta FI = \frac{(T_f - T_a)\,\Delta t}{86400} = 5 \times 10^{-5}\ {}^\circ\mathrm{C\,day},
\qquad
F_{f,k} = \max\!\left( f_{\min},\ 1 - \frac{k\,\Delta FI}{FI_{\mathrm{full}}} \right) = 1 - \frac{k}{N},
\qquad
N = \frac{FI_{\mathrm{full}}}{\Delta FI} = 7200
```

**Discrete sum of the infiltration.** The infiltration capacity of Green-Ampt with `gw_psif = 0` is the constant
$`K_s`$, and $`K_s F_{f,k}`$ is the infiltration rate of each step. The total that can infiltrate (0.0179975 m) is less
than the initial water (0.05 m) and does not reach the soil capacity (0.2 m), so neither the surface water nor the soil
caps it. The subsurface storage at $`t_n = n\,\Delta t`$ is fixed exactly by the sum over the steps, and the total water
does not change in the closed domain.

```math
S_{\mathrm{grnd}}(t_n) = K_s\,\Delta t \sum_{k=1}^{n} \left( 1 - \frac{k}{N} \right)
= K_s\,\Delta t \left( n - \frac{n(n+1)}{2N} \right),
\qquad
S_{\mathrm{surf}} = h_0 - S_{\mathrm{grnd}},
\qquad
S_{\mathrm{total}} = h_0
```

At 3600 s ($`n = N`$), $`S_{\mathrm{grnd}} = K_s\,\Delta t\,(N - 1)/2`$ = 0.0179975 m. This is $`K_s\,\Delta t/2`$ = 2.5e-6 m
less than the 0.018 m of the continuous form $`K_s\,t\,(1 - t/2T)`$ ($`T`$ = 3600 s); the criteria use the discrete sum.
Without lateral flow, the subsurface storage map equals $`S_{\mathrm{grnd}}`$ in every cell, and the reduction-factor
map is 1, 0.5 and 0 at 0, 1800 and 3600 s.

The model is a minimal degree-day model that solves neither the soil temperature, the frost depth nor the unfrozen
water ([groundwater chapter](../../../docs/en/users_guide/gwflow.md#infiltration-suppression-by-frozen-ground-f_gwfrost1-list_gwflow_frost)).

| Symbol | Meaning | Unit |
|---|---|---|
| $`T_a`$, $`T_f`$ | Air temperature (−8.64 ℃), freeze–thaw threshold temperature (`fro_tf`, 0 ℃) | ℃ |
| $`FI`$, $`FI_{\mathrm{full}}`$ | Freezing index, freezing index at which the reduction factor reaches its minimum (`fro_fifull`, 0.36 ℃·day) | ℃·day |
| $`F_f`$, $`f_{\min}`$ | Reduction factor (the Ff map), its lower bound (`fro_fmin`, 0) | — |
| $`K_s`$ | Infiltration capacity (1e-5 m/s) | m/s |
| $`\Delta t`$, $`N`$ | Time step (0.5 s), number of steps to full freezing (7200) | s, — |
| $`h_0`$ | Initial surface water depth (0.05 m) | m |
| $`S_{\mathrm{surf}}`$, $`S_{\mathrm{grnd}}`$, $`S_{\mathrm{total}}`$ | Domain means of the surface water, the subsurface storage and the total water (columns 3–5 of Log.txt) | m |

## Pass criteria

**Regression.** Compare `result/Log.txt` with `reference/` by Compare_ref.sh; every number must match with ULP = 0
(identical to the last printed digit).

The criteria of `Check_frost.py` are as follows. It also checks that Log.txt reaches 3600 s.
$`S^{\mathrm{ex}}_{\mathrm{grnd}}`$ is the discrete sum above.

**1. Subsurface storage** (every row of Log.txt). The 0 s row is exactly 0, and the other rows satisfy:

```math
\max_{t > 0} \frac{\bigl| S_{\mathrm{grnd}}(t) - S^{\mathrm{ex}}_{\mathrm{grnd}}(t) \bigr|}{S^{\mathrm{ex}}_{\mathrm{grnd}}(t)} < 10^{-9}
```

**2. Surface water and total water** (every row of Log.txt).

```math
\max_{t} \bigl| S_{\mathrm{surf}}(t) - (h_0 - S^{\mathrm{ex}}_{\mathrm{grnd}}(t)) \bigr| < 10^{-13}\ \mathrm{m},
\qquad
\max_{t} \bigl| S_{\mathrm{total}}(t) - h_0 \bigr| < 10^{-13}\ \mathrm{m}
```

**3. Reduction-factor map** (`Ff0000–0002.txt` at 0, 1800 and 3600 s, 441 cells each). The tolerance is the rounding of
the 4 printed decimals (half a quantum, 5e-5) plus a margin of 1e-9.

```math
\max_{\mathrm{cells}} \Bigl| F_f - \Bigl( 1 - \frac{t/\Delta t}{N} \Bigr) \Bigr| \le 5 \times 10^{-5} + 10^{-9}
```

**4. Subsurface storage map** (`Hg0002.txt` at 3600 s, 441 cells).

```math
\max_{\mathrm{cells}} \bigl| h_g - S^{\mathrm{ex}}_{\mathrm{grnd}}(3600\ \mathrm{s}) \bigr| \le 5 \times 10^{-5} + 10^{-9}\ \mathrm{m}
```

**5. Snow insulation without the snow module stops the run at start-up** (developer.md §192; judged by `Run.sh`).
`param_stop_swe.txt` adds the snow-insulation water equivalent `fro_swe0 = 0.05` m to the setting above and gives no
snow module (`fn_snow`). The insulation reads the snow water equivalent, so without snow it would silently do nothing.
The run must end with a nonzero exit code and print the line
`ERROR: list_gwflow_frost: fro_swe0 > 0 requires the snow model` (`Run_MPI.sh` does not run it).

**6. A restart without groundwater stops the run at start-up** (developer.md §192; judged by `Run.sh`).
`param_rt1.txt` runs the setting above to 1800 s and saves the state to `save_rt/`. The save includes the
freezing-index file gwflow_frost.dat. `param_stop_nogw.txt` restarts from this save without `fn_gwflow`. Without the
groundwater computation the freezing index would be dropped unread and the subsurface storage would no longer be
updated, so the run stops at start-up. The run must end with a nonzero exit code and print a line that starts with
`ERROR: gwflow: gwflow_frost.dat exists in save_rt but fn_gwflow is not given at restart` (`Run_MPI.sh` does not run
it).

**7. A restart round trip matches the straight run** (developer.md §192.4; judged by `Run.sh`). `param_rt2.txt`
restarts from the save `save_rt/` of criterion 6 (1800 s) and runs to 3600 s (configuration R2). The freezing index is
read from gwflow_frost.dat, and the reduction factor is recomputed from it. `Check_frost.py restart` checks two things.

- The map outputs of R2 (Ff, Hg, H and Sd at the restart time 1800 s, at 3600 s and at the last time step 9998: 12
  files, including `Ff0000.txt` at the restart time) are byte-identical to the outputs of the straight run at the same
  times. The statistics of the run (9999) do not include the time before the restart, so they are not compared.
- The Log.txt rows agree at the same times. The row at the restart time compares only the storage columns 3–5 (the
  Courant-number and maximum-depth columns hold the maximum over the display interval in the straight run and the value
  at that time in the first row after the restart); the later rows compare every column.

Without the recomputation, Ff at the restart time would be 1.0000, computed from the initial freezing index `fro_fi0`
(the correct value is 0.5000), and this criterion finds it. Infiltration uses the reduction factor after the freezing
index has been accumulated in each step, so Log.txt matches even with this error (`Run_MPI.sh` does not run it).

## Results

![Results: storage time series and analytical solution, reduction factor and criterion values](figs/frost.webp)

**Figure 2** Results. (a) Surface water, subsurface storage and total water of Log.txt (dots) and the discrete
analytical solution (lines). (b) Reduction factor. The line is $`1 - FI/FI_{\mathrm{full}}`$, and the dots are the Ff
map (the minimum and maximum over all 441 cells coincide). (c) Criterion values and tolerances (log axis; items with the
value 0 sit at the left edge).

| Criterion | Computed | Analytical | Value | Tolerance |
|---|---|---|---|---|
| Regression (Log.txt) | Identical | — | — | ULP = 0 |
| 1 Subsurface storage (3600 s) | 0.01799750000000 m | 0.0179975 m | 1.2e-12 (maximum over all rows; at 300 s) | < 1e-9 |
| 2 Surface water (3600 s) | 0.03200250000000 m | 0.0320025 m | 3.3e-15 m (maximum over all rows) | < 1e-13 m |
| 2 Total water | 0.05000000000000 m at every row | 0.05 m | 0 | < 1e-13 m |
| 3 Reduction factor (0, 1800, 3600 s) | 1.0000, 0.5000, 0.0000 (every cell) | 1, 0.5, 0 | 0 | 5e-5 |
| 4 Subsurface storage map (3600 s) | 0.0180 m (every cell) | 0.0179975 m | 2.5e-6 m | 5e-5 m |
| 5 Snow insulation without the snow module | Exit code 1 and the expected message | — | Stops | — |
| 6 Restart without groundwater | Exit code 1 and the expected message | — | Stops | — |
| 7 Restart round trip | 12 files byte-identical (Ff at the restart time is 0.5000), 7 rows of Log.txt agree | — | Identical | Byte identity |

- Every criterion passes. At all 13 rows the subsurface storage of Log.txt equals the discrete analytical solution
  rounded to 14 decimals. The value 1.2e-12 is this rounding seen as a relative deviation (the 300 s row).
- The continuous form $`K_s t (1 - t/2T)`$ differs by up to 2.5e-6 m (relative 1.4e-4 at 3600 s), so the criteria use the
  discrete sum. The dependence on the time step is part of the analytical solution itself.
- The subsurface storage map is written with 4 decimals (0.0180 m), so criterion 4 cannot tell the discrete from the
  continuous solution (2.5e-6 m). Criterion 1 checks this difference with all digits of Log.txt.

## Limitations

- Only freezing from a freezing index of 0 at a constant temperature, with a lower bound of 0 for the reduction factor,
  and a restart round trip at 1800 s are checked. Thawing (`fro_ct`), a lower bound `fro_fmin` > 0, the upper bound
  `fro_fimax`, snow insulation (`fro_swe0`), the initial freezing index (`fro_fi0`) and the temperature lapse rate are
  not exercised. developer.md §16.4 has examples where thawing (initially 0.36 ℃·day, +8.64 ℃, `fro_ct` = 0.5) gives
  Ff 0.25 at 1800 s and 0.5 at 3600 s, and snow insulation (snow water equivalent 0.1 m, `fro_swe0` = 0.1 m) gives
  $`1 - e^{-1}`$ = 0.6321 at 3600 s (not run by Run.sh).
- The map outputs of criterion 7 are text with 4 decimals, so their byte identity is identity at the printed digits.
  Identity at all digits is checked on the storage columns of Log.txt.
- The only vertical model is Green-Ampt (constant capacity); how the factor applies to the bucket model's infiltration
  is not exercised.
- The model is a minimal degree-day model and solves neither the soil temperature, the frost depth nor the unfrozen
  water. In a real catchment `fro_fifull` is fitted to runoff observations
  ([groundwater chapter](../../../docs/en/users_guide/gwflow.md#infiltration-suppression-by-frozen-ground-f_gwfrost1-list_gwflow_frost)).

## How to run

```bash
make
./Run.sh          # about 6 seconds on 1 thread
./Run_MPI.sh 2    # 2 ranks (ULP = 0 against the serial reference), then Check_frost.py
python3 Fig.py    # figures (figs/). python3 Fig.py en draws the English figures (en/figs/)
```

`Run.sh` compares Log.txt with the reference (regression), then compares with the analytical solution by
`Check_frost.py`, checks the stops of criteria 5 and 6, and finally checks the restart round trip of criterion 7 by
`Check_frost.py restart`. It stops at the first failure. CI runs the serial (`Run.sh`) and np = 2 (`Run_MPI.sh 2`) on every push,
and np = 1, 2, 4 and a `-fcheck=all` build (bit identity between serial and np = 2) every night.

| File | Contents |
|---|---|
| `Run.sh` | Regression (Log.txt, ULP = 0), `Check_frost.py`, the stops of criteria 5 and 6, and the restart round trip of criterion 7 |
| `Run_MPI.sh` | Runs with MPI and compares with the serial reference (ULP = 0), then `Check_frost.py` |
| `Check_frost.py` | Criteria 1–4 (reads Log.txt, `Ff0000–0002.txt` and `Hg0002.txt`). With `restart`, criterion 7 (compares `result/` with `result_rt2/`) |
| `Fig.py` | Figures 1 and 2 (reads the result files and computes the analytical and criterion values with the same formulas as `Check_frost.py`) |
| `param.txt` | Settings |
| `param_stop_swe.txt` | Setting that stops at start-up (criterion 5) |
| `param_rt1.txt` | Save for criteria 6 and 7 (runs to 1800 s and writes `save_rt/`) |
| `param_stop_nogw.txt` | Setting that stops at start-up (criterion 6; restarts from `save_rt/` without `fn_gwflow`) |
| `param_rt2.txt` | Restart round trip (criterion 7; restarts from `save_rt/`, runs to 3600 s and writes `result_rt2/`) |
| `reference/` | Log.txt (the regression reference) |

## Related documents

- [Groundwater chapter: infiltration suppression by frozen ground](../../../docs/en/users_guide/gwflow.md#infiltration-suppression-by-frozen-ground-f_gwfrost1-list_gwflow_frost),
  [Green-Ampt](../../../docs/en/users_guide/gwflow.md#green-ampt-f_gwvertical2-list_gwflow_greenampt)
- [Groundwater models explained](../../../docs/en/users_guide/gwflow_models.md#8-infiltration-suppression-by-frozen-ground-f_gwfrost--1)
  §8 (formulas of the freezing index and the reduction factor, and the basis of the defaults)
- developer.md §16.4 (model, state and verification of frozen ground), developer.md §64.2 (the default of `fro_fifull`)
