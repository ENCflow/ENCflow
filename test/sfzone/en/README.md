# test/sfzone — Zone tanks of the storage function method: outlets, rainfall handling, lag time, evapotranspiration, effective rainfall and restart

> English mirror of test/sfzone/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks the storage function runoff of zones (one tank S = K q^P per zone) on the same small domain of 7 × 8 cells as
[test/vzzone](../../vzzone/en/README.md). The storage of the tanks is compared with the exact solution of a linear reservoir
(P = 1), the fine-step RK4 reference solution of non-linear tanks (P = 0.6 and 0.4), the analytic recession after the rain and
the steady solution under constant rain; the depths of the receiving cells, the total surface water and S_total of the Log are
compared with values built from the zone transfers and the rain. The area average of a rainfall map, baseflow, defaults, the
synchronisation interval, the lag time, evapotranspiration, the separation of effective rainfall by interception (initial loss
and fixed interception rate), save and restart, and the combination with VZ are also compared with their analytical values or with control runs. The method is
described in the chapter [Storage function runoff of zones](../../../docs/en/users_guide/sfm.md).

The storage of the tanks agrees with the exact linear-reservoir solution to a relative 3.2e-7, with the reference solution of
the non-linear tanks to 4.4e-8 (1.1e-7 for the runoff rate) and with the analytic recession to within 3.6e-7. The balance
residual of the zones is 4.4e-14 of the input, the S_total ledger is off by 6.8e-15 m, and save and restart at a
synchronisation time and save and restart while the interception storage is filling agree with the continuous run in all
digits. The cumulative baseflow and the effective rainfall agree with the exact integral and the closed form to a relative
2.9e-13 and 1.8e-14.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: zones, receiving cells and outlets, storage functions of the 3 tanks, rainfall, rainfall map, baseflow](figs/setup.webp)

**Figure 1** Setup. (a) Plan. The zone cells of columns 1–5 are split into 3 zones (colours), and rows 1, 3 and 5 of column 7 are
the receiving cells O_a, O_b and O_c. The receiving cells are surrounded by outside cells (grey), so their surface water does not
move. The arrows show where the zone runoff goes and the distribution ratios: zone 1 sends 0.6 to O_a and 0.4 to O_b, zone 2
sends 1.0 to O_a (the same receiving cell as zone 1), and zone 3 sends its runoff out of the system. O_c receives only rain
(control). The dashed frame marks rows 6–8, which configuration mosaic turns into a VZ zone. (b) Storage functions of the
3 tanks. The circles are the initial runoff rate $`q_0`$ (0 for zone 3, outside the plot), and the squares are the steady
$`S = K r^P`$ under a constant rain of 10 mm/h. (c) Rainfall, uniform over all cells. (d) Rainfall map of configuration avg
(`prmap.txt`, in mm/day; 24 mm/day corresponds to a multiplier of 1 on the time series). It varies from row to row within a zone,
but every zone mean is 24 mm/day. (e) Zone baseflow of configuration bflow. The dots are the given points of the series, and the
end values are held outside its range.

| Item | Value |
|---|---|
| Domain | 70 m × 80 m (7 × 8 cells, Δx = Δy = 10 m). 43 cells inside the domain (40 zone cells + 3 receiving cells). Ground elevation 0, roughness 0.05 |
| Zones | Rows 1–3 of columns 1–5 are zone 1, rows 4–5 zone 2 and rows 6–8 zone 3 (1500, 1000 and 1500 m²; `data_sfzone/zone.txt`) |
| Tanks | Zone 1: K = 10, P = 0.6, $`q_0`$ = 0.1 mm/h ($`S_0`$ = 2.512 mm). Zone 2: K = 2 h, P = 1 (linear reservoir), $`q_0`$ = 1 mm/h ($`S_0`$ = 2 mm). Zone 3: K = 20, P = 0.4, $`q_0`$ = 0 (dry). The values are examples for the test |
| Outlets | Zone 1: O_a 0.6, O_b 0.4; zone 2: O_a 1.0 (`sfm_out_kind = 1`). Zone 3: out of the system (`sfm_out_kind = 2`) |
| Initial | No surface water |
| Rainfall | As in test/vzzone: 1 mm/h for 0–60 min, 50 mm/h for 61–180 min and 0 from 181 min, uniform over all cells. 101.0 mm in total |
| Time | dt = 5 s, synchronisation `dt_sfm` = 0 (every step), 12 h. Tolerance of the internal steps `sfm_tol` = 1e-4 (default) |
| Output | Zone CSV (`sfm_zone.csv`) and probes of the receiving cells every 10 min; Log every 30 min |

There are 37 runs, including 7 that check a stop. Apart from the base run, only the differences from the base run are listed.

