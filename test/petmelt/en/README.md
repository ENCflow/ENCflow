# test/petmelt — Temperature formulas and monthly values of potential evapotranspiration, and degree-day snowmelt

> English mirror of test/petmelt/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This check compares with their equations the Hamon formula (`f_evmodel = 3`) and the Thornthwaite formula
(`f_evmodel = 4`), which compute potential evapotranspiration (PET) of
[evapotranspiration](../../../docs/en/users_guide/forcing.md#evapotranspiration-list_evap) from the air temperature, the monthly
values (`f_evmodel = 2`), and the degree-day method of [snowpack and snowmelt](../../../docs/en/users_guide/forcing.md#snowpack-and-snowmelt-list_snow).
Four configurations evaporate water from a flat closed domain (two of them, for March and for July, use the Thornthwaite
formula) and one lets rain fall on a snowpack and melts it. The depth and the snow water equivalent of Log.txt and the PET of
evap.csv are compared with values that Python accumulates by the same rule, and with a solution in which PET changes exactly at
the day boundaries and the air temperature changes continuously in time (the continuous solution). The equations are in §3 and
§4 of the [rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md).

In all 5 configurations the results match the accumulation by the rule to the last printed digit of the Log (at most
1.0e−14 m), and the PET of evap.csv matches the formula values within the printed digits (5e−5 mm/day). On calendar days that
start exactly at a switch of the formulas (0 °C for the Hamon formula, 26.5 °C for the Thornthwaite formula), the check also
confirms which side of the switch is used. The deviation from the continuous solution comes from evaluating the day change and the
air temperature at the end time of the step: for evapotranspiration it is within the bound
$`\Delta t\sum k_c\lvert\Delta PET\rvert`$ (exactly equal to it, at most 2.39 µm, in the 3 configurations where PET rises from day
to day; 5.06 µm against the bound 5.17 µm in thorn_hot, where PET falls on the last day), and for snowmelt it is half of the bound
0.035 mm (0.017 mm). On the unfavourable side, the Hamon formula jumps at 0 °C from 0 to the formula value (0.95 mm/day with
$`k_c`$ = 1.2 in this check), and the Thornthwaite formula jumps by 1.9 mm/month (1.4 %) in the monthly value where it switches
to the high-temperature form at 26.5 °C, and above 37.5 °C its PET falls as the temperature rises (the 40.5 °C day is 2.2 % below
the 37.0 °C day).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, air temperature and calendar days of hamon and thorn, calendar of monthly, air temperature and thresholds of melt, air temperature and calendar days of thorn_hot, monthly value of the Thornthwaite formula](figs/setup.svg)

**Figure 1** Setup. (a) Plan. A flat closed domain shared by the 5 configurations; every cell stays in the same state and no flow
occurs (the domain averages of Log.txt are the values of each cell). (b) Air temperature and calendar days of hamon and thorn. The
solid line is the given temperature series, the dashed lines the temperature used for the PET of that day (the value at the start
time of the day), and the vertical lines the day boundaries (12:00). (c) Calendar days of monthly and the monthly value times
$`k_c`$. Across 29 February, the March value applies from 00:00 on 1 March (t = 42 h). (d) Air temperature and thresholds of
melt. The yellow and white bands are the intervals divided by how precipitation is split and whether snow melts. (e) Air
temperature and calendar days of thorn_hot (drawn as in (b)). The dotted lines are 26.5 °C, where the high-temperature form takes
over, 37.5 °C, where the high-temperature form is largest, and 58.4 °C, above which it is negative. (f) Monthly value $`E(T)`$ of
the Thornthwaite formula ($`I`$ = 74.63 with the normals of thorn and thorn_hot). The solid line is the form below 26.5 °C, the
dashed line the high-temperature form at 26.5 °C and above, and the squares and triangles the values at the temperatures at the
start of the calendar days of thorn and thorn_hot.

| Item | Value |
|---|---|
| Domain | 1200 m × 1200 m (12 × 12 cells, Δx = Δy = 100 m) |
| Terrain | Flat (ground elevation 0 m). All 4 sides are closed walls. Roughness n = 0.03 |
| Air temperature | Uniform time series (`tempval` of `&list_meteo`: pairs of elapsed days and °C, interpolated linearly and held at the end values outside the range) |
| Time step | Δt = 60 s |
| Output | Log.txt (every hour; `f_disp_debug = 1` prints the depth columns to 14 digits), evap.csv (every hour) |

| Configuration | Input | Given | Calendar origin `date0_c` | Run time | Air temperature | Check items |
|---|---|---|---|---|---|---|
| hamon | `param_hamon.txt` | Depth 0.1 m. Hamon formula, 35° N, `evap_kc` = 1.2 | 2026-03-18 12:00 | 6 days | Rises at a constant rate (5 °C a day) from −7.5 °C to 22.5 °C in 6 days | Evapotranspiration 1–5 |
| thorn | `param_thorn.txt` | Depth 0.1 m. Thornthwaite formula, 35° N, `evap_kc` = 1, 12 normal monthly mean temperatures `temp_normal` | 2026-03-18 12:00 | 6 days | Same as hamon | Evapotranspiration 1–5 |
| thorn_hot | `param_thorn_hot.txt` | Same formula, latitude, `evap_kc` and `temp_normal` as thorn | 2026-07-20 12:00 | 6 days | The first calendar day takes the first value of the series, 60 °C. From 23 °C at t = 12 h it rises by 3.5 °C a day, to 42.25 °C at 6 days | Evapotranspiration 1–6 |
| monthly | `param_monthly.txt` | Depth 0.1 m. Monthly values `evap_monthly` (0.9 mm/day in February, 1.5 in March), `evap_kc` = 0.8 | 2028-02-28 06:00 (leap year) | 4 days | None | Evapotranspiration 1–5 |
| melt | `param_melt.txt` | Depth 0, snow water equivalent 20 mm, uniform rain 1 mm/h. Degree-day factor 4 mm/°C/day, thresholds `snow_t_snow` = −1 °C, `snow_t_rain` = 3 °C, `snow_t_melt` = 0.5 °C | None | 3 days | Rises from −3 °C to 7 °C in 2 days, then stays at 7 °C | Snowmelt 1–4 |

## Theory

**Calendar day and evaluation time.** Taking the calendar day that contains t = 0 as 0, the calendar day of time $`t`$ is the
following $`d(t)`$ ($`s_0`$ is the time of day of `date0_c` in seconds after 00:00: 43 200 s for hamon, thorn and thorn_hot,
21 600 s for monthly).

```math
d(t) = \left\lfloor\frac{t + s_0}{86400}\right\rfloor
```

When the calendar day of the end time of the step $`t_k = k\Delta t`$ changes, ENCflow recomputes the PET of that day and uses it
until the day changes again (developer.md §27). The temperature formulas use the temperature $`T_d`$ at the start time of the day
$`d\cdot 86400 - s_0`$ and the day of year $`J`$; the monthly values use the value of the month of that day. Step $`k`$ takes the
depth $`k_c\,PET_{d(t_k)}\,\Delta t`$ from the water surface, up to the depth present, so the depth decreases as follows.

```math
h(t_k) = h(t_{k-1}) - \min\left(h(t_{k-1}),\ k_c\,PET_{d(t_k)}\,\Delta t\right),
\qquad
h(0) = h_0
```

`Check_petmelt.py` obtains the calendar (date, day of year and month) with Python's datetime, independently of ENCflow's
calendar computation (the Julian day number), and accumulates this recursion in the same order.

**Formulas.** PET is in mm/day, $`T`$ in °C and the daylight hours $`N`$ in hours. $`T_m`$ is the normal monthly mean temperature
and $`\varphi`$ the latitude.

```math
PET_{\text{Hamon}} =
\begin{cases}
0 & (T < 0)\\
0.1651\,\dfrac{N}{12}\,\dfrac{216.7\,e_s}{T + 273.3} & (T \ge 0)
\end{cases},
\qquad
e_s = 6.108\,\exp\left(\frac{17.27\,T}{T + 237.3}\right)
```

```math
PET_{\text{Thornthwaite}} = \frac{E(T)}{30}\,\frac{N}{12},
\qquad
E(T) =
\begin{cases}
0 & (T \le 0)\\
16\left(\dfrac{10\,T}{I}\right)^{a} & (0 < T < 26.5)\\
\max\left(-415.85 + 32.24\,T - 0.43\,T^2,\ 0\right) & (T \ge 26.5)
\end{cases}
```

```math
I = \sum_{m=1}^{12}\left(\frac{\max(T_m, 0)}{5}\right)^{1.514},
\qquad
a = 6.75\times10^{-7}I^3 - 7.71\times10^{-5}I^2 + 1.792\times10^{-2}I + 0.49239
```

```math
N = \frac{24}{\pi}\arccos\left(-\tan\varphi\,\tan\delta\right),
\qquad
\delta = 23.45^{\circ}\,\sin\left(\frac{2\pi\,(284 + J)}{365}\right)
```

The form of the Hamon formula, its coefficient 0.1651 and the zero below 0 °C are those of the Hamon formula in Appendix A of
Lu et al.[^lu05] (the form they give as the method of Hamon[^hamon63]), and $`216.7\,e_s/(T + 273.3)`$ is the saturated vapor
density (g/m³). Lu et al. multiply by the coefficient KPEC = 1.2, so the hamon configuration gives the same values with
`evap_kc` = 1.2. The Thornthwaite formula[^thornthwaite48] divides by 30 the monthly value $`E`$ (mm/month) for a 30-day month of
12-hour days, and at 26.5 °C and above it uses the high-temperature form of Willmott et al.[^willmott85]. The high-temperature form
does not depend on $`I`$, is largest at 37.5 °C (188.5 mm/month) and becomes negative above 58.4 °C, so it is stopped at 0 there
(a safeguard of ENCflow's own). With the normals of the thorn and thorn_hot configurations, $`I`$ = 74.63 and $`a`$ = 1.681, and the
monthly value at 26.5 °C is 134.64 mm/month with the form below 26.5 °C and 136.54 mm/month with the high-temperature form. The
declination of the daylight hours is Cooper's approximation[^cooper69], and the argument of $`\arccos`$ is kept within ±1.

**Values in this setup.** In hamon and thorn the temperature rises by 5 °C a day, and the temperatures at the start of the
calendar days are, from 18 March on, −7.5 (18 March starts before t = 0 and takes the first value of the series), −5.0, 0.0, 5.0,
10.0, 15.0 and 20.0 °C. On 22 March (day of year 81) the declination is 0 and $`N`$ = 12 h. The hamon configuration does not
evaporate on 18 and 19 March, below 0 °C, and uses the formula value on 20 March, at exactly 0 °C. The Thornthwaite formula is 0 at
or below 0 °C, so the thorn configuration does not evaporate on 18 to 20 March. The temperatures at the start of the calendar days
of thorn_hot are, from 20 July on, 60.0 (the first value of the series), 23.0, 26.5, 30.0, 33.5, 37.0 and 40.5 °C: 20 July is 0,
because the high-temperature form is negative there, and the high-temperature form applies from 22 July. 60 °C is not a real air
temperature; it is there only to pass through the safeguard that stops at 0. 25 July (37.0 °C) and 26 July (40.5 °C) lie on both
sides of the maximum of the high-temperature form, and the monthly value of 26 July is the smaller.

**Continuous solution.** The depth that decreases at $`k_c\,PET_d`$ throughout calendar day $`d`$ is the continuous solution
$`S_c`$.

```math
S_c(t) = h_0 - \int_0^t k_c\,PET_{d(\tau)}\,d\tau
```

Because the day change is judged at the end time of the step, the step just before a boundary $`b`$, $`(b - \Delta t,\ b]`$,
already takes the value of the new day. Each boundary shifts the result from the continuous solution by
$`k_c\,(PET_{d+1} - PET_d)\,\Delta t`$, so the deviation does not exceed the following bound. In hamon, thorn and monthly PET
increases from day to day, and after the last boundary the deviation is exactly equal to the bound. In thorn_hot PET falls on the
last day, so the deviation is largest before the last boundary and smaller than the bound by that decrease.

```math
\left\lvert h(t) - S_c(t)\right\rvert \le \Delta t\sum_d k_c\left\lvert PET_{d+1} - PET_d\right\rvert
```

**Degree-day snowmelt.** The snow fraction $`f_s`$ of precipitation is set by the air temperature.

```math
f_s(T) =
\begin{cases}
1 & (T \le T_{\mathrm{snow}})\\
\dfrac{T_{\mathrm{rain}} - T}{T_{\mathrm{rain}} - T_{\mathrm{snow}}} & (T_{\mathrm{snow}} < T < T_{\mathrm{rain}})\\
0 & (T \ge T_{\mathrm{rain}})
\end{cases}
```

In step $`k`$ ENCflow uses the temperature at the end time $`T_k = T(t_k)`$: it adds snow $`P f_s(T_k)\,\Delta t`$ to the snow
water equivalent $`W`$, moves the melt $`M_k`$ from the snowpack to the surface water $`h`$ if there is snow and
$`T_k > T_{\mathrm{melt}}`$ (otherwise $`M_k = 0`$), and adds rain $`P\,(1 - f_s(T_k))\,\Delta t`$ to the surface water
(developer.md §31).

```math
W_k = W_{k-1} + P f_s(T_k)\,\Delta t - M_k,
\qquad
M_k = \min\left(W_{k-1} + P f_s(T_k)\,\Delta t,\ D\,(T_k - T_{\mathrm{melt}})\,\Delta t\right),
\qquad
h_k = h_{k-1} + M_k + P\,(1 - f_s(T_k))\,\Delta t
```

The continuous solution $`W_c`$ is the following solution in which the rate $`r`$ is evaluated continuously with the temperature
series (after the snow runs out it stays 0 while $`r \le 0`$). The temperature is a polyline in time, so $`r`$ is also linear in
time on each interval; `Check_petmelt.py` divides the intervals at the times when the temperature crosses a threshold and when $`r`$
becomes 0, and integrates exactly.

```math
\frac{dW_c}{dt} = r(t) = P f_s\left(T(t)\right) - D\,\max\left(T(t) - T_{\mathrm{melt}},\ 0\right),
\qquad
W_c(0) = W_0
```

The deviation caused by using the temperature at the end of the step does not exceed, in each step, the variation of $`r`$ within
the step times $`\Delta t`$, so over the run it stays within the following bound ($`\mathrm{TV}(r)`$ is the total variation of
$`r`$ over the whole run).

```math
\left\lvert W_k - W_c(t_k)\right\rvert \le \Delta t\,\mathrm{TV}(r)
```

| Interval (h) | Air temperature (°C) | Precipitation | Melt | Snow water equivalent of the continuous solution |
|---|---|---|---|---|
| 0–9.6 | −3 → −1 | All snow | None | 20 → 29.60 mm (grows at 1 mm/h) |
| 9.6–16.8 | −1 → 0.5 | Snow and rain (snow fraction 1 → 0.625) | None | → 35.45 mm |
| 16.8–28.8 | 0.5 → 3 | Snow and rain (0.625 → 0) | Yes | Maximum 37.70 mm at 24 h, 36.70 mm at 28.8 h |
| 28.8–48 | 3 → 7 | All rain | Yes | → 22.30 mm |
| 48–72 | 7 | All rain | 26 mm/day | 0 at 68.58 h |

| Symbol | Meaning | Unit |
|---|---|---|
| $`S`$, $`h_0`$ | Depth column of Log.txt (S; domain average = depth of each cell), initial depth 0.1 m | m |
| $`h(t)`$, $`S_c(t)`$ | Accumulation by the rule, continuous solution of evapotranspiration | m |
| $`PET_d`$, $`k_c`$ | PET of calendar day $`d`$ (formula value or monthly value), `evap_kc` | mm/day, — |
| $`PET_{\mathrm{ref}}`$ | pet_ref_mmday of evap.csv (multiplied by $`k_c`$) | mm/day |
| $`d(t)`$, $`s_0`$, $`J`$ | Calendar day of time $`t`$, time of day of `date0_c` in seconds, day of year | —, s, — |
| $`T`$, $`T_d`$, $`T_m`$ | Air temperature, temperature at the start of the calendar day, normal monthly mean temperature | °C |
| $`E`$, $`I`$, $`a`$ | Monthly value of the Thornthwaite formula (for a 30-day month of 12-hour days), heat index, exponent | mm/month, —, — |
| $`PET^{\mathrm{hi}}_d`$, $`PET^{\mathrm{lo}}_d`$ | PET of calendar day $`d`$ by the high-temperature form and by the form below 26.5 °C | mm/day |
| $`Z`$, $`t_1`$ | Set of calendar days on which the formula is 0, start time of the first calendar day with a positive PET | —, s |
| $`N`$, $`\delta`$, $`\varphi`$ | Daylight hours, solar declination, latitude (35°) | h, °, ° |
| $`V_{\mathrm{surf}}`$, $`V_{\mathrm{total}}`$, $`V_{\mathrm{canopy}}`$, $`V_{\mathrm{pond}}`$, $`V_{\mathrm{gw}}`$ | Cumulative evaporation volumes ev_surface_m3, ev_total_m3, ev_canopy_m3, ev_pond_m3, ev_gw_m3 of evap.csv | m³ |
| $`A`$ | Total area of the active cells (1 440 000 m²) | m² |
| $`W`$ | Snow water equivalent (S_total − S_surf − S_grnd of Log.txt) | m |
| $`W_k`$, $`h_k`$ | Snow water equivalent and surface water of the accumulation by the rule | m |
| $`W_0`$, $`P`$ | Initial snow water equivalent 20 mm, rain 1 mm/h | m, m/s |
| $`f_s`$ | Snow fraction of precipitation | — |
| $`T_{\mathrm{snow}}`$, $`T_{\mathrm{rain}}`$, $`T_{\mathrm{melt}}`$ | `snow_t_snow`, `snow_t_rain`, `snow_t_melt` | °C |
| $`D`$ | Degree-day factor `snow_ddf` (4 mm/°C/day) | m/(°C·s) |
| $`W_c`$, $`r`$ | Continuous solution of snowmelt and its rate | m, m/s |
| $`S_{\mathrm{total}}`$, $`S_{\mathrm{surf}}`$ | Total water and surface water of Log.txt (domain averages) | m |
| $`\Delta t`$, $`t_{\mathrm{end}}`$ | Time step 60 s, run time | s |

## Pass criteria

`Run.sh` runs the 5 configurations and judges them with `Check_petmelt.py`; if any item fails it stops (exit code 1). The
tolerance $`2\times10^{-14}`$ m is the rounding of the 14-digit print of the Log (difference of two values); the snow water
equivalent is a difference of two columns and uses twice that.

**Evapotranspiration (hamon, thorn, thorn_hot, monthly)**

**1. Matches the accumulation by the rule.** Compared on all rows of Log.txt.

```math
\max_t\left\lvert S(t) - h(t)\right\rvert \le 10^{-9}\left(h_0 - h(t_{\mathrm{end}})\right) + 2\times10^{-14}\ \mathrm{m}
```

**2. The PET of evap.csv matches the formula values.** Compared on all rows with $`t > 0`$ (the t = 0 row is written before the
first step and is left out). The tolerance is the rounding of the printed pet_ref_mmday (4 decimals).

```math
\left\lvert PET_{\mathrm{ref}}(t) - k_c\,PET_{d(t)}\right\rvert \le 5\times10^{-5} + 10^{-9}\,k_c\,PET_{d(t)}\quad(\mathrm{mm/day})
```

**3. The volumes of evap.csv match the decrease of the depth.** On all rows with $`t > 0`$, the volume of the surface-water stage
matches the decrease of the depth times the area and the other stages are 0. The tolerance is the precision of the CSV print
(8 significant digits); on rows without decrease it is $`\lvert V_{\mathrm{surf}}\rvert \le 10^{-6}`$ m³.

```math
\frac{\left\lvert V_{\mathrm{surf}}(t) - \left(h_0 - h(t)\right)A\right\rvert}{\left(h_0 - h(t)\right)A} \le 10^{-6},
\qquad
V_{\mathrm{total}} = V_{\mathrm{surf}},
\qquad
V_{\mathrm{canopy}} = V_{\mathrm{pond}} = V_{\mathrm{gw}} = 0
```

**4. The deviation from the continuous solution is within the bound.** Compared on all rows of Log.txt.

```math
\max_t\left\lvert S(t) - S_c(t)\right\rvert \le \Delta t\sum_d k_c\left\lvert PET_{d+1} - PET_d\right\rvert + 10^{-9}\left(h_0 - h(t_{\mathrm{end}})\right) + 2\times10^{-14}\ \mathrm{m}
```

**5. Milestones of each configuration.** For hamon, thorn and thorn_hot: the set $`Z`$ of calendar days on which the formula is 0
(for hamon 18 and 19 March, below 0 °C; for thorn 18 to 20 March, at or below 0 °C; for thorn_hot 20 July, above 58.4 °C, where the
high-temperature form is negative) runs on from the start of the computation, their PET is 0 and the PET of the other days is
positive, and the depth stays at the initial value on all rows up to one step before $`t_1`$, the start of the first day with a
positive PET (36 h for hamon, 60 h for thorn, 12 h for thorn_hot; no tolerance). For hamon the check also requires that the
pet_ref_mmday on all rows of 20 March, at exactly 0 °C, equals the formula value (positive and larger than 10 times the tolerance)
within $`5\times10^{-5}`$ mm/day (only temperatures below 0 °C give 0).

```math
PET_d = 0\quad(d \in Z),
\qquad
PET_d > 0\quad(d \notin Z),
\qquad
S(t) = h_0\quad(t \le t_1 - \Delta t)
```

For monthly: calendar day 1 is 2028-02-29 (the leap day, by Python's calendar), and the pet_ref_mmday of evap.csv equals the
February value 0.9 × 0.8 = 0.72 on the 41-h row and the March value 1.5 × 0.8 = 1.20 on the 42-h row (the step that ends at 00:00
on 1 March), both within $`5\times10^{-5}`$ mm/day.

**6. Temperature at which the high-temperature form takes over (thorn_hot).** There is one calendar day (22 July) that starts at
exactly 26.5 °C; on all its rows the pet_ref_mmday of evap.csv equals the value of the high-temperature form
$`PET^{\mathrm{hi}}_d`$, and the value of the form below 26.5 °C, $`PET^{\mathrm{lo}}_d`$, lies more than 10 times the tolerance
away. This tells apart a switch at exactly 26.5 °C (≥) from a switch only above it (>).

```math
\left\lvert PET_{\mathrm{ref}}(t) - k_c\,PET^{\mathrm{hi}}_d\right\rvert \le 5\times10^{-5}\ \mathrm{mm/day},
\qquad
k_c\left\lvert PET^{\mathrm{hi}}_d - PET^{\mathrm{lo}}_d\right\rvert > 10\times5\times10^{-5}\ \mathrm{mm/day}
```

**Snowmelt (melt)**

**1. The total water is conserved.** All the rain that falls stays in the domain.

```math
\max_t\left\lvert S_{\mathrm{total}}(t) - (W_0 + P\,t)\right\rvert \le 10^{-9}\,(W_0 + P\,t_{\mathrm{end}}) + 2\times10^{-14}\ \mathrm{m}
```

**2. Matches the accumulation by the rule.** The snow water equivalent and the surface water are compared on all rows of Log.txt.

```math
\max_t\left\lvert W(t) - W_{k}\right\rvert \le 10^{-9}\max_k W_k + 4\times10^{-14}\ \mathrm{m},
\qquad
\max_t\left\lvert S_{\mathrm{surf}}(t) - h_{k}\right\rvert \le 10^{-9}\max_k h_k + 2\times10^{-14}\ \mathrm{m}
```

**3. Constant melt at a constant temperature.** From 48 h, when the temperature becomes constant at 7 °C, the decrease is compared
on the hourly pairs before the step in which the snow runs out (end time $`t_{\mathrm{out}}`$), and on the rows from
$`t_{\mathrm{out}}`$ on the snow water equivalent must be 0 (at least one row).

```math
\left\lvert W(t) - W(t + 1\,\mathrm{h}) - D\,(7 - T_{\mathrm{melt}})\times 1\,\mathrm{h}\right\rvert \le 10^{-9}\max_k W_k + 4\times10^{-14}\ \mathrm{m}
\quad(48\,\mathrm{h} \le t,\ t + 1\,\mathrm{h} < t_{\mathrm{out}}),
\qquad
\left\lvert W(t)\right\rvert \le 4\times10^{-14}\ \mathrm{m}\quad(t \ge t_{\mathrm{out}})
```

**4. The deviation from the continuous solution is within the bound.** Compared on all rows of Log.txt.

```math
\max_t\left\lvert W(t) - W_c(t)\right\rvert \le \Delta t\,\mathrm{TV}(r) + 4\times10^{-14}\ \mathrm{m}
```

## Results

![Results: potential evapotranspiration per calendar day, decrease of the depth, snow water equivalent and surface water, deviations from the continuous solutions](figs/result.svg)

**Figure 2** (a) Potential evapotranspiration per calendar day (hamon, thorn, thorn_hot). Dashed lines are the formula values
$`k_c\,PET_d`$, dots the pet_ref_mmday of evap.csv (every hour), and the yellow range the 2 days of hamon and thorn whose
temperature is below 0 °C.
The monthly values are in Figure 1 (c). (b) Decrease of the depth (cumulative evaporation $`h_0 - S`$). Dots are Log.txt and
dashed lines the continuous solution. (c) Snow water equivalent $`W`$ and surface water $`S_{\mathrm{surf}}`$ of melt. Dots are
Log.txt, lines the continuous solutions, the yellow and white bands the intervals of Figure 1 (d), and the vertical dotted line the
time at which the snow runs out in the continuous solution. (d) Computation − continuous solution of evapotranspiration (µm).
Dashed lines are the bounds of each configuration $`-\Delta t\sum k_c\lvert\Delta PET_d\rvert`$ (item 4). (e) Computation −
continuous solution of snowmelt (µm). The dashed line is the bound $`-\Delta t\,\mathrm{TV}(r)`$ (item 4).

| Configuration | Total evaporation (mm) | Final depth (m) | Item 1 (tolerance) | Item 2 (mm/day) | Item 3 | Item 4 (bound) |
|---|---|---|---|---|---|---|
| hamon | 8.4279 | 0.09157212759 | 5.0e−15 m (8.4e−12 m) | 3.5e−5 | 4.2e−8 | 2.39 µm (2.39 µm) |
| thorn | 4.2822 | 0.09571779902 | 5.0e−15 m (4.3e−12 m) | 4.9e−5 | 4.4e−8 | 1.95 µm (1.95 µm) |
| thorn_hot | 33.7104 | 0.06628962708 | 5.0e−15 m (3.4e−11 m) | 4.6e−5 | 4.6e−8 | 5.06 µm (5.17 µm) |
| monthly | 3.9603 | 0.09603966667 | 4.9e−15 m (4.0e−12 m) | 2.2e−16 | 4.8e−12 | 0.333 µm (0.333 µm) |

| Calendar day | Date | Day of year | Start time | Air temperature (°C) | Daylight hours (h) | $`k_c PET`$ of hamon (mm/day) | PET of thorn (mm/day) |
|---|---|---|---|---|---|---|---|
| 0 | 18 March | 77 | −12 h | −7.5 | 11.8493 | 0 | 0 |
| 1 | 19 March | 78 | 12 h | −5.0 | 11.8870 | 0 | 0 |
| 2 | 20 March | 79 | 36 h | 0.0 | 11.9246 | 0.9535 | 0 |
| 3 | 21 March | 80 | 60 h | 5.0 | 11.9623 | 1.3415 | 0.2712 |
| 4 | 22 March | 81 | 84 h | 10.0 | 12.0000 | 1.8609 | 0.8722 |
| 5 | 23 March | 82 | 108 h | 15.0 | 12.0377 | 2.5475 | 1.7297 |
| 6 | 24 March | 83 | 132 h | 20.0 | 12.0754 | 3.4442 | 2.8142 |

| Calendar day | Date | Day of year | Start time | Air temperature (°C) | Daylight hours (h) | Monthly value $`E`$ (mm/month) | PET of thorn_hot (mm/day) |
|---|---|---|---|---|---|---|---|
| 0 | 20 July | 201 | −12 h | 60.0 | 14.0386 | 0 (high-temperature form −29.45) | 0 |
| 1 | 21 July | 202 | 12 h | 23.0 | 14.0171 | 106.11 (form below 26.5 °C) | 4.1317 |
| 2 | 22 July | 203 | 36 h | 26.5 | 13.9950 | 136.54 | 5.3081 |
| 3 | 23 July | 204 | 60 h | 30.0 | 13.9724 | 164.35 | 6.3788 |
| 4 | 24 July | 205 | 84 h | 33.5 | 13.9491 | 181.62 | 7.0374 |
| 5 | 25 July | 206 | 108 h | 37.0 | 13.9253 | 188.36 | 7.2860 |
| 6 | 26 July | 207 | 132 h | 40.5 | 13.9010 | 184.56 | 7.1267 |

| Snowmelt (melt) | Value |
|---|---|
| Item 1: difference of the total water | At most 1.0e−14 m (73 rows; final total 92.00 mm) |
| Item 2: difference from the accumulation by the rule | Snow water equivalent 9.5e−15 m, surface water 4.8e−15 m |
| Item 3: hourly decrease from 48 h | 1.083333 mm (= 26 mm/day ÷ 24; the 20 pairs differ by at most 1.7e−14 m). It becomes 0 in the step that ends at 68.5833 h and is 0 on the 4 rows after it |
| Item 4: difference from the continuous solution | At most 0.0174 mm (bound 0.0347 mm) |
| Snow water equivalent (continuous solution / computation) | 9.6 h 29.6000 / 29.6000 mm, 24 h 37.7000 / 37.6917 mm, 28.8 h 36.7000 / 36.6882 mm, 48 h 22.3000 / 22.2826 mm |
| Time at which the snow runs out | Continuous solution 68.5846 h; computation: in the step that ends at 68.5833 h |

- In all 5 configurations, the deviation from the accumulation by the rule is at the level of the last printed digit of the Log.
  If the judgement of the calendar day or the time at which the temperature is taken shifted by one step, the result would shift by
  $`k_c\,\Delta PET\,\Delta t`$ (0.1–2.9 µm in this check) at each boundary where the value changes for evapotranspiration, and by
  1e−8–2.4e−8 m per step while the snow fraction or the melt rate changes with the temperature for snowmelt, far beyond the
  tolerances (4e−12–9e−11 m).
- In hamon, thorn and monthly, the deviation from the continuous solution is exactly equal to the bound (the staircase in
  Figure 2 (d)). PET increases from day to day, so the amount taken one step early with the new value at each boundary accumulates
  in the same direction. In thorn_hot PET falls on the last day, so the deviation is largest, 5.06 µm, before the boundary of
  26 July, smaller than the bound 5.17 µm by the decrease (0.11 µm). The deviation of one boundary is $`\Delta t/86400`$ = 0.07 %
  of the change of one day's evaporation at that boundary.
- The Hamon formula is 0 on the 2 days below 0 °C (−7.5 and −5.0 °C; the form of Appendix A of Lu et al.[^lu05]; the yellow range in
  Figure 2 (a)), and on 20 March, at exactly 0 °C, it takes the formula value 0.9535 mm/day (multiplied by $`k_c`$). Unfavourable
  point: across 0 °C, PET changes discontinuously from 0 to the formula value. If the formula values (0.55 and 0.67 mm/day) were
  used on these 2 days, 0.945 mm (11.2 %) would be added to the 6-day total of 8.428 mm. In periods when the temperature goes back
  and forth around 0 °C, whether PET is cut to 0 can change the total by about this much.
- The Thornthwaite formula is 0 on the 3 days at or below 0 °C (18 to 20 March), and near 0 °C its value also approaches 0, so it
  does not jump at 0 °C (0.2712 mm/day on 21 March at 5.0 °C).
- In thorn_hot, from 22 July (26.5 °C) the high-temperature form gives 5.3081 mm/day, 0.0739 mm/day (1.4 %) above the 5.2342 of the
  form below 26.5 °C (item 6). Unfavourable point: the two forms do not join at 26.5 °C, and the monthly value jumps by
  1.9 mm/month. The size of the jump depends on the heat index of the normals: +0.7 to +3.4 mm/month for $`I`$ = 25 to 150
  (reported only). The high-temperature form is largest at 37.5 °C, and at higher temperatures PET falls as the temperature rises:
  26 July at 40.5 °C is 2.2 % below 25 July at 37.0 °C, from the decrease of the monthly value (188.36 → 184.56) and the 1.5 min
  shorter daylight. 20 July (60 °C) is 0, because the high-temperature form is negative there.
- In monthly, across the leap day 29 February, the March value applies from the step that ends at 00:00 on 1 March (0.72 on the
  41-h row, 1.20 mm/day on the 42-h row). The step that ends exactly at 00:00 already takes the March value, because the day change
  is judged at the end time of the step.
- The computed snow water equivalent is always smaller than the continuous solution, by at most 0.0174 mm, half the bound. While
  the temperature rises, the temperature at the end of the step is higher than the continuous value, so the snow fraction is
  smaller and the melt larger. The snow runs out one step earlier than in the continuous solution, in the step that ends at
  68.5833 h.
- From 48 h the temperature is 7 °C, and the snowpack decreases by exactly $`D\,(7 - 0.5)/24`$ = 1.083333 mm per hour. All the
  rain and snow that fall remain, and at the end all 92 mm (the initial snowpack of 20 mm and 72 mm of rain) is surface water.
- The pet_ref_mmday of the t = 0 row of evap.csv is 0, because the row is written before the first step (PET is not yet
  evaluated; the row is left out of the judgement).
- Reported only: the daylight hours differ from those obtained with the declination formula of FAO-56[^allen98] by at most
  0.58 min (0.08 %) on the 7 days in March and 0.46 min (0.06 %) on the 7 days in July.

## Limitations

- **Formula against formula**: the judgement confirms that ENCflow computes PET as written in the users guide and accumulates it by
  the documented rule. It does not check whether the Hamon and Thornthwaite estimates match actual evapotranspiration (comparison
  with evaporation pans, Penman-Monteith values or the water balance of a catchment).
- **Switches of the formulas**: PET is discontinuous at 0 °C in the Hamon formula and at 26.5 °C in the Thornthwaite formula (see
  the results). The switches keep the form of the sources, without any correction that joins them smoothly. When the temperature
  goes back and forth across a switch, the PET of the calendar days jumps by that amount.
- **High temperatures in the Thornthwaite formula**: the high-temperature form of Willmott et al.[^willmott85] is a formula for
  monthly mean temperatures, and ENCflow applies it as is to the temperature at the start of the calendar day. Daily temperatures
  swing more than monthly means, so they fall more easily on the side above 37.5 °C, where PET falls, or above 58.4 °C, where it is
  stopped at 0 (the stop at 58.4 °C is ENCflow's own). The normals of this check are one set, $`I`$ = 74.63; for other $`I`$ the
  jump is only reported from the formula values.
- **Calendar and daylight hours**: only March (near the equinox) and July at 35° N; the clamp for polar day and night, the southern
  hemisphere and other seasons are not checked. Cooper's formula and the FAO-56 formula both approximate the year as 365 days, and
  the day on which their declination is 0 is 1–2 days away from the actual equinox (20 March in 2026). This approximation error is
  common to both and is not judged.
- **Air temperature**: only uniform temperature series (one polyline per configuration); the elevation correction (`temp_lapse`) and
  temperature maps are not used (the elevation correction, temperature maps and offsets, and a calendar through a whole year, are
  checked by [test/meteo](../../meteo/en/README.md)).
- **Stages of evapotranspiration**: the water is only surface water; the allocation to the stages of canopy storage, ponds and dams,
  and groundwater is not in this check (the groundwater stage and its reduction are in [test/evapdry](../../evapdry/en/README.md),
  the cells with channel width and cross-section in [test/gwwidth](../../gwwidth/en/README.md) and [test/gwsect](../../gwsect/en/README.md)).
  A constant PET (`f_evmodel = 1`) and a time series (`f_evmodel = 5`) are in [test/icevap](../../icevap/en/README.md) and
  [test/wqsalt](../../wqsalt/en/README.md).
- **Snowmelt**: only the degree-day method with one set of degree-day factor and thresholds, and the split into rain and snow.
  ENCflow does not treat evaporation and sublimation from snow, or the holding and refreezing of water in the snowpack, and the
  combinations with frozen ground and glaciers are not in this check ([test/frost](../../frost/en/README.md),
  [test/glacier](../../glacier/en/README.md)).
- **Time step**: Δt = 60 s only. That the deviation from the continuous solution is proportional to Δt is a property of the bound
  formulas; other steps are not run.
- **Restart**: saving and restarting in the middle is not checked (PET is a function of time, and after a restart the calendar day
  is evaluated again; developer.md §27).

## How to run

```
make
./Run.sh            # serial (5 runs; about 5 seconds)
./Run_MPI.sh 2      # MPI (5 runs; N ranks, default 2; 12 rows, so N ≤ 6)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English: python3 Fig.py en, into en/figs/)
```

The case has no reference; pass or fail is decided by the checks of `Check_petmelt.py` (exit code of Run.sh and Run_MPI.sh).
Unless N is 1, `Run_MPI.sh` also runs all configurations with 1 rank of the same executable and compares Log.txt and evap.csv
byte by byte, and also compares them with the serial results that `Run.sh` leaves in `result_serial/`. Every cell is in the
same state and nothing flows, so the results do not depend on the number of ranks. The CI runs the case serially and with MPI
(np = 2) on every push.
`Check_petmelt.py` runs on the CI runner, so it uses only the standard library.

| File | Contents |
|---|---|
| `param_hamon.txt`, `param_thorn.txt`, `param_thorn_hot.txt`, `param_monthly.txt`, `param_melt.txt` | The 5 configurations |
| `Run.sh`, `Run_MPI.sh` | Runs and judgement; under MPI, byte comparison with 1 rank and with the serial results |
| `Check_petmelt.py` | Judgement (evapotranspiration 1–6, snowmelt 1–4). Computes the accumulation by the rule and the continuous solutions |
| `Fig.py` | Figures 1 and 2 (formula values, accumulation and continuous solutions are computed with the functions of `Check_petmelt.py`) |
| `result_hamon/` etc. | Log.txt, evap.csv and the maps (bil) |
| `result_serial/` | Copies of the serial Log.txt and evap.csv left by Run.sh (for the comparison by Run_MPI.sh) |
| `Screen_hamon.log` etc. | Screen records |

## Related documents

- [Rainfall and meteorology](../../../docs/en/users_guide/forcing.md#evapotranspiration-list_evap) — evapotranspiration (`f_evmodel`,
  `evap_kc`, `lat`, `temp_normal`, `evap_monthly`), [snowpack and snowmelt](../../../docs/en/users_guide/forcing.md#snowpack-and-snowmelt-list_snow),
  the temperature series of the [meteorological forcing field](../../../docs/en/users_guide/forcing.md#meteorological-forcing-field-list_meteo),
  and [what it can and cannot do](../../../docs/en/users_guide/forcing.md#what-it-can-and-cannot-do)
- [Rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md) — formulas of potential
  evapotranspiration (§3) and the degree-day method (§4), and [accuracy and limits](../../../docs/en/users_guide/forcing_models.md#6-accuracy-and-limits) (§6)
- developer.md §27 (evapotranspiration), §27.4 (this check and the source of the Hamon formula), §27.5 (the Hamon formula below
  0 °C and the high-temperature form of the Thornthwaite formula), §29 (meteorological forcing field and calendar), §31 (snowpack
  and snowmelt) (in Japanese)

## References

[^lu05]: Lu, J., Sun, G., McNulty, S. G. and Amatya, D. M. (2005): A comparison of six potential evapotranspiration methods for regional use in the southeastern United States. *J. Am. Water Resour. Assoc.*, 41(3), 621–633. (Checked in the Hamon formula of Appendix A and its zero below 0 °C.)
[^hamon63]: Hamon, W. R. (1963): Computation of direct runoff amounts from storm rainfall. *Int. Assoc. Sci. Hydrol. Publ.*, 63, 52–62. (Bibliographic data from the reference list of Lu et al. 2005; the text was not consulted.)
[^thornthwaite48]: Thornthwaite, C. W. (1948): An approach toward a rational classification of climate. *Geogr. Rev.*, 38, 55–94.
[^willmott85]: Willmott, C. J., Rowe, C. M. and Mintz, Y. (1985): Climatology of the terrestrial seasonal water cycle. *J. Climatol.*, 5, 589–606. (The high-temperature form and the switches at 26.5 °C and 0 °C were checked in the manuscript included in NASA report N84-17729; the published version was not consulted.)
[^cooper69]: Cooper, P. I. (1969): The absorption of radiation in solar stills. *Solar Energy*, 12(3), 333–346. (The text was not consulted.)
[^allen98]: Allen, R. G., Pereira, L. S., Raes, D. and Smith, M. (1998): Crop Evapotranspiration: Guidelines for Computing Crop Water Requirements. *FAO Irrigation and Drainage Paper*, 56.
