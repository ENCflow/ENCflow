# test/evapdry — Reduction of evapotranspiration by the dryness of the soil (evap_hglim)

> English mirror of test/evapdry/README.md. The Japanese file is the master copy.

[日本語](../README.md)

When `evap_hglim` ($`h_{lim}`$) of [evapotranspiration](../../../docs/en/users_guide/forcing.md#evapotranspiration-list_evap)
is given, the evapotranspiration taken from groundwater is reduced to the fraction $`h_g/h_{lim}`$ while the subsurface
storage $`h_g`$ is smaller than $`h_{lim}`$. This check lets one hour of rain soak into a flat closed domain, compares how the
subsurface storage decreases after the rain with the analytical solution, and confirms that the water balance and the
water-quality ledger close and that the rain's substance does not stay on the dry surface. It also confirms that, after
a restart from a saved state without the groundwater computation (`fn_gwflow`), evapotranspiration does not draw from the
restored subsurface storage. The equations are in §3 of the
[rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md).

In all 3 configurations the subsurface storage after the rain (from 1.5 h on) matches the analytical solution to at most
2.6e−13 relative to the 1.5-h value (the last printed digit of the Log), within the tolerance 1e−9. The relative residual of
the water balance is at most 1.6e−8 and that of the water-quality ledger 0, within the tolerance 1e−6. The rain's substance
goes into the subsurface together with the water and does not stay on the dry surface. In the restart without the
groundwater computation, a warning appears at start-up, the subsurface storage keeps its value at the restart time, and the
evapotranspiration is 0.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, where the water goes in one cell, water stress coefficient](figs/setup.webp)

**Figure 1** Setup. (a) Plan. A flat closed domain in which every cell is in the same state (there is neither surface nor
subsurface flow). (b) Where the water goes in one cell. All rain soaks into the subsurface storage $`h_g`$ through the bucket
infiltration, and evapotranspiration is taken from $`h_g`$ at the rate $`E K_s(h_g)`$. The dashed lines are $`h_{lim}`$ of
configurations a and b. (c) Water stress coefficient $`K_s`$. The dots are the storage $`H_1`$ at the start of the check
(1.5 h); configurations a and c start at $`K_s = 1`$, configuration b at 0.50.

| Item | Value |
|---|---|
| Domain | 100 m × 100 m (10 × 10 cells, Δx = Δy = 10 m) |
| Topography | Flat (ground elevation 1 m). Closed walls on all 4 sides |
| Rain | Uniform. 50 mm/h over 0–60 min, lowered linearly to 0 at 61 min (`prtype = 1`, `dt_prupdate` = 1 min). Carries a tracer at 1 mg/L (`wq_rain_conc`) |
| Subsurface | Bucket (`f_gwvertical = 1`). Infiltration capacity 200 mm/h, storage capacity 0.1 m. No lateral flow |
| Evapotranspiration | Constant potential evapotranspiration $`E`$ = 48 mm/day (2 mm/h; `f_evmodel = 1`). `evap_hglim` per configuration |
| Roughness | n = 0.05 |
| Time step | Δt = 10 s |
| Duration | 30 hours. Log.txt, evap.csv and wq.csv every 30 min, maps (H, C) every 6 hours |
| Output | Log.txt (S_surf, S_grnd and S_total with all digits through `f_disp_debug = 1`), evap.csv, wq.csv |

| Configuration | Input | evap_hglim | Decrease after the rain | Criteria judged |
|---|---|---|---|---|
| a | `param.txt` | 0.02 m | Linear while $`h_g > h_{lim}`$, then exponential decay with a time constant of 10 hours | 1–5 |
| b | `param_b.txt` | 0.1 m | Exponential decay with a time constant of 50 hours from the start | 2, 3 |
| c | `param_c.txt` | None | Linear at the rate $`E`$ until it runs out at 0 | 2, 3 |
| N1 → N2 | `param_nogw1.txt` → `param_nogw2.txt` | 0.02 m | N1 runs configuration a without water quality to 1.5 h and saves the state. N2 runs from this save to 3 h without `fn_gwflow` | 6 |

