# test/meteo — Temperature input and corrections, potential evapotranspiration, rain–snow partition and snowmelt

> English mirror of test/meteo/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This check compares the temperature of the [meteorological forcing field](../../../docs/en/users_guide/forcing.md#meteorological-forcing-field-list_meteo)
(uniform time series, temperature maps, elevation correction, offset), modes 2–4 of potential evapotranspiration of
[evapotranspiration](../../../docs/en/users_guide/forcing.md#evapotranspiration-list_evap) (monthly, Hamon, Thornthwaite), and the
rain–snow partition and degree-day snowmelt of [snowpack and snowmelt](../../../docs/en/users_guide/forcing.md#snowpack-and-snowmelt-list_snow)
with the values obtained by solving the same equations by the same procedure as ENCflow in Python. The equations are in
§2–§4 of [Rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md). What is compared is
whether the equations are implemented correctly; how well the equations fit observations is not checked.

All five configurations agree. The yearly accumulation of potential evapotranspiration agrees to a relative 4.6e−8 (the
8 printed digits), the mean depth to 4.9e−15 m and the field of snow water equivalent to 3.7e−6 mm (single-precision
output), and the outputs of 1, 2 and 4 MPI ranks are byte-identical to the serial run. As an unfavourable point, the
reference value pet_ref of evap.csv is not the value of the cells. When the temperature is corrected for elevation, it is
the value at the temperature of the reference elevation, and in this configuration it comes out 23.2 % larger than the
actual evaporation of the cells (the cells do not evaporate on the 35 days below 0 °C). With temperature maps it is the
value at the mean temperature of the map, and in this configuration, which includes a band below 0 °C, it comes out
22–32 % larger than the mean of the values of the cells. How the boundaries of the equations (0 °C of the Hamon
equation, 26.5 °C of the Thornthwaite equation) are treated exactly at the boundary, and the high-temperature form of the
Thornthwaite equation, are checked by [test/petmelt](../../petmelt/en/README.md).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: temperature of configurations e3 and e4, and the monthly potential evapotranspiration of configuration e2](figs/setup_pet.svg)

**Figure 1** Configurations of potential evapotranspiration. (a) Temperature of configurations e3 and e4. The solid e3
line is the temperature at the reference elevation 400 m (the time series plus the offset), the dashed line the cell
temperature (3.0 °C lower at 900 m). The e4 dots are the points of the given time series, and the squares the monthly
normal temperatures used for the heat index $`I`$ (placed on the 15th of each month). (b) Monthly values of configuration
e2. They are constant within a calendar month and switch at the start of a calendar day (12:00).

![Setup: temperature maps of configuration sm, and the section and the temperature of each step of configuration sl](figs/setup_snow.svg)

**Figure 2** Configurations of the snowpack. (a) Cell temperature of configuration sm: the temperature maps (4 maps,
12 hours apart; the last map is kept) plus an offset that rises by 1 °C in 4 days. Three bands of 2 columns each,
from west to east, have different temperatures. (b) Section of configuration sl. Four steps at elevations 200, 600,
1000 and 1400 m; the text gives the temperature correction of each step (lapse rate 0.6 °C/100 m, reference 600 m) and
the precipitation factor (15 % per 100 m, reference 200 m). (c) Temperature of each step of configuration sl (time
series + offset − lapse rate × elevation difference). The yellow span is the rain, and the dotted lines are the
snow–rain thresholds (0 and 2 °C).

| Configuration | Input | What it checks | Grid and terrain | Time |
|---|---|---|---|---|
| e2 | `param_e2.txt` | Monthly potential evapotranspiration (`f_evmodel = 2`) and the calendar. Origin 2024-02-27 12:00, passing a leap day and month boundaries | 4 × 8 cells (Δx = 20 km), flat | 366 days, Δt = 1 hour |
| e3 | `param_e3.txt` | Hamon (`f_evmodel = 3`, latitude 36°), temperature time series, elevation correction (reference 400 m, cells at 900 m), offset (+1.5 °C in a year), `evap_kc = 0.9`. Origin 2024-01-01 06:00 (leap year) | Same (ground at 900 m) | 366 days, Δt = 1 hour |
| e4 | `param_e4.txt` | Thornthwaite (`f_evmodel = 4`, latitude 43°), temperature time series, monthly normals. Origin 2025-07-01, passing the new year and a winter at or below 0 °C | Same (ground at 50 m) | 365 days, Δt = 1 hour |
| sm | `param_sm.txt` | Four temperature maps (`fn_tempmap`, 12 hours apart) and an offset, rain–snow partition, snowmelt (`snow_ddf = 5`), pet_ref from the mean temperature of the map (Hamon, latitude 43°) | 6 × 8 cells (Δx = 100 m), flat | 4 days, Δt = 60 s |
| sl | `param_sl.txt` | Elevation correction of temperature (4 steps) and an offset, elevation factor of precipitation (`f_prec_lapse`), rain–snow partition, snowmelt (default `snow_ddf` 4) | 8 × 8 cells (Δx = 100 m), 4 steps | 4 days, Δt = 60 s |

- Every domain is closed by walls on all four sides, and the cells within a band or step stay in the same state (the
  surface flow does not affect the checks).
- e2, e3 and e4 hold 2 m deep water so that a year of evaporation does not exhaust it. The water evaporates from an open
  surface at the potential evapotranspiration. The cells are as large as 20 km so that the Courant number of the waves in
  2 m deep water stays below 1 even with a 1-hour step.
- sm and sl put an initial snowpack on dry ground (sm 10 mm, sl 30 mm) and let it rain for 12 hours (sm 3 mm/h, sl 2 mm/h at
  the reference elevation). The rain intensity is updated every minute, and every 1-minute step uses the intensity at the
  end time of the step.
- The snow–rain thresholds are the defaults (`snow_t_snow = 0`, `snow_t_rain = 2`), and so is the melt threshold
  (`snow_t_melt = 0`).
- Output: Log.txt (with `f_disp_debug = 1`, the mean depths with all digits), evap.csv (every 12 hours for e2, e3 and e4,
  every 6 hours for sm), and the field of snow water equivalent Sw of sm and sl (every 6 hours; bil).

## Theory

**Calendar day and the time at which temperature is evaluated.** With $`s_0`$ the time of the calendar origin (seconds
from 0:00), the calendar day at time $`t`$ is $`d = \lfloor (t + s_0)/86400 \rfloor`$. The potential evapotranspiration of
modes 2–4 is evaluated once, when the calendar day changes, with the temperature at the start of that calendar day
$`t_d = 86400\,d - s_0`$ and with the month and day of year $`J`$ of the calendar day, and it is constant within the day.
The time of a step is its end, so a step that ends exactly at 0:00 uses the value of the next day.

**Temperature.** The uniform time series $`T_{\mathrm{ser}}`$ (linear interpolation; the end values are held beyond the
ends) plus the offset $`T_{\mathrm{ofs}}`$ is the temperature $`T_b`$ at the reference elevation $`z_{\mathrm{ref}}`$, and the
cell temperature of the elevation correction is lowered by the lapse rate $`\gamma`$. With temperature maps, map number
$`n = \min(\lfloor t/\Delta t_{\mathrm{map}}\rfloor + 1,\ N_{\mathrm{map}})`$ is used at time $`t`$.

```math
T_b(t) = T_{\mathrm{ser}}(t) + T_{\mathrm{ofs}}(t),
\qquad
T(z, t) = T_b(t) - \gamma\,(z - z_{\mathrm{ref}}),
\qquad
T_{ij}(t) = T^{(n)}_{ij} + T_{\mathrm{ofs}}(t)
```

**Potential evapotranspiration.** The daylight hours $`N`$ come from Cooper's approximation of the declination, and the
daily values (mm/day) from the equations of Hamon (in the form of Appendix A of Lu et al.[^lu05]) and
Thornthwaite[^thornthwaite48]. $`I`$ and $`a`$ are the heat index and its exponent, made from the monthly normal
temperatures (`temp_normal`).

```math
N = \frac{24}{\pi}\arccos\bigl(-\tan\phi\,\tan\delta\bigr),
\qquad
\delta = 23.45^\circ\,\sin\!\left(\frac{2\pi\,(284 + J)}{365}\right)
```

```math
E_{\mathrm{H}} =
\begin{cases}
0 & (T < 0)\\
0.1651\,\dfrac{N}{12}\,\dfrac{216.7\,e_s}{T + 273.3} & (T \ge 0)
\end{cases},
\qquad
e_s = 6.108\exp\!\left(\frac{17.27\,T}{T + 237.3}\right)
```

```math
E_{\mathrm{T}} = \frac{E(T)}{30}\,\frac{N}{12},
\qquad
E(T) =
\begin{cases}
0 & (T \le 0)\\
16\left(\dfrac{10\,T}{I}\right)^{a} & (0 < T < 26.5)\\
\max\left(-415.85 + 32.24\,T - 0.43\,T^2,\ 0\right) & (T \ge 26.5)
\end{cases}
```

$`E`$ at 26.5 °C and above is the high-temperature form of Willmott et al.[^willmott85] The temperatures of this test reach
only 21.9 °C in e4, so the high-temperature form is not used.

The potential evapotranspiration of a cell is $`k_c E(T_{ij})`$, and that of the monthly mode $`k_c E_m`$, with $`k_c`$ =
`evap_kc`. The reference value of evap.csv is $`P_{\mathrm{ref}} = k_c E(T_{\mathrm{ref}})`$, where $`T_{\mathrm{ref}}`$ is
$`T_b`$ for uniform input (without the elevation correction) and, for temperature maps, the mean of the map over the
cells of the domain (sea included) plus $`T_{\mathrm{ofs}}`$.

**Evaporation from an open water surface.** The water of e2, e3 and e4 does not run out, so every cell drops by
$`k_c E\,\Delta t`$ in each step. The mean depth $`S`$ and the accumulated evaporated volume $`V`$ are ($`A`$ is the area of
the domain):

```math
S(t_k) = h_0 - \sum_{j \le k} k_c E_j\,\Delta t,
\qquad
V(t_k) = A\,\bigl(h_0 - S(t_k)\bigr)
```

**Rain–snow partition and snowmelt.** With the elevation correction, precipitation is multiplied by
$`f_z = \max\bigl(0,\ 1 + \beta(z - z_p)\bigr)`$ ($`\beta`$ is `prec_lapse`/100/100 and $`z_p`$ is `prec_zref`). The snow
fraction $`f_s`$ of the precipitation $`P`$ is added to the snow water equivalent $`s`$, after which the snow melts by the
degree-day method[^hock03] when the temperature exceeds $`T_m`$. The meltwater and the rain go into the surface water.

```math
f_s =
\begin{cases}
1 & (T \le T_s)\\
(T_r - T)/(T_r - T_s) & (T_s < T < T_r)\\
0 & (T \ge T_r)
\end{cases}
\qquad
s \leftarrow s + f_s P\,\Delta t,
\qquad
s \leftarrow s - \min\bigl(s,\ D\,(T - T_m)\,\Delta t\bigr)\ \ (T > T_m)
```

**Total water.** With snow on, S_total of Log.txt is the sum of the domain means of the surface water, the subsurface
storage and the snow water equivalent. As the domain is closed, S_total equals the initial snowpack plus the accumulated
precipitation minus the total evapotranspiration.

```math
S_{\mathrm{total}}(t) = s_0 + \bar P(t) - \frac{V_{\mathrm{ev}}(t)}{A},
\qquad
\bar s(t) = S_{\mathrm{total}} - S_{\mathrm{surf}} - S_{\mathrm{grnd}}
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`s_0`$ (time) | Time of the calendar origin from 0:00 (e2 12:00, e3 6:00, e4 and sm 0:00) | s |
| $`d`$, $`t_d`$, $`J`$ | Number of the calendar day, start time of the calendar day, day of year (1–366) | —, s, — |
| $`T_b`$, $`T_{\mathrm{ser}}`$, $`T_{\mathrm{ofs}}`$ | Temperature at the reference elevation, the given time series, the offset (`tempval`, `tempofs`) | °C |
| $`\gamma`$, $`z_{\mathrm{ref}}`$ | Lapse rate of temperature (`temp_lapse`/100), reference elevation (`temp_zref`) | °C/m, m |
| $`T^{(n)}_{ij}`$, $`\Delta t_{\mathrm{map}}`$ | Temperature map number $`n`$, time interval of the maps (`dt_tempmap_c`) | °C, s |
| $`\phi`$, $`\delta`$, $`N`$ | Latitude, solar declination, daylight hours | rad, rad, h |
| $`E_{\mathrm{H}}`$, $`E_{\mathrm{T}}`$, $`E_m`$ | Potential evapotranspiration of Hamon, Thornthwaite and the monthly mode | mm/day |
| $`k_c`$ | Conversion factor (`evap_kc`) | — |
| $`P_{\mathrm{ref}}`$, $`T_{\mathrm{ref}}`$ | pet_ref of evap.csv and its temperature | mm/day, °C |
| $`h_0`$, $`S`$ | Initial depth, mean depth (S of Log.txt) | m |
| $`V`$, $`V_{\mathrm{ev}}`$ | Accumulated evaporation from the surface water (ev_surface_m3 of evap.csv), total evapotranspiration (ev_total_m3) | m³ |
| $`P`$, $`\bar P`$ | Precipitation intensity (after the elevation factor), domain mean of the accumulated precipitation | m/s, m |
| $`f_z`$, $`\beta`$, $`z_p`$ | Precipitation factor, its gradient, reference elevation | —, 1/m, m |
| $`T_s`$, $`T_r`$, $`T_m`$ | Thresholds of all snow, all rain and melt (`snow_t_snow` 0, `snow_t_rain` 2, `snow_t_melt` 0) | °C |
| $`f_s`$ | Snow fraction of the precipitation | — |
| $`s`$, $`\bar s`$, $`s_0`$ (snow) | Snow water equivalent of a cell, its domain mean, initial snow water equivalent (`snow_swe0`) | m |
| $`D`$ | Degree-day factor (`snow_ddf` in mm/°C/day converted to m/s/°C) | m/(s·°C) |
| $`S_{\mathrm{total}}`$, $`S_{\mathrm{surf}}`$, $`S_{\mathrm{grnd}}`$ | Total water, surface water and subsurface storage of Log.txt (domain means) | m |
| $`A`$ | Area of the domain | m² |

## Pass criteria

`Run.sh` runs the five configurations and judges them with `Check_meteo.py`, stopping when any criterion fails (exit
code 1). `Check_meteo.py` reads the param file of each configuration and data_meteo/, solves the equations of
[Theory](#theory) every step in the same order as ENCflow, and makes the expected values $`\hat{\ }`$. $`k`$ is a row of the
output and $`t_k`$ its time.

**1. pet_ref agrees with the equation** (e2, e3, e4, sm; all rows of evap.csv). The tolerance is half the last printed
digit (4 decimals) plus a rounding allowance of 1e−9. The row at $`t = 0`$ precedes the evaluation, and its expected value
is also 0.

```math
\max_k \bigl\lvert P_{\mathrm{ref},k} - \hat P_{\mathrm{ref},k}\bigr\rvert \le 5\times10^{-5} + 10^{-9}\ \ \mathrm{mm/day}
```

**2. The accumulated evaporation agrees with the accumulation of the equation** (e2, e3, e4; all rows of ev_surface_m3 of
evap.csv). The tolerance is the precision of the printing (8 significant digits). The row at $`t = 0`$ requires $`V = 0`$.

```math
\max_k \frac{\bigl\lvert V_k - \hat V_k\bigr\rvert}{\hat V_k} \le 10^{-7}
```

**3. The mean depth agrees with the equation** (e2, e3, e4; all rows of S of Log.txt).

```math
\max_k \bigl\lvert S_k - \hat S_k\bigr\rvert \le 10^{-11}\ \ \mathrm{m}
```

**4. The field of snow water equivalent agrees with the equations** (sm, sl; all cells and output times of the field Sw).
Sw is in mm in single precision.

```math
\bigl\lvert \mathrm{Sw}_{ij,k} - 1000\,\hat s_{ij,k}\bigr\rvert \le 2\times10^{-7}\cdot 1000\,\hat s_{ij,k} + 10^{-6}\ \ \mathrm{mm}
```

**5. The mean snow water equivalent agrees with the equations** (sm, sl; all rows of Log.txt).

```math
\max_k \bigl\lvert (S_{\mathrm{total}} - S_{\mathrm{surf}} - S_{\mathrm{grnd}})_k - \hat{\bar s}_k\bigr\rvert \le 10^{-12}\ \ \mathrm{m}
```

**6. The total water agrees with the balance** (sm, sl; all rows of Log.txt. $`V_{\mathrm{ev}}`$ is the value of evap.csv at
the same time, 0 for sl, which has no evapotranspiration).

```math
\Bigl\lvert S_{\mathrm{total},k} - \Bigl(s_0 + \hat{\bar P}_k - \frac{V_{\mathrm{ev},k}}{A}\Bigr)\Bigr\rvert \le 10^{-12} + 10^{-7}\,\frac{V_{\mathrm{ev},k}}{A}\ \ \mathrm{m}
```

The check also stops when the number of rows (of evap.csv and Log.txt, and the number of Sw frames) differs from the
number set by the output intervals. `Run_MPI.sh N` applies the same criteria and, in addition, requires every output file
of every configuration (Log.txt, evap.csv, fields) to be byte-identical to a 1-rank run of the same executable and, when
the serial result (`result_serial/`) exists, to it as well.

## Results

![Results: pet_ref and the evaporation rate of configurations e2, e3 and e4, and the quantities of criteria 1–3](figs/result_pet.svg)

**Figure 3** Potential evapotranspiration. (a) pet_ref of configuration e2 (dots, shown every 4 days) and the monthly
values (line). (b) pet_ref of configurations e3 and e4 (dots) and the values of the equation (black lines), and the
evaporation rate drawn from the cells of e3 (dashed; from the 12-hour increments of ev_surface_m3). The pet_ref of e3 is
the value at the temperature of the reference elevation 400 m and comes out larger than the rate of the cells. The rate
of the cells is 0 from 1 January to 4 February, while the temperature of the cells is below 0 °C. (c) The
largest difference of criteria 1–3 (and criterion 1 of configuration sm) divided by its tolerance. The grey span (1 or
less) passes, and the numbers are the largest differences (mm/day for 1, relative for 2, m for 3).

![Results: snow water equivalent of configurations sm and sl over time, and the quantities of criteria 4–6](figs/result_snow.svg)

**Figure 4** Snow water equivalent. (a) Each band of configuration sm and (b) each step of configuration sl. Dots are
ENCflow's field Sw (every 6 hours), lines the computation of `Check_meteo.py` (every 10 minutes), and the yellow span is
the rain. (c) The largest difference of criteria 4–6 divided by its tolerance. The tolerance of criterion 4 is computed at
the largest snow water equivalent, the bar of criterion 6 is the largest ratio to the tolerance of each row (which grows
with the total evapotranspiration), and the numbers are the largest differences (mm for 4, m for 5 and 6).

| Configuration | Criterion 1 (mm/day) | Criterion 2 (relative) | Criterion 3 (m) | Evaporation in a year (mm) | Range of pet_ref (mm/day) |
|---|---|---|---|---|---|
| e2 | 0 | 3.3e−8 | 4.9e−15 | 861.80 | 0.8–4.2 |
| e3 | 5.0e−5 | 4.6e−8 | 4.9e−15 | 656.90 | 0.679–4.402 |
| e4 | 5.0e−5 | 4.4e−8 | 4.9e−15 | 580.88 | 0–4.318 |
| sm | 2.4e−5 | — | — | — | 0.639–0.747 |

| Configuration | Criterion 4 (mm) | Criterion 5 (m) | Criterion 6 (m) | Accumulated precipitation (mm) | Evapotranspiration (mm) | Final snow water equivalent (mm) |
|---|---|---|---|---|---|---|
| sm | 9.3e−7 | 8.1e−15 | 1.0e−10 (largest ratio to the tolerance of each row 0.46) | 36.0 | 2.241 | west 46.0, middle 0, east 0 |
| sl | 3.7e−6 | 4.5e−15 | 3.3e−16 | 45.6 | 0 | 200 m 0, 600 m 0, 1000 m 41.03, 1400 m 97.06 |

With 1, 2 and 4 ranks of `Run_MPI.sh`, every output file of every configuration is byte-identical to the serial run.

- The largest differences of criterion 1 for e3 and e4 are about the width of the rounding of the printing (5e−5) (e3
  prints 0.79684997 as 0.7968). The resolution of criterion 1 is set by the printed digits, and criteria 2 and 3 look at
  the same values finely through the yearly accumulation and the mean depth.
- pet_ref of e2 is the monthly value itself, and the printing agrees on every row (difference 0). This includes the leap
  day of 29 February and month boundaries where the calendar day starts at 12:00.
- In e4, pet_ref is 0 on the 111 days at or below 0 °C (222 of the 730 rows). The cells of e3 (elevation 900 m) have zero
  potential evapotranspiration on the 35 days below 0 °C (1 January to 4 February) and do not evaporate. The temperature
  of the reference elevation of e3 is 2.4 °C or above, so pet_ref of e3 does not become 0. Both follow from how the
  equations treat temperatures at or below 0 °C (below 0 °C for Hamon).
- Rain and snow in sm: the west band is always below 0 °C (−3.6 to −0.6 °C) and receives only snow, and its snowpack does
  not decrease from 10 + 36 = 46 mm. The middle band is around 1 °C, and its snow fraction at 1 hour is 0.495 (temperature
  1.01 °C). Its snowpack reaches 24.2 mm at 12 h and melts out at 54.9 h. The east band is at 4 °C or above and receives
  only rain, and the initial 10 mm melts out at 11.8 h.
- Rain and snow in sl: the 1000 m step is at 0.10–1.35 °C during the rain and receives a mixture of rain and snow (snow
  fraction 0.949–0.325), and the 1400 m step receives only snow. With the precipitation factor, the 1400 m step receives
  2.8 times the reference, 67.2 mm, and its snowpack becomes 97.2 mm. The 200 m and 600 m steps receive only rain, and
  their initial 30 mm melts out at 28.5 h and 48.0 h.
- Unfavourable point 1: with the elevation correction of temperature, pet_ref is the value at the temperature of the
  reference elevation, not the value of the cells. In e3, the yearly sum of pet_ref is 809.23 mm, 23.2 % larger than the
  656.90 mm that the cells actually evaporated (because the cells are 3.0 °C colder and do not evaporate on the days below
  0 °C). To see the potential evapotranspiration of the cells, use the increments of the volumes in evap.csv.
- Unfavourable point 2: with temperature maps, pet_ref is the value at the mean temperature of the map. The Hamon equation
  is 0 below 0 °C and convex in temperature at 0 °C and above, so it departs from the mean of the values of the cells in
  two directions. In sm, the zero potential evapotranspiration of the cells of the west band, which is always below 0 °C,
  dominates, and pet_ref comes out 22–32 % larger than the mean of the values of the cells (mean temperature 0.7–2.9 °C,
  temperature differences between bands 7–11 °C).
- Unfavourable point 3: as the calendar day is set by the end time of a step, a step that ends at 0:00 evaporates at the
  value of the next day. Compared with taking each step at the calendar day of its midpoint, the yearly accumulation
  differs by +3.9e−5 in e3 and −3.4e−6 in e4 (relative). The differences of the steps that end at 0:00 cancel from one
  calendar-day boundary to the next, and over the year only the difference between the value of the day after the last
  boundary and that of the first calendar day remains (in e3 the cells are below 0 °C on the first calendar day, with a
  value of 0, so the last value remains as it is). In e2 the first and last values are the same monthly value, and the
  difference is within rounding.
- Unfavourable point 4: pet_ref on the first row of evap.csv ($`t = 0`$) is 0, not the value of the first day. The
  potential evapotranspiration is evaluated in the first step.

## Limitations

- The criteria compare with the values of the same equations as ENCflow solved in Python. They catch errors in
  transcribing the equations (coefficients, units, calendar, evaluation times), but they do not check how well Hamon,
  Thornthwaite or the degree-day method fit actual evapotranspiration or snowmelt (for guidance on accuracy, see
  [Rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md)).
- The water does not run out (e2, e3, e4), and the cells within a band or step are in the same state. How
  evapotranspiration is drawn (canopy → surface water → storage → groundwater) and `evap_hglim` are used by
  [test/evapdry](../../evapdry/en/README.md), the constant potential evapotranspiration (mode 1) by
  [test/icevap](../../icevap/en/README.md), and the time series (mode 5) by [test/wqsalt](../../wqsalt/en/README.md).
- Not included: distributed precipitation (`prtype = 2`; [test/prmap](../../prmap/en/README.md)) and rainfall interception,
  the elevation of the glacier ice surface ($`z + h_i`$), frozen ground, sea cells, the stop on missing values in the
  temperature maps, restarts from a saved state, snowmelt with `snow_t_melt` other than 0, the wrapping of `t_cycle`, the
  high-temperature form of the Thornthwaite equation (26.5 °C and above), and calendar days whose temperature is exactly
  at a boundary of the equations (both in [test/petmelt](../../petmelt/en/README.md)).
- The rain intensity is updated every minute, and the last time of the series is placed after the end of the run. How
  the intensity is held when the update interval is longer than the time step is covered by the rain of
  [test/evapdry](../../evapdry/en/README.md) (developer.md §82.2).
- Criterion 1 only looks to the 4 printed decimals (see the results above).
- e2, e3 and e4 are run only with a time step of 1 hour and 20 km cells.

## How to run

```
make
./Run.sh            # serial (5 configurations; a few seconds of elapsed time)
./Run_MPI.sh 2      # MPI (N ranks, default 2; there are 8 rows, so N ≤ 4)
python3 Fig.py      # draws figures 1–4 into figs/ (the English version with python3 Fig.py en into en/figs/)
```

There is no comparison with a reference (the verdict comes from `Check_meteo.py`). `Run.sh` copies the results of each
configuration to `result_serial/`, and `Run_MPI.sh` checks byte identity with a 1-rank run and, when `result_serial/`
exists, with it. `Fig.py` reads the results of `Run.sh` and computes the expected values with the functions of
`Check_meteo.py`.

| File | Contents |
|---|---|
| `param_e2.txt`, `param_e3.txt`, `param_e4.txt` | Configurations of potential evapotranspiration (monthly, Hamon, Thornthwaite) |
| `param_sm.txt`, `param_sl.txt` | Configurations of the snowpack (temperature maps, elevation correction) |
| `data_meteo/tmap_1.txt`–`tmap_4.txt`, `tmap_list.txt` | Temperature maps of configuration sm (6 × 8 text) and their list |
| `data_meteo/z_sl.txt` | Ground elevation of configuration sl (8 × 8) |
| `Run.sh`, `Run_MPI.sh` | Running and judging |
| `Check_meteo.py` | Criteria 1–6 (including the computation of the expected values) |
| `Fig.py` | Figures 1–4 |
| `result_e2/` etc., `result_serial/` | Results (Log.txt, evap.csv, field Sw etc.) and their serial copies |
| `Screen_e2.log` etc. | Screen logs |

## Related documents

- [Rainfall and meteorology](../../../docs/en/users_guide/forcing.md) — settings of the meteorological forcing field, evapotranspiration and snowpack
- [Rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md) — equations of the elevation corrections (§2), potential evapotranspiration (§3) and the degree-day method (§4)
- developer.md §29 (meteorological forcing field and calendar), §27 (evapotranspiration), §31 (snowpack and snowmelt), §200 (review of the rainfall and meteorology chapter, and this check) (in Japanese)
- Related checks: [test/petmelt](../../petmelt/en/README.md) (boundaries of the potential evapotranspiration equations and the high-temperature form, the change of calendar day and the continuous solution), [test/evapdry](../../evapdry/en/README.md) (how evapotranspiration is drawn and reduced), [test/icevap](../../icevap/en/README.md) (constant potential evapotranspiration), [test/glacier](../../glacier/en/README.md) (snowpack and snowmelt on a glacier)

## References

[^lu05]: Lu, J., Sun, G., McNulty, S. G. and Amatya, D. M. (2005): A comparison of six potential evapotranspiration methods for regional use in the southeastern United States. *J. Am. Water Resour. Assoc.*, 41(3), 621–633.
[^thornthwaite48]: Thornthwaite, C. W. (1948): An approach toward a rational classification of climate. *Geogr. Rev.*, 38, 55–94.
[^willmott85]: Willmott, C. J., Rowe, C. M. and Mintz, Y. (1985): Climatology of the terrestrial seasonal water cycle. *J. Climatol.*, 5, 589–606. (The high-temperature form and the switches at 26.5 °C and 0 °C were checked in the manuscript included in NASA report N84-17729; the published version was not consulted.)
[^hock03]: Hock, R. (2003): Temperature index melt modelling in mountain areas. *J. Hydrol.*, 282, 104–115.