| Configuration | Difference from the base run | Checked by item |
|---|---|---|
| base (`param.txt`) | — | 1, 2 |
| avg (`param_avg.txt`) | Rainfall given as a map (`prtype = 2`; `prmap.txt` × the multiplier of the time series), `f_sfm_rain = 1` (area average within the zone) | 3 |
| strictfail (`param_strictfail.txt`) | The same rain as avg with `f_sfm_rain = 0` (strict mode) | 3 (must stop) |
| save, restart (`param_save.txt`, `param_restart.txt`) | The state is saved at 6 h (a synchronisation time) and the run restarts and continues to 12 h | 4 |
| bflow (`param_bflow.txt`) | Zone 1 gets a namelist baseflow (0 until 30.5 min, a step from 2 to 4 mm/h at 90 min, 1 mm/h at 300.25 min, held afterwards), zone 3 the baseflow of `data_sfzone/base3.txt` (0.5 mm/h until 10 min, 1.5 mm/h at 360 min, held afterwards). Zone 2 has none. `Run.sh` also runs save and restart at 6 h through sed | 5, 4 |
| dflt (`param_dflt.txt`) | `sfm_p` and `sfm_q0_mmh` of zone 1 are not written (defaults 0.6 and 0.1 mm/h). The numerical controls `dt_sfm`, `sfm_tol` and `sfm_dt_min` are not written in the base run either and take their defaults | 6 |
| nok, pbig | `sfm_k` of zone 2 removed, P of zone 3 set to 1.5 (`Run.sh` edits the base file with sed) | 6 (must stop) |
| sync (`param_sync.txt`) | `dt_sfm = 60` s | 7 |
| psync | sync saved in the middle of a synchronisation interval at 21625 s (the 5th step of the interval), then restarted to 12 h | 7 |
| lag (`param_lag.txt`) | Lag times `sfm_tl_h` = 0.5, 1 and 0.2501 h (rounded to multiples of dt: 360, 720 and 180 steps; 0.25 h for zone 3). Save and restart at 6 h are also run | 8, 4 |
| lag_sync, lag_psave, lag_prestart | lag with `dt_sfm = 60` s added, and save and restart of it in the middle of a synchronisation interval (21625 s) | 8 |
| et (`param_et.txt`) | Evapotranspiration added (`fn_evap`; a constant potential rate of 48 mm/day = 2 mm/h), and the remaining demand is drawn from the tanks. Zone 2 has `sfm_elim_mm = 5`, zone 3 20 mm and a lag time of 0.25 h. Save and restart at 6 h are also run | 9, 4 |
| et_steady (`param_et_steady.txt`) | A constant rain of 10 mm/h for 48 h with the same evapotranspiration as et (`sfm_elim_mm = 5` for zone 2 and 100 mm for zone 3, no lag time). Records every hour | 9 |
| ic (`param_ic.txt`) | The two interception ratios of the initial loss (`f_icmodel = 2`) of rainfall interception (`fn_intercept`): `ic_alpha_fill = 0.5`, `ic_smax_mm = 20`, `ic_alpha_full = 0` (Kimura's f1 = 0.5 and R_sa = 40 mm; uniform over all cells). Save and restart at 1.5 h, while the interception storage is filling (rain 25.3 mm, storage 12.6 mm; it fills at 107.75 min), are also run | 10, 4 |
| ic2, icmap, icbad | The 3 values of ic set to 1, 10 mm and 0.3 (an interception ratio of 0.3 after an initial loss of 10 mm); the two interception ratios and the maximum storage given by maps with the same values (`icfill.txt`, `icfull.txt`, `icsmax.txt`); `ic_alpha_fill = 0` | 10 (icbad must stop) |
| icfix, icfixmap | Interception switched to the fixed interception rate (`f_icmodel = 1`) with `ic_alpha = 0.3`; the same value given by the map `icfix.txt` (`fn_icalpha`) | 10 |
| icnf | ic restarted from its save with the interception storage file `intercept_initloss.dat` removed | 4 (must stop) |
| steady (`param_steady.txt`) | A constant rain of 10 mm/h for 48 h. Records every hour | 11 |
| mosaic (`param_mosaic.txt`) | Rows 6–8 become a VZ zone (`fn_vz`; the trial default column, column depth 3 m, soil depth 1 m, outflow out of the system), and the storage function keeps zones 1 and 2 (`zone_mosaic.txt`, `vzzone_mosaic.txt`) | 12 |
| overlap, outvz | In mosaic, the VZ and storage function zones overlap (`vzzone_overlap.txt`); the outlet of zone 2 is placed on the VZ cell (3, 7) | 12 (must stop) |

## Theory

**Tank.** The tank of a zone solves the following for the storage S and the runoff rate q per unit area (r is the ground
rainfall on the zone). P = 1 is a linear reservoir with the time constant K [h]. The checks compare in SI units (S [m], q [m/s]).

```math
\frac{dS}{dt} = r(t) - q, \qquad S\,[\mathrm{mm}] = K\,q\,[\mathrm{mm/h}]^{P}
\quad\Longleftrightarrow\quad
q = c\,S^{m}, \qquad m = \frac{1}{P}, \qquad c = \frac{(1000/K)^{m}}{3.6\times10^{6}}
```

The numerical solution is backward Euler (a scalar Newton method protected by bisection of the interval). The internal time step
is adjusted from the difference of the storage between "one step of h" and "two steps of h/2", and the accepted step takes the
local extrapolation (this combination is ENCflow's own choice). Because the runoff is defined as "previous storage + rain − new
storage", the zone balance closes except for rounding. P = 0.6 is the value conventionally used in the storage function
method[^kimura1961]. It corresponds to S ∝ q^0.6 when steady sheet flow on a uniform slope is represented by the kinematic wave
with Manning's law (this derivation is an explanation given in the users guide).

**Exact solution of the linear reservoir.** The rain is constant within a step (the ground rainfall is updated every 60 s), so
zone 2 with P = 1 can be solved exactly step by step.

```math
S_{n+1} = S_{\mathrm{eq}} + \left(S_n - S_{\mathrm{eq}}\right) e^{-\Delta t/\tau}, \qquad \tau = 3600\,K\ \mathrm{s}, \qquad S_{\mathrm{eq}} = \tau\,r_n
```

**Reference solution of the non-linear tanks.** Zones 1 and 3 with P = 0.6 and 0.4 have no exact solution, so the reference
solution solves $`dS/dt = r_n - c\,S^m`$ with the same piecewise-constant rain by the classical fourth-order Runge–Kutta method
with each step split into 10 (a step of 0.5 s).

**Analytic recession.** After the rain stops (r = 0), $`dS/dt = -c\,S^m`$ can be integrated. Starting from the storage $`S_1`$ at
the first record after the rain, $`t_1`$ = 11400 s, the solution is as follows ($`c = 1/\tau`$ for P = 1).

```math
S(t)^{1-m} = S_1^{1-m} + (m - 1)\,c\,(t - t_1) \quad (P < 1), \qquad S(t) = S_1\,e^{-c\,(t - t_1)} \quad (P = 1)
```

**Steady state.** Under a constant rain r, every tank approaches $`q \to r`$ and $`S \to K r^P`$ (with r = 10 mm/h, S of zones 1,
2 and 3 is 39.81, 20.00 and 50.24 mm). A measure of the response time is $`dS/dq = K P q^{P-1}`$.

**Receiving cells and ledger.** The zone runoff goes to the outlets every synchronisation interval: a zone with
`sfm_out_kind = 1` adds it to the depths of the receiving cells by the distribution ratios, and a zone with `sfm_out_kind = 2`
sends it out of the system. There is no travel time to the outlets. Rain falling on the zone cells is recovered as the tank
input within the same step, so only the water of the receiving cells stays on the surface. The receiving cells are surrounded
by outside cells, so their depth is just the sum of the rain and the transfers. $`S_{\mathrm{surf}}`$ of the Log is the mean depth
over the N = 43 cells of the domain.

```math
h_{O_a} = R + \frac{0.6\,V_{\mathrm{sf},1} + V_{\mathrm{sf},2}}{A}, \qquad h_{O_b} = R + \frac{0.4\,V_{\mathrm{sf},1}}{A}, \qquad h_{O_c} = R, \qquad
S_{\mathrm{surf}}\,N A = 3\,R A + V_{\mathrm{sf},1} + V_{\mathrm{sf},2}
```

S_total of the Log is the sum of the surface water and S_grnd (the tank storage and the in-transit water, $`\sum_z A_z S_z`$,
divided by the number of all cells as a column equivalent). Rain enters every cell, and only zone 3 sends water out of the system.
Baseflow is supplied from outside: the part of zones that deliver to surface cells, $`V_{b,\mathrm{in}}`$, is an input to the
system, and the part of zones with outflow out of the system, $`V_{b,\mathrm{ext}}`$, does not appear in S_total (both are 0 in
configurations without baseflow). The balance residual res of a zone is built from the cumulative volumes of `sfm_zone.csv` as
follows (subscript 0 denotes the initial value).

```math
S_{\mathrm{total}}(t) = S_{\mathrm{total}}(0) + R(t) + \frac{V_{b,\mathrm{in}}(t) - \left[V_{\mathrm{ext}}(t) - V_{b,\mathrm{ext}}(t)\right]}{N A},
\qquad
\mathrm{res} = V_{\mathrm{store}} + V_{\mathrm{lag}} - \left(V_{\mathrm{store},0} + V_{\mathrm{lag},0}\right) - V_{\mathrm{in}} + V_D + V_{\mathrm{ev}}
```

**Rainfall handling.** Strict mode (`f_sfm_rain = 0`, the default) checks every time that the rain on the cells of a zone is
equal before using it, and stops otherwise. Area-average mode (`f_sfm_rain = 1`) uses the area average over all cells of the zone
(the total rain is conserved, but replacing the input by its mean is an approximation). The rain of avg is the multiplier
$`m_i`$ of cell i (the value of `prmap.txt` / 24) × the time series, so with the mean $`\bar m_z`$ over the $`n_z`$ cells of zone z
and the accumulated time series R, the zone input and the ledger are as follows (the multiplier of the receiving cells is 1).

```math
V_{\mathrm{in},z} = A_z\,\bar m_z\,R, \qquad \bar m_z = \frac{1}{n_z}\sum_{i \in z} m_i, \qquad
S_{\mathrm{total}}(t) = S_{\mathrm{total}}(0) + \frac{R}{N}\Bigl(\sum_{i} m_i + 3\Bigr) - \frac{V_{\mathrm{ext},3}}{N A}
```

**Baseflow.** The zone baseflow $`b_z(t)`$ (mm/h per zone area) is piecewise linear between the given points; the end values are
held outside the range, and two points at the same time make a step. Every synchronisation interval, the integral over the
interval × the zone area is added to the runoff and passed to the outlets. The tank storage and the balance residual do not
change.

```math
V_{b,z}(t) = \frac{A_z}{3.6\times10^{6}}\int_0^{t} b_z(s)\,ds, \qquad V_{\mathrm{out},z} = V_{D,z} + V_{b,z}
```

**Synchronisation and saving in the middle.** Every `dt_sfm`, the tank advances with the rain of each step of the interval as a
piecewise-constant input, and the runoff of the interval is passed to the outlets at the end of the interval. With
`dt_sfm = 60` s the input is the same as with every-step synchronisation, and the storage should agree with the reference solution
on the scale of the tolerance of the internal steps `sfm_tol`. When a run ending in the middle of an interval is saved, the
remaining steps are synchronised before saving. The restarted run changes the boundaries of the intervals at only one place, so
the difference of the storage stays on the scale of the time-error tolerance, and the input and the balance are carried over. A run
saved at a synchronisation time repeats the same operations in the same order as the continuous run, so it should agree in all
digits.

**Lag time.** The lag time $`T_L`$ is represented by feeding the rain into the tank $`T_L`$ later. $`T_L`$ is rounded to an
integer multiple $`n_L \Delta t`$ of dt, and the state before the start of the run is taken as steady at the initial runoff rate
$`q_0`$. The rain within the lag is counted as the in-transit water $`V_{\mathrm{lag}}`$.

```math
\frac{dS}{dt} = r(t - T_L) - q, \qquad
V_{\mathrm{lag}}(t_n) = A_z\Bigl[\sum_{k = n - n_L + 1}^{n} r_k\,\Delta t + \max(0,\ n_L - n)\,\Delta t\,q_0\Bigr]
```

The reference solutions are the exact solution and RK4 for the delayed rain ($`q_0`$ for the first $`n_L`$ steps). Because the
initial state is steady, the run with a lag is the run without a lag shifted by $`T_L`$.

**Evapotranspiration.** The part of the evapotranspiration demand left after the canopy and the surface water is averaged over
the area of each zone and drawn from the storage every step, after the tank has advanced. A zone without `sfm_elim_mm`
($`S_{\mathrm{lim}}`$) draws $`w = \min(S,\ E\Delta t)`$; a zone with it draws the amount obtained by solving
$`dS/dt = -E\min(1,\ S/S_{\mathrm{lim}})`$ exactly within the step. Nothing is drawn from the rain within the lag.

```math
w = \begin{cases} E\,\Delta t & (S - E\,\Delta t \ge S_{\mathrm{lim}}) \\ \ell + (S - \ell)\left[1 - e^{-(E\,\Delta t - \ell)/S_{\mathrm{lim}}}\right], \quad \ell = \max(S - S_{\mathrm{lim}},\ 0) & (S - E\,\Delta t < S_{\mathrm{lim}}) \end{cases}
```

In the steady state with a constant rain r and potential evapotranspiration E, a zone whose storage exceeds $`S_{\mathrm{lim}}`$
approaches $`q \to r - E`$, and a zone with less storage approaches the solution of $`r = q + E\,K q^P / S_{\mathrm{lim}}`$ (8 mm/h
for zones 1 and 2 and 9.035205 mm/h for zone 3 in et_steady). The output q, however, is obtained from the storage just after the
draw, so it is lower than the mean over the interval by $`(dq/dS)\,w/2`$. The relative difference is estimated as follows and is
6.7e-5, 8.7e-5 and 3.5e-5 for zones 1, 2 and 3 (this estimate is an explanation given in this README).

```math
\frac{\Delta q}{q} \approx \frac{1}{q}\frac{dq}{dS}\,\frac{w}{2} = \frac{w}{2 P S}
```

**Separation of effective rainfall.** The primary runoff ratio f1 and the saturation rainfall R_sa of Kimura's
method[^kimura1961] (only the fraction f1 of the rain contributes to runoff until the cumulative rain reaches R_sa, and all of it
afterwards) are given by rainfall interception before the tank. The two interception ratios of the initial loss intercept the
fraction $`a_1`$ of the rain until the storage fills to the maximum $`s_{\max}`$ and $`a_2`$ afterwards, so the cumulative
effective rainfall has a closed form. Kimura's form corresponds to $`a_1 = 1 - f_1`$, $`s_{\max} = (1 - f_1) R_{sa}`$ and
$`a_2 = 0`$. The intercepted water is a loss out of the system, and R in the S_total formula is replaced by $`P_e`$. The fixed
interception rate $`\alpha`$ has no storage and always intercepts the fraction $`\alpha`$ of the rain, so the effective rainfall
is $`(1 - \alpha) R`$, the same as the formula with $`a_1 = a_2 = \alpha`$ (independent of $`s_{\max}`$).

```math
P_e(R) = (1 - a_1)\min(R,\ R_f) + (1 - a_2)\max(R - R_f,\ 0), \qquad R_f = \frac{s_{\max}}{a_1}
\quad\Longrightarrow\quad
P_e = f_1\min(R,\ R_{sa}) + \max(R - R_{sa},\ 0)\ \ (\text{Kimura})
```

**Save and restart of the interception storage.** The storage $`s`$ of the initial loss is written to the save file
`intercept_initloss.dat` and read back at the start of a restart. Until it is full, the fraction $`a_1`$ of the rain is stored, and
the time at which it fills depends on $`s`$, so after a save before it is full the effective rainfall after the restart depends on
the restored $`s`$. The rain of ic stops at 181 min and evapotranspiration is not used, so with a save after the rain has stopped
(such as at 6 h) $`s`$ has no effect on the computation after the restart and the round trip cannot be checked. ic therefore saves
at 1.5 h, during the rain and before the storage is full.

**Combination with VZ.** The VZ zone of mosaic sends its water out of the system, so zones 1 and 2 of the storage function and the
receiving cells should be the same as in the run without VZ. The overall ledger includes the VZ outflow out of the system
$`V_{\mathrm{ext,VZ}}`$, and a deviation within the budget of the non-linear residual of the columns (1e-11 m/s) is allowed.

| Symbol | Meaning | Unit |
|---|---|---|
| S, q | Tank storage (per unit area) and runoff rate (S and q of `sfm_zone.csv`) | mm, mm/h (m, m/s in the formulas) |
| K, P | Storage coefficient and storage exponent | $`\mathrm{mm}^{1-P}\,\mathrm{h}^{P}`$, — |
| m, c | Exponent (1/P) and coefficient of $`q = c S^m`$ in SI | —, — |
| $`r_n`$, Δt | Ground rainfall of step n and the time step (5 s) | m/s, s |
| R | Accumulated ground rainfall (by the rule that updates the rain table every 60 s; 101.015 mm at 12 h) | m |
| A, N | Cell area (100) and number of cells in the domain (43) | m², — |
| $`A_z`$ | Area of zone z | m² |
| $`h_c`$ | Depth of receiving cell c | m |
| $`V_{\mathrm{in}}`$, $`V_D`$ | Cumulative input and runoff of the zone (vin, vdrain) | m³ |
| $`V_{\mathrm{sf}}`$, $`V_{\mathrm{ext}}`$ | Cumulative transfer to surface cells and outflow out of the system (vsurface, vexternal) | m³ |
| $`V_{\mathrm{store}}`$, $`V_{\mathrm{lag}}`$, $`V_{\mathrm{ev}}`$, $`V_b`$ | Storage, in-transit water, and the cumulative evapotranspiration drawn from the tank and baseflow (vstore, vlag, vevap, vbase) | m³ |
| res | Balance residual of the zone (residual) | m³ |
| $`S_{\mathrm{surf}}`$, $`S_{\mathrm{total}}`$ | Surface water and total storage of the Log (mean depth over all cells) | m |
| $`T_L`$, $`n_L`$ | Lag time and its number of steps | h, — |
| E, $`S_{\mathrm{lim}}`$, w | Potential evapotranspiration (2 mm/h), the storage below which the draw is reduced, and the amount drawn in one step | mm/h, mm, mm |
| $`a_1`$, $`s_{\max}`$, $`a_2`$ | Interception ratio until full, maximum storage, interception ratio after full | —, mm, — |
| $`s`$, $`\alpha`$ | Interception storage of the initial loss, fixed interception rate | mm, — |
| $`P_e`$ | Cumulative effective rainfall (accumulated ground rainfall after interception) | m |
| $`m_i`$, $`\bar m_z`$ | Rain multiplier of a cell in avg and its zone mean | — |

## Pass criteria

`Run.sh` performs the following 12 items in order and passes when all are satisfied. $`t_k`$ are the record times of
`sfm_zone.csv` (every 600 s; every 3600 s for steady and et_steady), and $`t_{\mathrm{end}}`$ is the last record. Unless stated
otherwise, a relative difference is the maximum over all records and all zones.

**1. Agreement with the reference** (`../Scripts/Run_case.sh`, `Compare_ref.sh`). Each number in `Log.txt` and `sfm_zone.csv` of
`result/` is compared with the number at the same position in the same file of `reference/`. All columns are compared, including
column 6 of `Log.txt` (Runge) and the budget residual `residual` of `sfm_zone.csv`. With $`a`$ the
computed value, $`b`$ the reference value and $`\delta`$ the last printed digit of the number, `ULP=0` and `RTOL=0` require every
number to agree in all digits. When `param.txt` differs from `reference/param.txt`, the comparison stops as not comparable.

```math
\mathrm{round}\!\left(\frac{|a - b|}{\delta}\right) \le 0
```

The contents of `sfm_zone.csv` are also checked by items 2–12.

**2. Analytical properties of the base run** (`Check_sfzone.py base`). (0) The zone input agrees with the area × the accumulated
ground rainfall (made in Python by the rule that updates the rain table every 60 s). (1) The storage of zone 2 agrees with the
exact linear-reservoir solution $`S^{\mathrm{ex}}`$, and (2) the storage and runoff rate of zones 1 and 3 agree with the RK4
reference solution $`S^{\mathrm{rk}}`$ and $`q^{\mathrm{rk}} = c\,(S^{\mathrm{rk}})^m`$. (3) Over the 53 records with $`t_k > t_1`$ =
11400 s, the storage of the 3 zones agrees with the analytic recession $`S^{\mathrm{rec}}`$.

```math
\max_{k,\,z} \frac{\left| V_{\mathrm{in},z} - A_z\sum_{n \le n_k} r_n \Delta t \right|}{A_z\sum_{n \le n_k} r_n \Delta t} < 10^{-12}, \qquad
\max_k \frac{\left| S_2 - S_2^{\mathrm{ex}} \right|}{S_2^{\mathrm{ex}}} < 10^{-6}, \qquad
\max_k \frac{\left| S - S^{\mathrm{rk}} \right|}{S^{\mathrm{rk}}} < 10^{-5}, \quad
\max_k \frac{\left| q - q^{\mathrm{rk}} \right|}{q^{\mathrm{rk}}} < 2\times10^{-5}, \qquad
\max_{k,\,z} \frac{\left| S - S^{\mathrm{rec}} \right|}{S^{\mathrm{rec}}} < 10^{-5}
```

(4) The q column of the output agrees with $`(S/K)^{1/P}`$, and (5) the balance residual stays at the rounding level. (a) At the
last record, the outflow out of the system of zones 1 and 2 and the transfer to the surface of zone 3 are exactly 0, the outflow
out of the system of zone 3 is positive, and the depths of the receiving cells (probes, printed with 5 digits) agree with the
value of the formula $`h_c^{\mathrm{exp}}`$. (b) The total surface water of the Log agrees with the rain on the receiving cells
plus the transfers, and (c) S_total in the rows of the Log (every 30 min, except t = 0) agrees with the value of the ledger
formula.

```math
\max \frac{\left| q - (S/K)^{1/P} \right|}{(S/K)^{1/P}} < 10^{-12}, \qquad
\max_{k,\,z} \frac{\left| \mathrm{res} \right|}{\max\left(V_{\mathrm{in}},\ V_{\mathrm{store}}\right)} < 10^{-12}, \qquad
\left| h_c(t_{\mathrm{end}}) - h_c^{\mathrm{exp}} \right| < 1.5\times10^{-5}\ \mathrm{m}
```

```math
\frac{\left| S_{\mathrm{surf}}\,N A - \left(3 R A + V_{\mathrm{sf},1} + V_{\mathrm{sf},2}\right) \right|}{3 R A + V_{\mathrm{sf},1} + V_{\mathrm{sf},2}} < 10^{-12}, \qquad
\max_k \left| S_{\mathrm{total}}(t_k) - S_{\mathrm{total}}^{\mathrm{exp}}(t_k) \right| < 2\times10^{-12}\ \mathrm{m}
```

**3. Rainfall handling** (`Check_sfzone.py avg` for avg). At the last record, the input of each zone agrees with
$`A_z \bar m_z R`$ to a relative difference below 1e-12, and S_total agrees with the formula to below 2e-12 m. For strictfail,
`encflow` must stop with a non-zero exit code and the screen must show `rainfall differs within zone`.

**4. Save and restart** (`Check_sfzone.py restart`; base, bflow, lag, et and ic). Every row of `sfm_zone.csv` of the restarted run
agrees as text with the same number of last rows of the continuous run, and S_surf, S_grnd and S_total in the rows of `Log.txt`
after the restart time agree. ic saves at 1.5 h, the others at 6 h. icnf must stop with `intercept: state file not found`.

**5. Baseflow** (`Check_sfzone.py bflow`, compared with the result of the base run). (e) The vbase column exists only in
`sfm_zone.csv` of bflow and is appended as the last column. In all records and zones, the cumulative baseflow agrees with the
exact integral of the piecewise linear series computed with Python fractions, $`V_b^{\mathrm{exact}}`$ (for zone 2, whose expected
value is 0, $`\lvert V_b \rvert`$ is compared with the same threshold). (f) The 10 columns of the tank side (time, zone, area,
rain, q, S, vin, vstore, vdrain, residual) agree as text with the base run. (g) The outlet volume $`V_{\mathrm{out}}`$ (vsurface for
zones 1 and 2, vexternal for zone 3) agrees with the runoff + baseflow, and the other column $`V_{\mathrm{other}}`$ is 0. (h) S_total
agrees with the ledger formula (with baseflow) to below 2e-12 m.

```math
\max_{k,\,z} \frac{\left| V_b - V_b^{\mathrm{exact}} \right|}{V_b^{\mathrm{exact}}} < 10^{-12}, \qquad
\max_{k,\,z} \max\!\left( \frac{\left| V_{\mathrm{out}} - \left(V_D + V_b\right) \right|}{V_D + V_b},\ \left| V_{\mathrm{other}} \right| \right) < 10^{-13}
```

**6. Defaults and input checks** (`Check_sfzone.py dflt` for dflt). The screen of dflt shows the adopted values of `dt_sfm`,
`sfm_tol`, `sfm_dt_min`, `sfm_p(1)` and `sfm_q0_mmh(1)` with `(default)`, and the 4 files `sfm_zone.csv`, `Log.txt` and the probes of
the receiving cells O_a and O_b agree byte for byte with the base run. nok must stop with `sfm_k(2) must be given`, and pbig with
`sfm_p(3) must satisfy 0 < P <= 1`.

**7. Synchronisation interval and saving in the middle** (`Check_sfzone.py sync`, `partial`). sync has the same number of records
as the base run (216), the storage at the synchronisation times agrees with the reference solution (exact for zone 2, RK4 for zones
1 and 3; rain of every step) to a relative difference below 1e-4, the input agrees with the base run to below 1e-12, the balance
residual by the same formula as item 2(5) is below 1e-12, and S_total agrees to below 2e-12 m. For psync, the screen shows
`sfm: syncing the partial interval of 5 steps before saving` before the save (`Run.sh` checks it), and in the records after the
restart the storage agrees with the continuous run (sync) to a relative difference below 1e-4, the input to below 1e-12, and the
balance residual is below 1e-12.

**8. Lag time** (`Check_sfzone.py lag` and `partial`). The vlag column exists only in `sfm_zone.csv` of lag and follows residual.
The input vin agrees with the base run without a lag to a relative difference below 1e-12 (the lag acts after the recovery of the
rain); against the reference solution for the delayed rain (exact for zone 2, RK4 for zones 1 and 3) the storage agrees to a
relative difference below tol and the runoff rate below 2 tol; vlag agrees with the formula to a relative difference below 1e-12;
the balance residual $`\lvert \mathrm{res} \rvert / \max(V_{\mathrm{in}},\ V_{\mathrm{store}} + V_{\mathrm{lag}})`$ is below 1e-12;
and S_total agrees to below 2e-12 m. tol is 1e-6 for lag and 1e-4 for lag_sync (`dt_sfm = 60` s). lag_prestart gets the same
`Check_sfzone.py partial` check as psync in item 7, with lag_sync as the continuous run.

**9. Evapotranspiration** (`Check_sfzone.py et`, `et_steady`). The vevap column follows vlag. The storage and the cumulative
evapotranspiration are compared with a replica that follows "advance the tank (RK4, exact for P = 1) → draw the
evapotranspiration (w above)" step by step, $`S^{\mathrm{rep}}`$ and its cumulative draw $`W^{\mathrm{rep}}`$. The balance residual
$`\lvert \mathrm{res} \rvert / \max(V_{\mathrm{in}},\ V_{\mathrm{store}} + V_{\mathrm{lag}} + V_{\mathrm{ev}})`$ is below 1e-12, and
S_total agrees to below 1e-10 m with the ledger that includes ev_total_m3 of `evap.csv` (EV). et_steady compares q at 48 h with
the steady values ($`q^{*}`$ is the solution of $`r = q + E\,K q^P / S_{\mathrm{lim}}`$ for zone 3).

```math
\max_k \frac{\left| S - S^{\mathrm{rep}} \right|}{\max\left(S^{\mathrm{rep}},\ 10^{-6}\ \mathrm{m}\right)} < 2\times10^{-6}, \qquad
\max_k \frac{\left| V_{\mathrm{ev}} - A_z W^{\mathrm{rep}} \right|}{A_z W^{\mathrm{rep}}} < 2\times10^{-6}, \qquad
\max_k \left| S_{\mathrm{total}} - S_{\mathrm{total}}(0) - R + \frac{V_{\mathrm{ext}} + \mathrm{EV} + \sum_z V_{\mathrm{ev},z}}{N A} \right| < 10^{-10}\ \mathrm{m}
```

```math
\frac{\left| q_{1,2} - (r - E) \right|}{r - E} < 2\times10^{-4}, \qquad \frac{\left| q_3 - q^{*} \right|}{q^{*}} < 2\times10^{-4}
```

**10. Separation of effective rainfall** (`Check_sfzone.py ic`; ic, ic2 and icfix). With the effective rainfall $`r_e`$ obtained by
following the procedure of the two interception ratios step by step in Python, the input agrees with $`A_z \sum r_e \Delta t`$ to a
relative difference below 1e-12, the cumulative effective rainfall of zone 1 at the last record agrees with the closed form
$`P_e(R)`$ to below 1e-12, the storage agrees with the reference solution for the effective rainfall to below 1e-6, and S_total
agrees with the ledger with R replaced by $`P_e`$ to below 2e-12 m. icfix is checked with the formula for $`a_1 = a_2 = 0.3`$.
`sfm_zone.csv` and `Log.txt` of icmap agree byte for byte with ic and those of icfixmap with icfix, and icbad must stop with
`ic_alpha_fill must satisfy 0 < a <= 1`.

**11. Steady state** (`Check_sfzone.py steady`). At the record of 48 h, all 3 zones satisfy the following.

```math
\frac{\left| q - 10 \right|}{10} < 10^{-6}, \qquad \frac{\left| S - K\,10^{P} \right|}{K\,10^{P}} < 10^{-6}
```

**12. Combination with VZ** (`Check_sfzone.py mosaic`). Every row of `sfm_zone.csv` of mosaic (zones 1 and 2) agrees as text with
the rows of zones 1 and 2 of the base run, the probes of the 3 receiving cells agree byte for byte, and S_total agrees with the
ledger including the VZ outflow out of the system. overlap must stop with `a cell belongs to both a VZ zone and a SFM zone`, and
outvz with `list_sfm_zone: an outlet cell is a VZ cell`.

```math
\max_k \left| S_{\mathrm{total}} - S_{\mathrm{total}}(0) - R + \frac{V_{\mathrm{ext,VZ}}}{N A} \right| < 2\times10^{-12} + 10^{-11} \times 43200\ \mathrm{s}
```

`Run_MPI.sh N` compares `Log.txt` and `sfm_zone.csv` of the base run on N ranks (default 2; N ≤ 4 because there are 8 rows) with
the serial reference under the same condition (ULP = 0), applies item 2, and also compares `sfm_zone.csv` byte for byte with a
1-rank run of the same binary. It runs avg, strictfail (all ranks must stop together), save and restart, bflow, the save and
restart of bflow, dflt, lag, et, et_steady, ic, icmap, icfix, icfixmap, the save and restart of ic, icnf (all ranks must stop
together), steady, mosaic, overlap and outvz with MPI and applies their checks, and also compares the outputs of lag, et and ic,
`sfm.dat` saved in the middle of a synchronisation interval (psync and lag with 60 s), and `intercept_initloss.dat` saved by ic at
1.5 h byte for byte with a 1-rank run. icmap and icfixmap are compared byte for byte with the run of the uniform values on the
same number of ranks. nok, the check of sync, ic2, icbad and pbig are not run with MPI.

## Results

![Results: zone storage, runoff rate, relative error of the storage, steady state under constant rain, effective rainfall, evapotranspiration drawn from the tanks](figs/result.webp)

**Figure 2** (a) Zone storage (base run). The white dots are the reference solution (exact linear-reservoir solution for zone 2,
RK4 for zones 1 and 3), drawn every 30 min. From the dotted line at $`t_1`$ = 11400 s (3.17 h) on, the storage is also compared
with the analytic recession (item 2(3)). (b) Runoff rate. Solid lines are the base run, dashed lines lag (lag times 0.5, 1 and
0.25 h), and the blue band is the rain. (c) Relative error of the storage against the reference solution. Solid lines are the base
run (every-step synchronisation), dashed lines sync (`dt_sfm = 60` s), and the horizontal dashed lines are the tolerances of the
checks. (d) A constant rain of 10 mm/h for 48 h (solid steady, dashed et_steady). The horizontal lines are the steady values.
(e) Cumulative effective rainfall of zone 1 (input / area, every 30 min) and the closed form. The dotted line is the accumulated
rain. (f) Cumulative evapotranspiration drawn from the tanks in et (dots, every 30 min) and the step-by-step replica (black lines).

![Check values: each value divided by its tolerance](figs/result_checks.webp)

**Figure 3** The values checked by `Check_sfzone.py` divided by their tolerances (log scale). The grey band is the pass range, and
items over several zones or configurations show the maximum. The difference of the depths of the receiving cells (2(a)) and the
difference from the closed form of the effective rainfall (10) are computed from the result files with the same formulas, because
the screen of the check shows only the values. Items that check identity (1, 4, 5(f), dflt in 6, icmap and icfixmap in 10, and
the rows and probes in 12) and items that check a stop are not shown.

| Item | Checked value | Tolerance |
|---|---|---|
| 1. Reference (Log.txt, sfm_zone.csv) | All numbers agree (identical) | ULP = 0 |
| 2(0) Zone input | Relative 1.9e-14 | 1e-12 |
| 2(1) Zone 2 − exact linear-reservoir solution | Relative 3.15e-7 | 1e-6 |
| 2(2) Zones 1, 3 − RK4 (storage, runoff rate) | 4.28e-8, 7.13e-8; 4.35e-8, 1.09e-7 | 1e-5, 2e-5 |
| 2(3) Recession − analytic (zones 1, 2, 3; 53 records) | 5.08e-8, 3.55e-7, 4.89e-8 | 1e-5 |
| 2(4) q column, 2(5) balance residual | Relative 8.8e-16, 4.4e-14 | 1e-12 |
| 2(a) Depths of the receiving cells O_a, O_b, O_c | Differences 4.3e-6, 6.6e-7, 4.7e-6 m (1.94251, 0.64668, 0.10102 m) | 1.5e-5 m |
| 2(b) Total surface water, 2(c) S_total ledger | Relative 5.7e-14 (269.020 m³), 6.75e-15 m | 1e-12, 2e-12 m |
| 3. avg input (zones 1, 2, 3), S_total | Relative 1.5e-15, 1.8e-14, 1.7e-15; 3.05e-15 m | 1e-12, 2e-12 m |
| 3. strictfail | Stops with the reason | Stop |
| 4. Save and restart (base, bflow, lag, et, ic), icnf | 108 rows of `sfm_zone.csv` (189 rows for ic) and 12 rows of `Log.txt` (21 rows for ic) agree; stops with the reason | Identical, stop |
| 5(e) Cumulative baseflow, 5(f) 10 tank-side columns | Relative 2.9e-13 (216 rows), identical | 1e-12, identical |
| 5(g) Outlet = runoff + baseflow, 5(h) S_total | Relative 4.5e-14, 7.37e-15 m | 1e-13, 2e-12 m |
| 6. dflt, nok, pbig | 8 default lines shown and 4 files identical; both stop with the reason | Identical, stop |
| 7. sync storage, input, residual, S_total | 1.48e-5, 1.8e-14, 3.1e-15, 6.34e-15 m (216 records) | 1e-4, 1e-12, 1e-12, 2e-12 m |
| 7. psync storage, input, residual | 5.95e-9, 0, 2.5e-15 (108 rows) | 1e-4, 1e-12, 1e-12 |
| 8. lag storage (zones 1, 2, 3), runoff rate | 4.28e-8, 2.75e-7, 4.35e-8; 7.13e-8, 2.75e-7, 1.09e-7 | 1e-6, 2e-6 |
| 8. lag input, vlag, residual, S_total | 0, 4.4e-16, 3.7e-14, 5.40e-15 m | 1e-12, 1e-12, 1e-12, 2e-12 m |
| 8. lag_sync storage, runoff rate | 2.02e-6, 1.29e-5, 2.04e-6; 3.37e-6, 1.29e-5, 5.10e-6 | 1e-4, 2e-4 |
| 8. lag_sync input, vlag, residual, S_total | 1.8e-14, 4.4e-16, 3.0e-15, 6.77e-15 m | 1e-12, 1e-12, 1e-12, 2e-12 m |
| 8. lag_prestart storage, input, residual | 5.95e-9, 0, 2.7e-15 | 1e-4, 1e-12, 1e-12 |
| 9. et storage, cumulative evapotranspiration (zones 1, 2, 3) | 9.37e-8, 3.50e-7, 3.76e-8; 2.4e-13, 2.80e-8, 1.63e-8 | 2e-6 |
| 9. et residual, S_total | 5.0e-14, 9.11e-12 m | 1e-12, 1e-10 m |
| 9. et_steady q (zones 1, 2, 3) | 7.999468, 7.999305, 9.034891 mm/h (relative 6.7e-5, 8.7e-5, 3.5e-5) | 2e-4 |
| 10. ic, ic2, icfix input, difference from the closed form | 2.0e-14, 2.9e-14, 3.2e-14; 1.3e-14, 1.3e-14, 1.8e-14 (81.015278, 63.710694, 70.710694 mm) | 1e-12 |
| 10. ic, ic2, icfix storage (zones 1, 2, 3) | 3.51e-8, 3.11e-7, 3.16e-8; 2.73e-8, 3.13e-7, 1.90e-8; 2.92e-8, 3.16e-7, 2.14e-8 | 1e-6 |
| 10. ic, ic2, icfix S_total, icmap, icfixmap, icbad | 5.10e-15, 5.25e-15, 5.88e-15 m; byte-identical to ic and icfix; stops with the reason | 2e-12 m, identical, stop |
| 11. steady q, S (zones 1, 2, 3) | 4.4e-9, 3.4e-11, 3.1e-10; 2.7e-9, 3.4e-11, 1.2e-10 | 1e-6 |
| 12. mosaic, overlap, outvz | 144 rows of zones 1, 2 and the 3 receiving cells identical, S_total 1.50e-13 m; both stop with the reason | Identical, 4.3e-7 m, stop |

- The runoff up to 12 h is 90.9 mm for zone 1, 102.3 mm for zone 2 and 77.9 mm for zone 3 (the rain is 101.0 mm). Zone 2 exceeds
  the rain because its initial storage of 2 mm also drains. The peaks of the storage and the runoff rate all fall on the record
  of 3.0 h, when the rain stops: 75.6, 63.7 and 78.1 mm and 29.1, 31.8 and 30.2 mm/h for zones 1, 2 and 3 (Figure 2 (a), (b)).
- With every-step synchronisation, the relative error of the storage is at most 4.4e-8 for zones 1 and 3 (Figure 2 (c)). For the
  linear reservoir of zone 2, the relative error grows as the storage becomes small in the recession, and its maximum is 3.15e-7
  at 12 h (31 % of the tolerance 1e-6). With `dt_sfm = 60` s, it grows to 2.0e-6 for zones 1 and 3 and to 1.48e-5 for zone 2 at
  12 h, which is 15 % of the tolerance 1e-4.
- Because the initial state is steady, the run of lag is the base run shifted by the lag time. The storage of zones 1 and 2 agrees
  with the base values shifted by 3 and 6 records to a relative 0 and 1.6e-13. The 0.2501 h of zone 3 is rounded to 0.25 h
  (180 steps), and the check passes with those 180 steps.
- The evapotranspiration accumulated up to 12 h is 24.0 mm for zone 1 with supply limitation only (exactly the potential 2 mm/h ×
  12 h), 14.8 mm for zone 2 with $`S_{\mathrm{lim}}`$ = 5 mm and 20.7 mm for zone 3 with 20 mm (Figure 2 (f)). The storage of zone 2
  falls below 5 mm around 7 h, and the draw decreases.
- The differences of q in et_steady from r − E and from the steady solution (relative 6.7e-5, 8.7e-5 and 3.5e-5) agree with the
  estimate $`w/(2PS)`$ of the theory section to 2 digits or better. They come from the order of the draw; the step-by-step replica (et in
  item 9) follows the same order and does not contain this difference. The margin to the tolerance 2e-4 is a factor of 2.3.
- The intercepted amount is 20.0 mm for ic (up to the maximum storage), 37.3 mm for ic2 (the initial loss of 10 mm + 0.3 of the
  remaining rain) and 30.3 mm for icfix (0.3 of the rain).
- In the save and restart of ic at 1.5 h, the 189 rows of `sfm_zone.csv` and 21 rows of `Log.txt` after the restart agree with the
  continuous run. With the saved interception storage (12.6 mm) replaced by the full 20 mm, the restart no longer agrees, so this
  check catches the round trip of the storage. With a save at 6 h (after the rain has stopped), the run still agrees even when the
  full storage is replaced by 12.6 mm (developer.md §7.5).
- A check with a small margin: the outlet volume of 5(g) is 4.5e-14, 45 % of the tolerance 1e-13.
- In the rainfall map of item 3, every zone mean is 24 mm/day (multiplier 1), so the zone input has the same value as with uniform
  rain. Using, for example, the value of one cell instead of the area average may not be distinguished by this check. The stop in
  strict mode only confirms that different rain within a zone is detected.

## Limitations

- K, P and the lag times of the tanks are example values for the test and do not represent the runoff of a real catchment. K and
  P of the storage function method are calibrated per catchment and cannot be used for prediction without comparison with
  observations. Two-valued storage functions (hysteresis), losses by deep percolation and contributing areas within a zone are not
  in the model ("Scope and restrictions on combinations" in the [users guide chapter](../../../docs/en/users_guide/sfm.md)).
- The receiving cells are surrounded by outside cells, so the surface flow beyond the outlets and backwater at the outlets are not
  part of this test. The model does not solve the travel time from a zone to its outlets (the lag time only shifts the rain and
  does not change the waveform).
- The depths of the receiving cells are compared only at the last record, with a tolerance of 1.5e-5 m because of the printed
  digits of the probes. The total surface water (item 2(b)) is compared to a relative 1e-12, but it does not see how the water is
  split between O_a and O_b.
- The RK4 reference and the evapotranspiration replica use the same piecewise-constant rain and the same splitting of the step as
  ENCflow, so they do not check the validity of the rain update rule or of the "advance, then draw" order itself (the effect of
  the order is seen in et_steady).
- As the last item of the results says, the check of the area-average mode does not distinguish how the average is taken. Nor does
  it compare the response to the mean rain with the mean of the responses of the cells (the size of the area-average
  approximation).
- Save and restart are checked in 2 ways, at the synchronisation time of 6 h and in the middle of an interval at 21625 s, plus
  ic at 1.5 h (while the interception storage is filling). The recovery of the interception storage (by evapotranspiration) is
  not checked here (ic does not use evapotranspiration).
- Every interception map holds the same value in all cells, so the check confirms only that it gives the same result as the
  uniform value, not the order of the map (orientation of rows and columns). Interception ratios that vary in space are checked
  by [test/chichibu_icmap](../../chichibu_icmap/en/README.md). Interception is combined only with prtype = 1 rain (the
  combination with rainfall maps of prtype = 3 and its restart are in [test/prmap](../../prmap/en/README.md)).
- The combination with VZ checks only that the storage function side does not change and the overall ledger. The VZ columns
  themselves are checked by [test/vzcol](../../vzcol/en/README.md) and [test/vzzone](../../vzzone/en/README.md).
- The regression compares `Log.txt` and `sfm_zone.csv`. The contents of the CSV are also checked by the analytical items 2–12 and
  by the byte comparison with a 1-rank run in `Run_MPI.sh`.

## How to run

```
make
./Run.sh            # serial (37 runs and the checks take under 20 s); compares Log.txt and sfm_zone.csv with the reference (ULP = 0) and applies items 2–12
./Run_MPI.sh 2      # MPI (N ranks; N ≤ 4 because there are 8 rows)
python3 Fig.py      # draws Figures 1–3 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

The reference is remade with `./Run.sh -u` only after a person has checked the results (absolute rule 1 of CLAUDE.md). The current
reference is the output of a run that passed the analytical checks of items 2–12 (developer.md §106.4). The CI on every push
(`ci.yml`) runs it serially and with MPI on 2 ranks, and the nightly CI (`nightly.yml`) runs it serially, with MPI on 1, 2 and
4 ranks and with a `-fcheck=all` build. It has also been confirmed that the base run, avg, bflow,
mosaic and sync, run serially and on 2 and 4 ranks with a `-Og -fcheck=all` build, pass the run-time checks and agree in all
outputs (a check not included in `Run.sh`; developer.md §106.4).

| File | Contents |
|---|---|
| `param.txt` | Parameters of the base run (items 1, 2) |
| `param_<configuration>.txt` | Parameters per configuration (avg, strictfail, save, restart, bflow, dflt, sync, lag, et, et_steady, ic, steady, mosaic). `Run.sh` makes the other configurations with sed |
| `data_sfzone/` | Domain (`mask.txt`), zone numbers (`zone.txt`, `zone_mosaic.txt`), rainfall map (`prmap.txt`), baseflow of zone 3 (`base3.txt`), interception maps (interception ratios `icfill.txt`, `icfull.txt`, `icfix.txt`, maximum storage `icsmax.txt`), VZ zones (`vzzone_mosaic.txt`, `vzzone_overlap.txt`) |
| `Run.sh`, `Run_MPI.sh` | Runs, comparison with the reference (item 1) and items 2–12 |
| `Check_sfzone.py` | Items 2–5, dflt in 6, 7–12 (standard library only) |
| `reference/` | `Log.txt`, `sfm_zone.csv` and `param.txt` to compare with, and the build record (`env/`) |
| `Fig.py` | Figures 1–3 (the reference solutions are computed with the functions of `Check_sfzone.py`, and Figure 3 runs the check functions to collect the values) |
| `result/`, `result_<configuration>/` | Results (`Log.txt`, `sfm_zone.csv` and the probes of the receiving cells `probes/`; also `evap.csv` for et and `vz_zone.csv` for mosaic) |
| `Screen_<configuration>.log` | Screen output per configuration (read by the checks of stops and displays in items 3, 4, 6, 7, 10 and 12) |

## Related documents

- [Storage function runoff of zones](../../../docs/en/users_guide/sfm.md) — tank, lag time, evapotranspiration, separation of effective rainfall, rainfall handling, outlets, baseflow, synchronisation, output
- developer.md §106.3 (implementation), §106.4 (verification), §106.6 (lag time), §106.7 (evapotranspiration), §106.8 (separation of effective rainfall), §172.8 (scope of the reference comparison)
- [test/vzzone](../../vzzone/en/README.md) — on the same grid and rain, checks the zones, outlets, rainfall handling and baseflow of VZ runoff
- [examples/source_area](../../../examples/source_area/en/README.md) — an example on a real mountain catchment that compares tanks with a lateral-flow computation and VZ runoff

## References

[^kimura1961]: Kimura, T. (1961): Flood runoff routing by the storage function method (in Japanese). Public Works Research Institute, Ministry of Construction. (The original of the storage function method. The bibliography is from web search results; the text has not been checked. That P = 0.6 has been conventionally used is also from secondary sources.)