## Theory

**Reduction by the dryness of the soil.** Evapotranspiration is taken from the canopy storage → surface water → storages such
as ponds → groundwater, in this order, up to the water present (developer.md §27). When `evap_hglim` is given, the demand on
the groundwater stage is multiplied by the water stress coefficient $`K_s`$. This is the water stress coefficient of FAO-56[^allen98]
with the remaining available water read as $`h_g`$ and $`(1-p)\,TAW`$ as $`h_{lim}`$, the same linear form as the soil-moisture
reduction of HBV[^bergstrom95] (developer.md §27.2).

```math
E_g = K_s\,E,
\qquad
K_s = \min\left(1,\ \frac{h_g}{h_{lim}}\right)
```

**Exact solution within a step.** After the rain there is no surface water (the infiltration capacity of 200 mm/h exceeds the
rain of 50 mm/h) and no flow, so $`h_g`$ of each cell follows the ordinary differential equation below. ENCflow solves it
exactly within a step, holding the demand rate $`E`$ constant (`hg_draw` in `m_evap`). Composing exact solution maps is still
exact, so the numerical solution matches the analytical solution to rounding regardless of the time step.

```math
\frac{dh_g}{dt} = -E\,\min\left(1,\ \frac{h_g}{h_{lim}}\right)
```

From the storage $`H_1`$ at time $`T_1`$ = 1.5 h, the solution after the elapsed time $`\tau`$ is as follows (`expected` in
`Check_evapdry.py`).

```math
h_g(\tau) =
\begin{cases}
\max\left(H_1 - E\tau,\ 0\right) & (\text{no}\ h_{lim})\\
H_1 - E\tau & (H_1 > h_{lim},\ \tau \le t_{lin})\\
h_{lim}\exp\left(-E\,(\tau - t_{lin})/h_{lim}\right) & (H_1 > h_{lim},\ \tau > t_{lin})\\
H_1\exp\left(-E\tau/h_{lim}\right) & (H_1 \le h_{lim})
\end{cases}
\qquad
t_{lin} = \frac{H_1 - h_{lim}}{E}
```

The time constant $`h_{lim}/E`$ is 10 hours for configuration a and 50 hours for configuration b. Configuration a reaches
$`h_{lim}`$ after $`t_{lin}`$ = 14.05 hours (at 15.55 h), and configuration c reaches 0 after 23.85 hours (at 25.35 h).

**During the rain.** Evapotranspiration also acts during the rain and is reduced while $`h_g < h_{lim}`$, so $`H_1`$ differs by
configuration (the stronger the reduction, the more remains). The check starts the analytical solution from $`H_1`$ after the
rain. In configuration c, without reduction, the subsurface storage is the rain that has fallen, $`P_{held}(t)`$, minus
$`Et`$.

