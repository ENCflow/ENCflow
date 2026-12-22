# Rainfall and meteorology models explained (supplement to the rainfall and meteorology chapter)

> English mirror of docs/users_guide/forcing_models.md. The Japanese file is the master copy.

[Back to the rainfall and meteorology chapter](forcing.md) | [Back to the user's guide index](../users_guide.md)

This page gives the equations and the basis of the default values for the
models of the [rainfall and meteorology chapter](forcing.md): rainfall
interception (fixed ratio and initial loss), the elevation corrections of
temperature and precipitation, potential evapotranspiration (Hamon and
Thornthwaite) and degree-day snowpack and snowmelt. The implementation is
in `src/m_intercept*.f90`, `src/m_meteo.f90`, `src/m_evap.f90` and
`src/m_snow.f90`; the history of the defaults is in developer.md §65 and
§66 (in Japanese).

**Contents**

1. [Rainfall interception](#1-rainfall-interception)
2. [Elevation corrections of temperature and precipitation](#2-elevation-corrections-of-temperature-and-precipitation)
3. [Potential evapotranspiration (Hamon and Thornthwaite)](#3-potential-evapotranspiration-hamon-and-thornthwaite)
4. [Degree-day snowpack and snowmelt](#4-degree-day-snowpack-and-snowmelt)
5. [Parameters and the basis of their defaults](#5-parameters-and-the-basis-of-their-defaults)
6. [Verification cases](#6-verification-cases)
7. [Changes that altered results (for comparing with earlier versions)](#7-changes-that-altered-results-for-comparing-with-earlier-versions)

## 1. Rainfall interception

**Fixed interception ratio (f_icmodel = 1).** A constant fraction
$`\alpha`$ of the precipitation $`P`$ is removed as a loss and the
remainder passes to the rain/snow partition. There is no canopy storage.

```math
P_{out} = (1 - \alpha)\,P
```

**Initial loss (f_icmodel = 2).** The first part of the rainfall is stored
up to a maximum storage $`S_{\max}`$; once full, everything passes through.
Each step stores water up to the spare capacity and passes the excess.

```math
\Delta S = \min\!\left(P\,\Delta t,\ S_{\max} - S\right),
\qquad
P_{out} = P - \frac{\Delta S}{\Delta t}
```

This is the simplest form of the storage-type interception models of the
Rutter and Gash family[^crockford00] with a canopy storage $`S_{\max}`$.
Drip from the canopy (drainage) is not represented; rain beyond a full storage
passes through as it is. The storage decreases only by evaporation, whose
computation is left to the evapotranspiration module (evapotranspiration through
`fn_evap` reduces the canopy water and restores capacity; without it the spare
capacity does not recover).

**Two interception ratios (optional).** When the ratio until full $`a_1`$
(`ic_alpha_fill`) and the ratio after full $`a_2`$ (`ic_alpha_full`) are given,
the fraction $`a_1`$ of the rain is stored until the storage is full, and after it is
full the fraction $`a_2`$ of the rain is removed as a loss (not stored). For the rain
of a step $`R = P\,\Delta t`$ and the spare capacity $`C = S_{\max} - S`$, with the
rain needed to fill $`R_f = C/a_1`$ as the boundary,

```math
\Delta S = \begin{cases} a_1 R & (R \le R_f) \\ C & (R > R_f) \end{cases},
\qquad
L = a_2 \max(R - R_f,\ 0),
\qquad
P_{out} = \frac{R - \Delta S - L}{\Delta t}
```

($`R_f = 0`$ when $`C = 0`$). The defaults $`a_1 = 1`$ and $`a_2 = 0`$ are the initial
loss above. Applying the initial loss and a fixed interception ratio in turn (a fixed
interception ratio after the initial loss: $`a_1 = 1`$, $`a_2 = \alpha`$) is a
construction of this model. With the same equation, the separation of effective
rainfall of the storage function method (Kimura's primary runoff ratio $`f_1`$ and
saturation rainfall $`R_{sa}`$[^kimura1961]: until the cumulative rainfall reaches
$`R_{sa}`$ only the fraction $`f_1`$ of the rain contributes to runoff, and all of it
afterwards) is represented by $`a_1 = 1 - f_1`$, $`S_{\max} = (1 - f_1) R_{sa}`$ and
$`a_2 = 0`$ (the cumulative rainfall needed to fill is $`S_{\max}/a_1 = R_{sa}`$).
The capacity recovers only by evapotranspiration, so the recovery between floods
differs from Kimura's method, which counts $`R_{sa}`$ again for each flood.

**Basis of the defaults.** $`\alpha`$ = 0.15 and $`S_{\max}`$ = 1.5 mm are
the broadleaf/mixed-forest values of the review of Crockford &
Richardson[^crockford00] (interception loss 20–40 % for conifers, 10–25 %
for broadleaf forests, 5–10 % for grassland; canopy storage 0.3–3 mm), and
are comparable with the depression storage of impervious urban surfaces
(SWMM customary values 1.3–2.5 mm[^rossman15]). Guide values by vegetation
are in the table of the chapter.

## 2. Elevation corrections of temperature and precipitation

With a uniform temperature input and `f_temp_lapse = 1`, the temperature at
elevation $`z`$ (m) is

```math
T = T_{\mathrm{input}} + \Delta T - \gamma\,(z - z_{T,\mathrm{ref}}),
\qquad
\gamma = \frac{\mathtt{temp\_lapse}}{100}
```

where $`z_{T,\mathrm{ref}}`$ is `temp_zref` (required) and $`\Delta T`$ the value of
`tempofs` (zero if omitted). A lapse rate of 0.65 °C/100 m over 1000 m
lowers the temperature by 6.5 °C. Combining the lapse rate with temperature
maps (`fn_tempmap`) is rejected at initialisation (the offset `tempofs`
also applies to maps). The default 0.65 °C/100 m is that of the standard
atmosphere (empirical).

The precipitation correction (`f_prec_lapse = 1`) converts `prec_lapse`
from %/100 m to 1/m and applies the following factor when precipitation is
updated, before interception:

```math
F_P = \max\!\left(0,\ 1 + \beta\,(z - z_{P,\mathrm{ref}})\right),
\qquad
\beta = \frac{\mathtt{prec\_lapse}}{10000}
```

with $`z_{P,\mathrm{ref}}`$ = `prec_zref` (required). A gradient of 10 %/100 m over
500 m gives a factor of 1.5; negative factors are clamped to 0. Neither reference elevation is derived from the
terrain; the user gives both. A value derived from the terrain, such as the lowest elevation of the domain, would
change when a run whose terrain changes by erosion, deposition or glaciers is restarted, and the restarted run would
no longer agree with the uninterrupted one. The
precipitation correction and the snow temperature use the ice-surface
elevation $`z + h_i`$ when a glacier is active; evapotranspiration uses
the ground elevation $`z`$.

## 3. Potential evapotranspiration (Hamon and Thornthwaite)

Modes 1 (constant), 2 (monthly) and 5 (time series) give the potential evapotranspiration
(PET) directly.
Modes 3 and 4 estimate the PET (mm/day) from the daylight hours $`N`$
(hours; solar declination by Cooper's approximation) and the daily mean
temperature $`T`$ (°C):

```math
PET_{\text{Hamon}} = 0.1651\,\frac{N}{12}\,\frac{216.7\,e_s}{T + 273.3},
\qquad
e_s = 6.108\,\exp\!\left(\frac{17.27\,T}{T + 237.3}\right)\ [\mathrm{hPa}]
```

```math
PET_{\text{Thornthwaite}} = \frac{16}{30}\left(\frac{10\,\max(T, 0)}{I}\right)^{a}\frac{N}{12},
\qquad
I = \sum_{m=1}^{12}\left(\frac{\max(T_m, 0)}{5}\right)^{1.514},
\quad
a = 6.75\times10^{-7}I^3 - 7.71\times10^{-5}I^2 + 1.792\times10^{-2}I + 0.49239
```

Hamon's method[^hamon61] is a temperature method using only the
saturation vapour density (Tetens formula) and the daylight hours. The
implemented formula (first power of the daylight hours, coefficient 0.1651) is
the form that a later comparison study[^lu05] uses as the Hamon method, with its
correction coefficient set to 1 (the correction is given by `evap_kc`). The
same family also has a form proportional to the square of the daylight hours
(for example the NCL function refevt_hamon[^nclhamon]); the ratio of the two is
inversely proportional to the daylight hours (the implemented formula gives
relatively larger values in short winter days and at high latitudes). When
comparing with Hamon values of other models or papers, check which form they
use.

The Thornthwaite formula[^thornthwaite48] is a climatological one whose heat
index $`I`$ comes from the monthly normal temperatures, the monthly value
being divided by 30 for a daily rate. The modified formula for the hot range
above 26.5 °C is omitted (a simplification of our own), and a daily temperature
is put into the monthly formula. If all the normal temperatures `temp_normal`
are 0 °C or below, $`I = 0`$ and the run stops at start-up (use mode 3).
Neither uses radiation, wind or
humidity; calibrate with `evap_kc`. Modes 3 and 4 evaluate the PET of a day
from the temperature at the start of that calendar day and keep it
constant within the day (a daily-mean temperature series is recommended). The
monthly values of mode 2 are constant within a month and switch at the month
boundary.

**Order of withdrawal.** The PET is multiplied by `evap_kc`, converted from
mm/day to m/s, and each step withdraws the depth $`PET\,\Delta t`$ in the
order **canopy water (storage-type interception only) → surface water
$`h`$ → storage $`h_{rs}`$ (ponds and dam/lake capture cells) → groundwater
$`h_g`$**. Each withdrawal is capped by the available water and only the
remaining demand passes to the next store. The only reduction by dryness is
`evap_hglim` at the groundwater stage (below), and there is no sublimation from
SWE. The withdrawal goes in the same order under snow (a simplification of our
own that does not look at the snow water equivalent; the Hamon PET is positive
even at 0 °C or below, so the soil and groundwater under the snow keep drying).
It acts on the state after the surface-flow and groundwater updates.

**The surface-water stage.** Surface water evaporates over the area of its
water surface (the depth $`w = \min(h,\ PET\,\Delta t)`$ is subtracted). The
demand passed on to the next stores is reduced only by the depth of the volume
$`\Delta V_h`$ actually removed, divided by the cell area (times the void
ratio, $`g_v A`$):

```math
E_{\mathrm{rest}} = PET\,\Delta t - \frac{\Delta V_h}{g_v A}
```

On cells without a channel width or a section shape,
$`\Delta V_h/(g_v A) = w`$. On channel-width cells it is $`w \times`$ wfrac
(only the channel's water surface evaporates from the surface water; the land
part outside the channel evaporates from the storage and the groundwater), and
on cells with the section shape σ it is the difference of the
rectangular-equivalent depth × wfrac (the banks outside the current
water-surface width also pass on to the next stores). Taking the
evapotranspiration of the land part and the banks within a cell from the
storage and groundwater the cell shares is our own simplification
(developer.md §27.1).

**The groundwater stage.** The demand is a depth per unit void area, so in cells with a building porosity
(fn_gv) it is converted to a cell depth gv times as large, as evaporation from the ground between the
buildings, and drawn from the subsurface storage (per unit cell area); the soil under the buildings does not
evaporate (developer.md §148.7). In cells without a porosity the demand is drawn as it is.

**Reduction by the dryness of the soil (evap_hglim).** When `evap_hglim`
($`h_{lim}`$) is given, the demand of the groundwater stage is multiplied by the
water stress coefficient $`K_s`$:

```math
E_g = K_s\,E_{\mathrm{rest}},\qquad K_s = \min\left(1,\ \frac{h_g}{h_{lim}}\right)
```

Within a step, $`dh_g/dt = -E\,K_s(h_g)`$ is solved exactly with the rate of the
demand $`E`$ held constant. While $`h_g \ge h_{lim}`$ the storage decreases
linearly at the rate $`E`$, and below it decreases exponentially as
$`h_g(t) = h_{lim}\exp(-E\,t/h_{lim})`$ with $`t`$ counted from that moment
(time constant $`h_{lim}/E`$). This form
is the water stress coefficient of FAO-56[^allen98],
$`K_s = (TAW - D_r)/((1-p)\,TAW)`$, read with the remaining available water
$`TAW - D_r`$ as $`h_g`$ and $`(1-p)\,TAW`$ as $`h_{lim}`$; it is the same linear
reduction as the soil-moisture reduction of evapotranspiration in HBV
(LP)[^bergstrom95]. Reading `evap_kc` as the crop coefficient $`K_c`$ gives the
same construction as $`K_s K_c ET_0`$ of FAO-56.

$`h_{lim}`$ can be estimated as $`(1-p)\,TAW`$ from the total available water of
the root zone $`TAW = 1000(\theta_{FC} - \theta_{WP})Z_r`$ (mm; $`\theta_{FC}`$ and
$`\theta_{WP}`$ are the volumetric water contents at field capacity and wilting
point, $`Z_r`$ the rooting depth in m) and the depletion fraction $`p`$ (around
0.5 for many crops)[^allen98]. However, $`h_g`$ in ENCflow is the storage of the
whole layer 1 without a vertical distribution, so $`h_{lim}`$ does not represent
the rooting depth or the water retention of the soil directly. Nor can it
represent a state in which only the surface layer is wet just after rain, or
the difference between evaporation from bare soil and transpiration by plants.
Treat it as a value to calibrate, for example against observed dry-season
discharges (no default; without it there is no reduction, i.e. the supply limit
only, as before).

For contrast, the EVT package of MODFLOW[^harbaugh05] reduces the rate linearly
with the depth of the water table (the extinction depth). In ENCflow the
Green-Ampt infiltration reads $`h_g`$ as "water that has soaked in from the
top" and the lateral flow as "a water table from the bottom", so a form that
uses depth is not adopted (developer.md §27.2).

**Basis of the default.** The mode-1 default of 3 mm/day is the lower side
of the warm-season reference evapotranspiration of a humid temperate
climate (FAO-56[^allen98] $`ET_0`$ of 3–5 mm/day): larger than the annual
mean of Japan (2–2.5 mm/day) and smaller than summer (4–5). Use modes 2–4
for runs spanning seasons (monthly values, latitude and normal temperatures
are given data and have no default).

## 4. Degree-day snowpack and snowmelt

Post-interception precipitation is partitioned into rain and snow and the
snow accumulates as snow water equivalent SWE. At $`T \le`$ `snow_t_snow` it
is all snow, at $`T \ge`$ `snow_t_rain` all rain, with a linear mixture
between (require `snow_t_rain ≥ snow_t_snow`; if equal, that temperature
and below give all snow). Only the liquid part reaches the surface as
rainfall.

After adding the snowfall, the melt of a step (mm; $`\Delta t`$ in seconds)
is capped by the available SWE:

```math
\Delta W_{\mathrm{melt}} = \min\left(\mathrm{SWE},\
\mathtt{snow\_ddf}\,\max(T - \mathtt{snow\_t\_melt},\,0)\,
\frac{\Delta t}{86400}\right)
```

The degree-day method[^hock03] estimates melt from air temperature alone,
folding radiation, wind and rain melt into the degree-day factor. The melt
is converted to metres and added directly to the surface water $`h`$ with
the area conversion for void fraction and active channel width (it is not
included in the rainfall intensity `pre`). For example, `snow_ddf` = 4, a
temperature 3 °C above the melt threshold and $`\Delta t`$ = 3600 s give a
melt demand of 0.5 mm; if only 0.2 mm of SWE is available, 0.2 mm melts.
Refreezing, rain retention within the snow and sublimation are not
represented.

**Basis of the defaults.** `snow_ddf` = 4 mm/°C/day is the middle of
Hock's compilation[^hock03] (mostly 2.5–6 for snow; smaller under forest,
larger in the open) and of the customary 3–5 of snowmelt floods in Japanese
mountain basins. The rain/snow thresholds 0–2 °C are customary values after
the observation that the transition occurs around a wet-bulb temperature of
1 °C. Guide values by type are in the table of the chapter.

## 5. Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default).

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| ic_alpha | 0.15 | fixed interception ratio $`\alpha`$ | **literature value** interception loss 10–25 % of broadleaf and mixed forests[^crockford00] |
| ic_smax_mm | 1.5 mm | maximum storage $`S_{\max}`$ of the initial loss | **literature value** canopy storage 0.3–3 mm[^crockford00]; comparable with the urban depression storage 1.3–2.5 mm[^rossman15] |
| ic_alpha_fill | 1 | interception ratio until full $`a_1`$ (0 < $`a_1`$ ≤ 1; two ratios only when given) | **method** 1 is the usual initial loss |
| ic_alpha_full | 0 | interception ratio after full $`a_2`$ (0 ≤ $`a_2`$ ≤ 1) | **method** 0 passes everything after full (the usual initial loss) |
| temp_lapse | 0.65 °C/100 m | temperature lapse rate | **customary value** lapse rate of the standard atmosphere |
| prec_lapse | 0 | precipitation gradient | **given** no correction by default |
| evap0 | 3 mm/day | constant PET | **literature value** lower side of the warm-season $`ET_0`$ 3–5 of a humid temperate climate[^allen98] |
| evap_kc | 1 | PET conversion coefficient | **calibration** plays the role of a pan or crop coefficient |
| evap_hglim | none (no reduction when unspecified) | subsurface storage $`h_{lim}`$ below which the dryness of the soil reduces evapotranspiration | **given and calibration** start from $`(1-p)\,TAW`$[^allen98] and calibrate against observed dry-season discharges |
| snow_t_snow / snow_t_rain | 0 / 2 °C | rain/snow thresholds | **customary value** range based on the observed transition around a wet-bulb temperature of 1 °C |
| snow_t_melt | 0 °C | melt threshold | **customary value** standard of the degree-day method |
| snow_ddf | 4 mm/°C/day | degree-day factor | **literature value** middle of 2.5–6 for snow[^hock03]; middle of the customary 3–5 of Japanese mountain basins |

**Where to look when revising the defaults**

- Interception ratio and canopy storage vary with the forest type
  (conifer / broadleaf / leafless season); the review by Crockford &
  Richardson[^crockford00] gives ranges by type.
- The lapse rate can be taken directly from two nearby weather stations
  at different elevations (0.5–0.7 °C/100 m depending on season).
- Set the constant PET from FAO-56[^allen98] Penman–Monteith evaluated with
  monthly climate; when using Hamon or Thornthwaite (§3), adjust evap_kc to
  close the water balance (annual runoff).
- The degree-day factor is usually calibrated against snow-depth gauges or
  the satellite-derived snow-covered area; Hock's review[^hock03] compiles
  values by region.

## 6. Verification cases

- [test/prmap](../../../test/prmap/en/README.md): the time handling of precipitation (the unit and interval of distribution files, the staircase of series updates, save → restart) and the runoff rate, checked by the depth in a flat closed domain equalling the accumulated rain. It also checks that distributed rain is placed only on land cells and the checks of distribution values.
- [test/chichibu_icmap](../../../test/chichibu_icmap/en/README.md): regression of distributing a fixed-interception-ratio file to the bands on real terrain, and the water balance of the total rain after interception.
- [test/icevap](../../../test/icevap/en/README.md): equivalence of minimal input and explicitly specified defaults for fixed-rate interception, initial loss and constant evapotranspiration.
- [test/sfzone](../../../test/sfzone/en/README.md): the effective rainfall through the two interception ratios of the initial loss (Kimura's f1 and R_sa, and a fixed interception ratio after the initial loss) agrees with the closed form $`(1 - a_1)\min(R, R_f) + (1 - a_2)\max(R - R_f, 0)`$; maps are bit-identical to the same uniform values; save → restart.
- [test/evapdry](../../../test/evapdry/en/README.md): reduction by the dryness of the soil. In a flat closed domain, the subsurface storage after rain matches the analytical solution of $`dh_g/dt = -E\min(1, h_g/h_{lim})`$ to rounding.
- [test/meteo](../../../test/meteo/en/README.md): compares the equations of §2–§4 (elevation correction, maps and offset of temperature, elevation factor of precipitation, Hamon, Thornthwaite and monthly potential evapotranspiration with the calendar, linear rain–snow mixture, degree-day snowmelt) with values solved in Python by the same procedure as ENCflow. It also shows unfavourable points, such as pet_ref being the value at the temperature of the reference elevation when temperature is corrected for elevation.
- [test/gwwidth](../../../test/gwwidth/en/README.md), [test/gwsect](../../../test/gwsect/en/README.md): the increase of evapotranspiration on cells with a river width or a section shape σ (the surface-water stage of §3) equals PET × area × time.
- [test/wqsalt](../../../test/wqsalt/en/README.md): the time-series input of the potential evapotranspiration (mode 5) repeated by the cyclic forcing; the cumulative evaporation matches the integral at the end of each cycle.
- [test/bmi_vars](../../../test/bmi_vars/en/README.md): at or below the snow threshold, all precipitation becomes snow and the snow water equivalent grows by PΔt per step (the all-snow side of §4).
- [test/glacier](../../../test/glacier/en/README.md): the cirque-formation configurations use the temperature lapse rate together with the precipitation elevation gradient (a check that it runs, not a check of the values of the formulas of §2).
- [test/frost](../../../test/frost/en/README.md): comparison with analytical values for the freezing index and infiltration suppression under constant air temperature.
- [test/chichibu](../../../test/chichibu/en/README.md): regression case of uniform rainfall on a real-terrain catchment.

test/meteo checks the transcription of the equations (coefficients, units, calendar, evaluation times); it does not check
how well the equations fit actual evapotranspiration and snowmelt (comparison with observations).

## 7. Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. As a guide when comparing with
results run earlier, the main changes in the meteorological forcing chapter are listed (newest first). "Settings
that reproduce earlier results" state the defaults before that date explicitly; changes with an empty cell cannot be
undone by settings. The development record (developer.md) is in Japanese.

| Date | What changed | Effect on the results | Settings that reproduce earlier results | Development record |
|---|---|---|---|---|
| 2026-12-22 | With `f_temp_lapse = 1` or `f_prec_lapse = 1`, the reference elevations `temp_zref` and `prec_zref` are required, and a run without them stops at start-up ([meteorological forcing field in the chapter](forcing.md#meteorological-forcing-field-list_meteo)) | Runs that omitted a reference elevation stop. Before, the default was the lowest elevation of the cells of the computational domain (sea included), and a restart of a run whose terrain changes took the lowest elevation at the restart time | Give the omitted reference elevation the lowest initial elevation of the cells of the computational domain (m) | §197.2 |
| 2026-12-22 | With `prtype` = 1, 2, a restart from a state saved between updates gives the precipitation from the restart to the next update at the value of the time of the last update ([output and monitoring in the chapter](forcing.md#output-and-monitoring)) | The rain from the restart to the next update in runs with time-varying `prtype` = 1, 2 restarted between the `dt_prupdate` updates. Before, the value at the restart time was given, which did not agree with the uninterrupted run | | §197.2 |
| 2026-12-22 | NaN on land cells of distribution files is set to 0 (also for `prtype` = 3), and negative values stop the run. Each frame of `prtype` = 3 is read at the time it is used, only over the rank's own part, and bil is read with the type of its header .hdr when there is one ([precipitation in the chapter](forcing.md#precipitation-list_precip)) | Runs with distributions that have NaN or negative values on land cells (before, NaN of `prtype` = 3 turned the water of the domain into NaN and negative values became negative rain; now negative values stop the run), and `prtype` = 3 series of bil whose .hdr gives a type other than 4-byte reals (before, they were read as 4-byte reals without looking at the .hdr) | | §197.2 |
| 2026-12-22 | The rain of `prtype` = 3 is placed only on land cells, as for `prtype` = 1, 2 ([precipitation in the chapter](forcing.md#precipitation-list_precip)) | In `prtype` = 3 runs, the output Pr on sea and outside cells (before, the values of the file, including missing values filling the sea and NaN) and the rainfall accumulation of dissolution that reads the rain on sea cells. The water of land cells does not change | | §197.2 |
| 2026-12-22 | Wrong inputs stop at start-up: skipped indices, negative or forgotten values and backward times in the precipitation series `prval`, a negative `runoff_rate`, NaN in the interception distributions, air temperatures below absolute zero, and a restart without snow while `snow.dat` remains ([precipitation](forcing.md#precipitation-list_precip), [interception](forcing.md#rainfall-interception-list_intercept) and [output and monitoring](forcing.md#output-and-monitoring) in the chapter) | Runs with such inputs stop. Before, the interpolation of the series broke, a negative `runoff_rate` was rounded to 0 and the rain vanished, NaN in the interception distributions slipped through the range check, missing values of air temperature were used as temperatures and changed evapotranspiration and snow, and the saved snow water equivalent was dropped | | §197.2 |
| 2026-11-04 | On cells with a river width (`fn_width`) or a section shape σ, the water taken at the surface-water stage is converted by volume to a depth of the cell before being passed on (the evapotranspiration of the land part and the banks is drawn from the storage and groundwater; [§3](#3-potential-evapotranspiration-hamon-and-thornthwaite)) | Runs combining evapotranspiration with river widths or section shapes. Before, while the channel held water, the land part and the banks did not evaporate and evapotranspiration was too small (by 6.9, 7.3 and 6.3 % in the configurations of test/gwwidth and gwsect; the total water was conserved) | | §27.1 |
| 2026-10-29 | The runoff rate `runoff_rate` scales both the precipitation intensity passed to the water budget and the output Pr, whatever the `prtype`, and the output Pr is the precipitation entering the water budget in mm/h ([precipitation in the chapter](forcing.md#precipitation-list_precip)) | Runs with `runoff_rate` other than 1, and runs with `prtype` = 3 that output the precipitation intensity (`f_out_pre = 1`). Before, with `prtype` = 1, 2 it scaled only the output Pr and did not affect the water budget, and with `prtype` = 3 it scaled only the water budget and the output Pr stayed at the values of the file (not in mm/h unless `dt_mapunit` was 60 min) |  | §88.5 |
| 2026-10-27 | The times of distributed files are corrected: the value of `dt_mapunit` is read in minutes (before, in seconds), `dt_mapunit_c` takes effect, and `dt_maplist_c` sets the frame interval and the accumulation time. The frames of `prtype` = 3 switch at the steps of the `dt_maplist` boundaries ([precipitation in the chapter](forcing.md#precipitation-list_precip)) | Runs that give `dt_mapunit`, `dt_mapunit_c` or `dt_maplist_c` (`prtype` = 2, 3), and runs with `prtype` = 3 in which the number of steps of `dt_maplist` is not a multiple of that of `dt_prupdate` (default 1 min). Before, `dt_mapunit = 60` gave 60 times the rain, `dt_maplist_c` gave 1/60 of the rain, and `dt_mapunit_c` had no effect. The frames switched only at the common multiples of the two (with dt = 7 s and `dt_maplist` = 60 min, the hourly switch came about every 9 hours) |  | §88.2, §88.4 |

The § numbers of the development record are sections of docs/developer.md.

## References

[^crockford00]: Crockford, R. H. and Richardson, D. P. (2000): Partitioning of rainfall into throughfall, stemflow and interception: effect of forest type, ground cover and climate. *Hydrol. Process.*, 14, 2903–2920. (The ranges quoted in the text were taken down during development; the text has not been checked.)
[^rossman15]: Rossman, L. A. (2015): Storm Water Management Model User's Manual Version 5.1. US EPA, EPA/600/R-14/413b. (customary depression storage)
[^hamon61]: Hamon, W. R. (1961): Estimating potential evapotranspiration. *J. Hydraul. Div. ASCE*, 87(HY3), 107–120. (The text has not been checked.)
[^lu05]: Lu, J., Sun, G., McNulty, S. G. and Amatya, D. M. (2005): A comparison of six potential evapotranspiration methods for regional use in the southeastern United States. *J. Am. Water Resour. Assoc.*, 41(3), 621–633. (The bibliography is from web search results; the form of the formula has not been checked against the text.)
[^nclhamon]: NCAR Command Language: refevt_hamon (description of the function for Hamon's potential evapotranspiration). https://www.ncl.ucar.edu/Document/Functions/Crop/refevt_hamon.shtml
[^thornthwaite48]: Thornthwaite, C. W. (1948): An approach toward a rational classification of climate. *Geogr. Rev.*, 38, 55–94.
[^allen98]: Allen, R. G., Pereira, L. S., Raes, D. and Smith, M. (1998): Crop Evapotranspiration: Guidelines for Computing Crop Water Requirements. *FAO Irrigation and Drainage Paper*, 56.
[^hock03]: Hock, R. (2003): Temperature index melt modelling in mountain areas. *J. Hydrol.*, 282, 104–115.
[^bergstrom95]: Bergström, S. (1995): The HBV model. In: Singh, V. P. (ed.), *Computer Models of Watershed Hydrology*, Water Resources Publications, 443–476.
[^kimura1961]: Kimura, T. (1961): Flood runoff routing by the storage function method (in Japanese: 貯留関数法による洪水流出追跡法). Public Works Research Institute, Ministry of Construction. (Separation of effective rainfall by the primary runoff ratio and the saturation rainfall. The bibliography is from web search results; the text has not been checked.)
[^harbaugh05]: Harbaugh, A. W. (2005): MODFLOW-2005, the U.S. Geological Survey modular ground-water model — the Ground-Water Flow Process. *U.S. Geological Survey Techniques and Methods*, 6-A16.