**Water balance and ledger.** The domain is closed, so the final total water (S_total) plus the total evapotranspiration equals
the total rain. The rain concentration is 1 mg/L (= 1 g/m³), so the rain mass in_rain_g [g] in the water-quality ledger equals
the rain volume [m³], and the total rain is obtained by dividing it by the area. Evaporation leaves the substance behind, so
in the ledger the mass put in equals the sum of the masses present at the surface, in the subsurface and elsewhere. Like the
rainwater, the rain's substance enters the surface before infiltration, and the infiltration of the same step carries it at the
same fraction as the surface water
([water-quality models §4](../../../docs/en/users_guide/wq_models.md#4-infiltration-and-transport-through-groundwater)). In
this configuration the surface water soaks in completely even during the rain and stays at 0 (the infiltration capacity of
200 mm/h is larger than the rain of 50 mm/h), so the surface mass $`M_s`$ is also 0.

```math
S_{\mathrm{total}}(T) + \frac{V_{\mathrm{ev}}(T)}{A} = \frac{M_{\mathrm{rain}}(T)}{c_{\mathrm{rain}}\,A},
\qquad
M_{\mathrm{rain}}(t) = \sum M(t),
\qquad
M_s(t) = 0
```

**Restart without the groundwater computation.** The subsurface storage $`h_g`$ is part of the saved state, so it is restored
even when the restart gives no `fn_gwflow`. Without the groundwater computation $`h_g`$ is not updated and is not counted in
the water ledger (S_grnd in Log.txt), so evapotranspiration skips the groundwater stage (developer.md §192). With a dry
surface, evapotranspiration then draws from nowhere.

The total rain is 50.694 mm. It is 0.694 mm more than the 50 mm of 50 mm/h over 60 min because the intensity is evaluated
every `dt_prupdate` (1 min) at the end time of the updating step and held (developer.md §82.2).

| Symbol | Meaning | Unit |
|---|---|---|
| $`h_g`$ | Subsurface storage (column-equivalent depth; S_grnd in Log.txt is its domain mean) | m |
| $`h_{lim}`$ | Subsurface storage at which the reduction starts (evap_hglim) | m |
| $`E`$ | Potential evapotranspiration (evap0 = 48 mm/day) | m/s |
| $`E_g`$, $`K_s`$ | Evapotranspiration taken from groundwater, water stress coefficient | m/s, — |
| $`T_1`$, $`H_1`$ | Start of the check (1.5 h), S_grnd at that time | h, m |
| $`\tau`$, $`t_{lin}`$ | Time elapsed since $`T_1`$, time to reach $`h_{lim}`$ | s |
| $`P_{held}`$ | Cumulative rain fallen at the held intensity | m |
| $`S_{\mathrm{total}}`$, $`S_{\mathrm{surf}}`$ | Sum of the surface and subsurface storage, surface storage (domain means; Log.txt) | m |
| $`V_{\mathrm{ev}}`$ | Cumulative evapotranspiration (ev_total_m3 in evap.csv) | m³ |
| $`V_{\mathrm{ev,gw}}`$ | Cumulative evapotranspiration drawn from groundwater (ev_gw_m3 in evap.csv) | m³ |
| $`M_{\mathrm{rain}}`$, $`c_{\mathrm{rain}}`$ | Mass put in by the rain (in_rain_g in wq.csv), rain concentration (1 g/m³) | g, g/m³ |
| $`\sum M`$ | Sum of the present masses at the surface, in the subsurface, in the surface pool, in dams/lakes and in ponds (mass_surface_g, mass_gw_g, mass_pool_g, mass_dam_g, mass_rs_g in wq.csv) | g |
| $`M_s`$ | Surface mass (mass_surface_g in wq.csv) | g |
| $`A`$ | Total area of the valid cells (10 000 m²) | m² |
| $`T`$ | Duration (30 hours) | h |

## Pass criteria

`Run.sh` judges items 1–5 for configuration a, items 2 and 3 for configurations b and c, and item 6 for configurations
N1 → N2, and stops (exit code 1) if any is not met.

**1. Agreement with the reference** (configuration a; `../Scripts/Run_case.sh`, `Compare_ref.sh`). The numbers in
`result/Log.txt` and `result/evap.csv` are compared with the numbers at the same positions in `reference/`. $`a`$ is the
computed value, $`b`$ the reference value and $`q`$ the last printed digit of that number. Every numeric token (with a trailing
% and the CSV separator comma removed) must satisfy one of the following.

```math
\lvert a - b\rvert \le \mathrm{RTOL}\cdot\max(\lvert a\rvert, \lvert b\rvert)
\quad\text{or}\quad
\mathrm{round}\!\left(\frac{\lvert a - b\rvert}{q}\right) \le \mathrm{ULP},
\qquad
\mathrm{RTOL} = 0,\quad \mathrm{ULP} = 0
```

Non-numeric tokens must match as strings, and the numbers of rows and tokens must also match. If `param.txt` differs from
`reference/param.txt`, the comparison stops as impossible.

**2. Agreement with the analytical solution** (configurations a, b, c; `Check_evapdry.py decay`). Starting from the 1.5-h row of
Log.txt, the 57 rows from 2 to 30 hours are compared. The surface storage at the start must be 0.

```math
\max_{t > T_1}\frac{\lvert S_{\mathrm{grnd}}(t) - h_g(t - T_1)\rvert}{H_1} \le 10^{-9},
\qquad
S_{\mathrm{surf}}(T_1) = 0
```

**3. Closure of the water balance** (configurations a, b, c; `Check_evapdry.py evbal`). Compared with the values at 30 hours.
The tolerance is the precision of the CSV print (8 significant digits).

```math
\frac{\left\lvert S_{\mathrm{total}}(T) + V_{\mathrm{ev}}(T)/A - M_{\mathrm{rain}}(T)/(c_{\mathrm{rain}}A)\right\rvert}{M_{\mathrm{rain}}(T)/(c_{\mathrm{rain}}A)} \le 10^{-6}
```

**4. Closure of the water-quality ledger** (configuration a; `Check_evapdry.py ledger`). Compared with the maximum over all rows
of wq.csv with $`M_{\mathrm{rain}} > 0`$.

```math
\max_{t}\frac{\left\lvert M_{\mathrm{rain}}(t) - \sum M(t)\right\rvert}{M_{\mathrm{rain}}(t)} \le 10^{-6}
```

**5. The rain's substance does not stay on the surface** (configuration a; `Check_evapdry.py surface`). Compared with the
maximum over all rows of wq.csv with $`M_{\mathrm{rain}} > 0`$. As a premise, it also confirms that $`S_{\mathrm{surf}}`$ in
Log.txt is 0 in every row.

```math
\max_{t}\frac{M_s(t)}{M_{\mathrm{rain}}(t)} \le 10^{-6}
```

**6. A restart without the groundwater computation does not draw from the subsurface storage** (configuration N2; `Run.sh` and
`Check_evapdry.py nogw`; developer.md §192). `Run.sh` confirms that the screen shows the line `WARNING: gwflow: the restored
state holds groundwater storage (max hg = … m) but fn_gwflow is not given; it stays unchanged and is left out of the water
balance`. `Check_evapdry.py nogw` confirms that the evapotranspiration in evap.csv is 0 at every row, and that every map of
the subsurface storage (`Hg*.bil`) is byte-identical to `Hg0000.bil` at the restart time $`T_1`$ and holds positive values.

```math
\max_{t}\,\max\bigl(\lvert V_{\mathrm{ev,gw}}(t)\rvert,\ \lvert V_{\mathrm{ev}}(t)\rvert\bigr) = 0,
\qquad
h_g(t) = h_g(T_1)\ \ (\text{every cell, every output time}),
\qquad
\max_{\mathrm{cells}} h_g(T_1) > 0
```

## Results

![Results: subsurface storage and the analytical solution, deviation from the analytical solution, relative residuals of the water balance and the ledger, rain mass left on the surface](figs/result.webp)

**Figure 2** (a) Subsurface storage S_grnd (Log.txt, every 30 min). Dots are the computation, dashed lines the analytical
solution started from the 1.5-h value $`H_1`$, the blue dotted line $`h_{lim}`$ of configuration a (the 100 mm of configuration b
is outside the plot), and the yellow range the rain. (b) Quantity of item 2. The deviation from the analytical solution divided
by $`H_1`$; the grey band is the tolerance (≤ 1e−9), the dotted line the last printed digit of the Log (1e−14 m) divided by
$`H_1`$, and ▼ marks rows with zero deviation. (c) Quantities of items 3–5. The relative residuals of the water balance (at
30 hours) and of the water-quality ledger (maximum over all rows), and the rain mass left on the surface (maximum over all rows);
the grey band is the tolerance (≤ 1e−6).

| Configuration | $`h_{lim}`$ | $`H_1`$ (m) | S_grnd at 30 h (m) | Analytical (m) | Item 2 | Total evapotranspiration (mm) | Item 3 | Item 4 | Item 5 |
|---|---|---|---|---|---|---|---|---|---|
| a | 0.02 m | 0.048097110151 | 0.004714240310 | 0.004714240310 | 2.57e−13 | 45.980 | 6.11e−9 | 0 | 0 |
| b | 0.1 m | 0.049697000110 | 0.028104917789 | 0.028104917789 | 1.00e−13 | 22.590 | 1.56e−8 | — | — |
| c | None | 0.047694444444 | 0 | 0 | 2.10e−13 | 50.694 | 0 | — | — |

Item 1: Log.txt and evap.csv of configuration a are byte-identical to the reference.

Item 6: configuration N2 warns at start-up (maximum restored subsurface storage 0.048097 m), the evapotranspiration in
evap.csv is 0 at every row, and the 3 Hg maps at 1.5 h, 3 h and the end are byte-identical. Drawing the evapotranspiration
from the subsurface storage would remove 30 m³ (3 mm) outside the ledger in 1.5 h and lower Hg from 0.048097 m to
0.045097 m at every cell. Item 6 detects this error.

- In all 3 configurations the deviation over the 57 rows is at most 2.6e−13, at most 1.2e−14 m in absolute terms (the last
  printed digit of the Log). There is a margin of more than 3 orders of magnitude to the tolerance 1e−9.
- Configuration a falls below $`h_{lim}`$ at 15.55 h and switches to exponential decay from there. Configuration c reaches 0 at
  25.35 h and stays at 0 afterwards (it does not go negative).
- The total evapotranspiration over 30 hours is a 45.980 mm, b 22.590 mm and c 50.694 mm (all of the rain); the stronger the
  reduction, the more water stays in the subsurface.
- The storage at the end of the rain (1 h) is a 48.403 mm, b 49.502 mm and c 48.000 mm. Configuration c follows
  $`P_{held} - Et`$: 50 − 2 = 48 mm, and 50.694 − 3 = 47.694 mm at 1.5 h. Configuration b increases by 0.195 mm between 1 and
  1.5 h. The rain in these 0.5 h is the 0.694 mm until 61 min, and the net evapotranspiration 0.694 − 0.195 = 0.499 mm
  matches $`E K_s \times 0.5`$ h ≈ 0.50 mm reduced by $`K_s`$ ≈ 0.5.
- The surface substance mass_surface_g is 0 in every row, and all of the rain's substance, 506.94444 g, is in the subsurface
  (to_gw_g = mass_gw_g = in_rain_g). If the rain's substance were put in after infiltration, the substance of each step would
  stay on the surface until the infiltration of the next step, so one step's worth (1.3888889 g with rain at 50 mm/h; 0.27 %
  of the rain's total substance) would be on the surface during the rain, and that of the last rain step would stay on the dry
  surface until the end. The ledger closes as a sum, so item 4 would pass, and item 5 catches it (developer.md §30.13).
- Item 3 is the balance at a single time, 30 hours, and takes the total rain from the water-quality ledger.

## Limitations

- The reduction acts only on the groundwater stage. Evaporation from the canopy, the surface water and pond surfaces is not
  reduced (there is no surface water in this check).
- $`h_g`$ is the storage of the whole layer 1 and has no vertical distribution. Root depth, soil water retention, a state with
  only the top layer wet, and the difference between bare-soil evaporation and transpiration cannot be represented, so
  $`h_{lim}`$ is a value to be calibrated against observations such as dry-season discharge
  ([rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md) §3).
- Only the constant potential evapotranspiration (`f_evmodel = 1`) and the bucket subsurface are used. Other modes of potential
  evapotranspiration, `evap_kc`, groundwater with Green-Ampt or lateral flow, and cells with a building porosity are not
  included.
- Only the time step of 10 s is run. Independence from the time step is a property of the equations and is not run with other
  steps.
- The storage during the rain is not judged (the agreement of configuration c with $`P_{held} - Et`$ is not part of the pass
  criteria either).
- Configurations b and c are not compared with a reference. `Run_MPI.sh` runs only configuration a.
- Item 6 looks only at the layer-1 storage with a dry surface. That a restart stops when saved files of groundwater models
  (layer 2, conduit, frozen ground) remain is confirmed by criterion 6 of [test/frost](../../frost/en/README.md) with the
  frozen-ground file.

## How to run

```
make
./Run.sh            # serial (5 runs; about 2 seconds of elapsed time)
./Run_MPI.sh 2      # MPI (configuration a only; N ranks, default 2)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English: python3 Fig.py en, into en/figs/)
```

Log.txt and evap.csv of configuration a are compared with the reference. `Run.sh` judges pass or fail by items 1–6.
`Run_MPI.sh N` runs only configuration a with N ranks (default 2), compares Log.txt and evap.csv with the serial reference
under the same conditions (ULP = 0) and judges items 2–5. Fig.py reads the results of `Run.sh` and computes the analytical
solution and the deviation with the functions of `Check_evapdry.py`.
The nightly CI (rest-ref in `nightly.yml`) runs `Run.sh` and `Run_MPI.sh 2`.

| File | Contents |
|---|---|
| `param.txt`, `param_b.txt`, `param_c.txt` | Configurations a, b, c (evap_hglim = 0.02 m, 0.1 m, none) |
| `param_nogw1.txt`, `param_nogw2.txt` | Configurations N1 and N2 (item 6; N1 saves to `save_nogw/` at 1.5 h and N2 restarts without `fn_gwflow`) |
| `Run.sh`, `Run_MPI.sh` | Runs and judgement (`Run.sh` items 1–6, `Run_MPI.sh` items 1–5 of configuration a) |
| `Check_evapdry.py` | Items 2–6 (`decay`, `evbal`, `ledger`, `surface`, `nogw`) |
| `Fig.py` | Figures 1 and 2 |
| `reference/` | Reference of Log.txt and evap.csv of configuration a |
| `result/`, `result_b/`, `result_c/` | Log.txt, evap.csv, wq.csv and the H and C maps (bil) |
| `result_nogw1/`, `result_nogw2/`, `save_nogw/` | Results of configurations N1 and N2 (N2 includes the Hg maps) and the saved state |
| `Screen.log`, `Screen_b.log`, `Screen_c.log`, `Screen_nogw1.log`, `Screen_nogw2.log` | Screen records |

## Related documents

- [Rainfall and meteorology](../../../docs/en/users_guide/forcing.md#evapotranspiration-list_evap) — settings of evapotranspiration and `evap_hglim`
- [Rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md) — equations of potential evapotranspiration and of the reduction by the dryness of the soil (§3)
- developer.md §27 (evapotranspiration), §27.2 (design of the reduction and this check), §30.13 (the rain's substance is put in before infiltration), §82.2 (how the rain intensity is held) (in Japanese)
- Related checks: [test/icevap](../../icevap/en/README.md) (default of the constant evapotranspiration), [test/gwdefault](../../gwdefault/en/README.md) (defaults of the bucket)

## References

[^allen98]: Allen, R. G., Pereira, L. S., Raes, D. and Smith, M. (1998): Crop Evapotranspiration: Guidelines for Computing Crop Water Requirements. *FAO Irrigation and Drainage Paper*, 56.
[^bergstrom95]: Bergström, S. (1995): The HBV model. In: Singh, V. P. (ed.), *Computer Models of Watershed Hydrology*, Water Resources Publications, 443–476.
