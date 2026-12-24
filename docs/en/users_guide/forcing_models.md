# Rainfall and meteorology models explained (supplement to the rainfall and meteorology chapter)

> English mirror of docs/users_guide/forcing_models.md. The Japanese file is the master copy.

[Back to the rainfall and meteorology chapter](forcing.md) | [Back to the user's guide index](../users_guide.md)

For each model of the [rainfall and meteorology chapter](forcing.md) — rainfall interception, the elevation
corrections of temperature and precipitation, potential evapotranspiration, and the rain–snow partition with
degree-day snowmelt — this page explains, in this order, the ideas that do not depend on a particular code (with
sources), the equations of ENCflow, and the use and the basis of the defaults that follow from them, and it closes
with the accuracy and limits. The settings and how to read the outputs are on the chapter page. The implementation is
in `src/m_intercept*.f90`, `src/m_meteo.f90`, `src/m_evap.f90` and `src/m_snow.f90`; the history of the defaults and
of the verification is in developer.md §65, §66 and §200 (in Japanese).

**Key points**

- Interception and evapotranspiration: part of the rain caught by the canopy evaporates without reaching the ground
  (interception loss). The standard for potential evapotranspiration is the Penman–Monteith equation of FAO-56; the
  temperature methods that estimate it from air temperature and day length alone (Hamon, Thornthwaite) need fewer
  inputs but differ more from one method to another.
- Temperature and snow: the lapse rate of the International Standard Atmosphere is 6.5 °C/km. The near-surface air
  temperature at which rain and snow are equally likely averages 1.0 °C in Northern Hemisphere observations and is
  higher where the air is drier. The degree-day method takes the melt as proportional to the excess of air temperature
  over a threshold. The factor of proportionality (the degree-day factor) is small in winter and grows from spring to
  early summer.
- The ENCflow implementation: interception has three forms — a fixed ratio, an initial loss and two ratios — and the
  canopy storage decreases only by evapotranspiration. A uniform temperature gets a constant lapse rate, and
  precipitation a factor linear in elevation. Potential evapotranspiration has two temperature methods and three ways
  of giving it directly, and it is withdrawn in the order canopy → surface water → storage such as ponds → groundwater.
  Rain and snow are split linearly between 0 and 2 °C, and snow melts with a constant degree-day factor.
- Guides for use: calibrate the potential evapotranspiration of the temperature methods with `evap_kc`, and the
  degree-day factor against snow observations (in a trial calculation, changing the degree-day factor over
  3–5 mm/°C/day moves the melt-out by 12 days). Compared with observations in the mountains of the western US, the
  defaults melt too much snow in winter and the snowpack comes out too small; raise the melt threshold `snow_t_melt` in
  that case. For runs through the seasons give a daily-mean temperature series, and as the reference elevations of the
  elevation corrections give the elevation of the site where the temperature and the precipitation were measured.
- Limits: radiation, wind and humidity are not used, and rain and snow are split by air temperature alone.
  Evapotranspiration is drawn from the soil and groundwater under snow too, and evaporation from the wet canopy is not
  given a rate separate from the potential evapotranspiration. The degree-day factor does not change with the season,
  and temperature inversions cannot be represented.

**Contents**

1. [Rainfall interception](#1-rainfall-interception)
2. [Elevation corrections of temperature and precipitation](#2-elevation-corrections-of-temperature-and-precipitation)
3. [Potential evapotranspiration (Hamon and Thornthwaite)](#3-potential-evapotranspiration-hamon-and-thornthwaite)
4. [Degree-day snowpack and snowmelt](#4-degree-day-snowpack-and-snowmelt)
5. [Parameters and the basis of their defaults](#5-parameters-and-the-basis-of-their-defaults)
6. [Accuracy and limits](#6-accuracy-and-limits)
7. [Verification cases](#7-verification-cases)
8. [Changes that altered results (for comparing with earlier versions)](#8-changes-that-altered-results-for-comparing-with-earlier-versions)

## 1. Rainfall interception

![Cumulative curves of the three interception models and the time course of the initial-loss storage](../../figs/forcing_intercept_en.svg)

**Figure 1:** The three rainfall-interception models (values are examples for illustration). (a) Cumulative rain and
rain reaching the ground for one storm (no evaporation). The fixed ratio removes a constant fraction of the rain, the
initial loss the first rain up to the maximum storage, and the two ratios both (Kimura's separation of effective
rainfall by $`f_1`$ and $`R_{sa}`$ uses the same equations). (b) Time course of the initial loss ($`S_{\max}`$ = 2 mm;
evapotranspiration 3 mm/day). The first rain fills the storage, and after the rain evaporation restores the spare
capacity. In this trial calculation the interception is 2.73 mm in the first storm and 2.35 mm in the second: more
than $`S_{\max}`$ by the evaporation during the rain (which is stored again).

### Interception loss and canopy storage (general)

Part of the rain falling on vegetation is caught by leaves and branches and evaporates without reaching the ground
(interception loss). The rest reaches the ground as rain that passes through or drips from the canopy (throughfall)
and as rain running down the stems (stemflow). The interception loss is set by the amount of water the canopy can hold
(the canopy storage capacity) and by the evaporation from the wet canopy; the storage-type models of the Rutter and
Gash family represent this by a water balance of the canopy[^crockford00]. In the review of Crockford & Richardson,
the interception loss is 20–40 % of the rainfall for conifer forests, 10–25 % for broadleaf forests and 5–10 % for
grassland, and the canopy storage capacity is 0.3–3 mm[^crockford00].

Runoff computations also treat the first rain up to a certain amount as a loss (initial loss), or remove a constant
fraction of the rain. The storage function method of Japan separates the effective rainfall by letting only the
fraction $`f_1`$ (the primary runoff ratio) of the rain contribute to runoff until the cumulative rainfall reaches the
saturation rainfall $`R_{sa}`$, and all of it afterwards[^kimura1961]. On impervious urban surfaces, the water held in
depressions (depression storage) plays the same role as an initial loss; the customary values of SWMM are
1.3–2.5 mm[^rossman15].

### ENCflow equations: fixed ratio, initial loss and two ratios

Precipitation (after the elevation correction) is intercepted before it is split into rain and snow (snow is
intercepted by the same equations as rain).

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

This is the simplest form of the storage-type models above. Drip from the canopy (drainage) is not represented; rain
beyond a full storage passes through as it is. The storage decreases only by evaporation, whose computation is left to
the evapotranspiration module (the first stage of the order of withdrawal in §3; evapotranspiration through `fn_evap`
reduces the canopy water and restores capacity, and without it the spare capacity does not recover). The canopy
storage evaporates at the rate of the potential evapotranspiration (with `evap_kc` applied) during rain as well (the
part stored again after the storage is full in Figure 1(b)).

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
construction of this model. With the same equations, the separation of effective rainfall of the storage function
method is also represented by $`a_1 = 1 - f_1`$, $`S_{\max} = (1 - f_1) R_{sa}`$ and $`a_2 = 0`$ (the cumulative
rainfall needed to fill is $`S_{\max}/a_1 = R_{sa}`$). The capacity recovers only by evapotranspiration, so the
recovery between floods differs from Kimura's method, which counts $`R_{sa}`$ again for each flood.

### Using interception and its defaults

The defaults $`\alpha`$ = 0.15 and $`S_{\max}`$ = 1.5 mm are values in the broadleaf/mixed-forest range of the review
above, and they are comparable with the depression storage of impervious urban surfaces (1.3–2.5 mm). Guide values by
forest type and season are in the table of the chapter.

- Choose the fixed ratio to reduce the total of a storm by a constant fraction, and the initial loss to make the first
  rain less likely to reach the ground (Figure 1(a)). In the trial calculation of Figure 1(b), the interception of one
  storm is 1.2–1.4 times $`S_{\max}`$ even with the evaporation during the rain added (the longer the rain, the more
  the evaporation during it adds).
- To let the capacity of the initial loss recover between floods, use evapotranspiration (`fn_evap`) as well.
- In a catchment whose $`f_1`$ and $`R_{sa}`$ of the storage function method are known, the correspondence above
  replaces them by the two interception ratios.

## 2. Elevation corrections of temperature and precipitation

![Air temperature, snow fraction and precipitation factor with elevation](../../figs/forcing_elev_en.svg)

**Figure 2:** Air temperature, snow fraction and precipitation factor against elevation (an example of a uniform input
with the temperature lapse rate and the precipitation elevation gradient: 4 °C at the reference elevation of 500 m,
lapse rate 0.65 °C/100 m, precipitation increase 5 %/100 m, rain/snow thresholds 0 and 2 °C). (a) Air temperature
decreases linearly with elevation. (b) The snow fraction changes linearly between 0 °C and 2 °C, and the band of
mixed rain and snow is 2 °C ÷ 0.65 °C/100 m ≈ 310 m wide (808–1115 m in this example). (c) The precipitation factor is
linear in elevation and is applied before the split into rain and snow.

### Lapse rate and orographic precipitation (general)

Air temperature decreases with height. The International Standard Atmosphere (the U.S. Standard Atmosphere 1976 is the
same in the troposphere) sets the lapse rate of the troposphere at 6.5 °C/km (0.65 °C/100 m)[^ussa76]. This is a
conventional value representing an average state of the atmosphere; the lapse rate of the near-surface air
temperature along mountain slopes changes with season, time of day and terrain (about 0.5–0.7 °C/100 m over the
seasons; a rough guide without a source).

The rate at which precipitation increases with elevation (orographic precipitation) has no conventional value like
the standard atmosphere and differs greatly with region, season and wind direction (a general explanation without a
source).

### ENCflow equations: corrections of temperature and precipitation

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
also applies to maps).

The precipitation correction (`f_prec_lapse = 1`) converts `prec_lapse`
from %/100 m to 1/m and applies the following factor when precipitation is
updated, before interception:

```math
F_P = \max\!\left(0,\ 1 + \beta\,(z - z_{P,\mathrm{ref}})\right),
\qquad
\beta = \frac{\mathtt{prec\_lapse}}{10000}
```

with $`z_{P,\mathrm{ref}}`$ = `prec_zref` (required). A gradient of 10 %/100 m over
500 m gives a factor of 1.5; negative factors are clamped to 0. The
precipitation correction and the snow temperature use the ice-surface
elevation $`z + h_i`$ when a glacier is active; evapotranspiration uses
the ground elevation $`z`$.

### Using the elevation corrections

- As the reference elevations, give the elevation of the site where the uniform temperature and precipitation were
  measured. Neither reference elevation is derived from the terrain; the user gives both. A value derived from the
  terrain, such as the lowest elevation of the domain, would change when a run whose terrain changes by erosion,
  deposition or glaciers is restarted, and the restarted run would no longer agree with the uninterrupted one.
- The lapse rate can be taken directly from the temperatures and the elevation difference of two nearby stations
  (weather offices, AMeDAS and the like).
- The width of the band of mixed rain and snow is (`snow_t_rain` − `snow_t_snow`) ÷ lapse rate, about 310 m with the
  defaults (Figure 2). If the elevation range of the domain is larger than this width, the rain/snow boundary moving
  with elevation shows up.
- The precipitation increase rate is given data determined from observations for each region; the default is no
  correction (0). If distributed precipitation can be given, use it instead.

## 3. Potential evapotranspiration (Hamon and Thornthwaite)

![Seasonal potential evapotranspiration (Hamon, Thornthwaite, monthly; trial calculation)](../../figs/forcing_pet_en.svg)

**Figure 3:** Seasonal change of potential evapotranspiration (a trial calculation with an assumed daily mean
temperature at 36° N, mean 15 °C, amplitude 10.5 °C). (a) Potential evapotranspiration over a year. The Hamon formula
(mode 3) gives 887 mm a year and the Thornthwaite formula (mode 4) 808 mm; the July means are 4.6 and 5.0 mm/day and
the January means 0.9 and 0.2 mm/day. The monthly values (mode 2; an example given the monthly means of Hamon) are
constant within a month and step at the month boundaries. The grey dashed line is the default 3 mm/day of the
constant mode 1. (b) Potential evapotranspiration against temperature for a 12-hour day. Hamon is 0 below 0 °C and
Thornthwaite at or below 0 °C, and Hamon jumps to 0.80 mm/day at 0 °C. Thornthwaite switches to the high-temperature
form at 26.5 °C and above. (c) Seasonal change of day length by latitude.

### Potential evapotranspiration and temperature methods (general)

The rate of evapotranspiration when water is ample is called potential evapotranspiration. FAO-56 defines the
reference evapotranspiration $`ET_0`$ of a well-watered short grass and makes the Penman–Monteith equation the
standard method to compute it from weather observations; the equation uses radiation, air temperature, humidity and
wind speed. FAO-56 also gives rough ranges of $`ET_0`$: in humid and sub-humid temperate regions, 1–2 mm/day at a mean
daily temperature of about 10 °C, 2–4 mm/day at about 20 °C and 4–7 mm/day above 30 °C (it notes that the table shows
rough values and is not meant for direct use)[^allen98].

Temperature methods, which estimate it from air temperature and day length alone, can be used without observations
of radiation, humidity and wind. Hamon's method[^hamon61] estimates it from the saturation vapour density and the day
length, and Thornthwaite's method[^thornthwaite48] from a heat index built from the monthly normal temperatures and
from the day length. A study comparing six methods in the southeastern United States found the methods highly
correlated (correlation coefficients 0.85–1.00) but significantly different in value, especially among the
temperature methods (Thornthwaite, Hamon, Hargreaves–Samani), and recommended the Priestley–Taylor, Turc and Hamon
methods for regional use[^lu05].

In a trial calculation (the Hamon formula below, 12-hour day), 10, 20 and 30 °C give 1.6, 2.9 and 5.0 mm/day, within
the FAO-56 ranges of humid temperate regions above.

### ENCflow equations: five modes and the order of withdrawal

Modes 1 (constant), 2 (monthly) and 5 (time series) give the potential evapotranspiration
(PET) directly.
Modes 3 and 4 estimate the PET (mm/day) from the daylight hours $`N`$
(hours; solar declination by Cooper's approximation[^cooper69]) and the daily mean
temperature $`T`$ (°C):

```math
PET_{\text{Hamon}} =
\begin{cases}
0 & (T < 0)\\
0.1651\,\dfrac{N}{12}\,\dfrac{216.7\,e_s}{T + 273.3} & (T \ge 0)
\end{cases},
\qquad
e_s = 6.108\,\exp\!\left(\frac{17.27\,T}{T + 237.3}\right)\ [\mathrm{hPa}]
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
\quad
a = 6.75\times10^{-7}I^3 - 7.71\times10^{-5}I^2 + 1.792\times10^{-2}I + 0.49239
```

The saturation vapour pressure of the Hamon formula is the Tetens formula, and $`216.7\,e_s/(T + 273.3)`$ is the
saturated vapour density (g/m³). The form, the coefficient 0.1651 and PET = 0 below 0 °C follow the Hamon formula of
Appendix A of the comparison study above[^lu05] (the form they give as the method of Hamon[^hamon63]), with the first
power of the daylight ratio $`N/12`$. Across 0 °C the PET jumps from 0 to the formula value (0.80 mm/day for 12
daylight hours). The comparison study multiplies by the coefficient KPEC = 1.2, while ENCflow leaves the coefficient to
`evap_kc` (default 1; `evap_kc` = 1.2 gives the same values). Hamon's 1961 paper[^hamon61] gives a different form,
proportional to the square of the daylight hours (according to its abstract), and formulas of this form are also in
use (for example the NCL function refevt_hamon[^nclhamon]). The ratio of the two is inversely proportional to the
daylight hours (the implemented formula gives relatively larger values in short winter days and at high latitudes).
When comparing with Hamon values of other models or papers, check which form they use.

The Thornthwaite formula divides the monthly value $`E`$ (mm/month) for a 30-day month of 12-hour days by 30 for a
daily rate, and a daily temperature is put into the monthly formula. At 26.5 °C and above it uses the high-temperature
form of Willmott et al.[^willmott85] (independent of $`I`$). The two forms do not join at 26.5 °C, and the monthly value
jumps by +0.7 to +3.4 mm/month for $`I`$ = 25 to 150 (+1.9 mm/month, +1.4 %, for $`I`$ = 74.6). The high-temperature
form is largest at 37.5 °C (188.5 mm/month), and at higher temperatures PET falls as the temperature rises. Above
58.4 °C it becomes negative, so it is stopped at 0 (a safeguard of our own; developer.md §27.5). If all the normal
temperatures `temp_normal` are 0 °C or below, $`I = 0`$ and the run stops at start-up (use mode 3).

Modes 3 and 4 evaluate the PET of a day from the temperature at the start of that calendar day and keep it constant
within the day (a daily-mean temperature series is recommended). The monthly values of mode 2 are constant within a
month and switch at the month boundary. Modes 2 to 4 judge the change of calendar day at the end time of the step, so
the one step just before a day boundary already takes the value of the new day (a difference of $`\Delta t/86400`$ of
one day's evaporation per boundary; developer.md §27.4). Mode 5 is evaluated by linear interpolation every step.

**Order of withdrawal.** The PET is multiplied by `evap_kc`, converted from
mm/day to m/s, and each step withdraws the depth $`PET\,\Delta t`$ in the
order **canopy water (storage-type interception only) → surface water
$`h`$ → storage $`h_{rs}`$ (ponds and dam/lake capture cells) → groundwater
$`h_g`$**. Each withdrawal is capped by the available water and only the
remaining demand passes to the next store. The only reduction by dryness is
`evap_hglim` at the groundwater stage (below), and there is no sublimation from
SWE. The withdrawal goes in the same order under snow (a simplification of our
own that does not look at the snow water equivalent; on days with a positive PET
the soil and groundwater under the snow keep drying. The PET is positive whatever
the temperature in modes 1, 2 and 5, and on days at about 0 °C or above in modes
3 and 4).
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

**The storage stage (ponds and dam/lake capture cells).** The remaining demand is drawn from the storage
depth $`h_{rs}`$, and here too the demand passed on is reduced only by the volume removed. The water of a pond on a
channel-width cell sits on the channel's plan area (its volume is $`g_v\,w_{\mathrm{frac}}\,A\,h_{rs}`$), so lowering
the storage depth by $`w`$ reduces the demand by $`w \times`$ wfrac. Where the channel holds water and the
storage and the groundwater suffice, the stages carry the following shares of the demand (surface water, pond
and groundwater, in this order; the sum is 1):

```math
w_{\mathrm{frac}} + w_{\mathrm{frac}}\,(1 - w_{\mathrm{frac}}) + (1 - w_{\mathrm{frac}})^2 = 1
```

With wfrac = 0.2 they are 0.20, 0.16 and 0.64. The storage is not treated as lying below the water surface, so
part of the demand of the land part is drawn from a full pond even when channel water covers it (a
simplification of our own; the total does not change, only the split between the pond and the groundwater;
developer.md §218). Dams and lakes cannot be placed on channel-width cells.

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

For contrast, the EVT package of MODFLOW[^harbaugh05] reduces the rate linearly
with the depth of the water table (the extinction depth). In ENCflow the
Green-Ampt infiltration reads $`h_g`$ as "water that has soaked in from the
top" and the lateral flow as "a water table from the bottom", so a form that
uses depth is not adopted (developer.md §27.2).

### Using evapotranspiration and its defaults

- The mode-1 default of 3 mm/day is in the middle of $`ET_0`$ (2–4 mm/day as a rough guide of FAO-56) in humid
  temperate regions in a season with a mean daily temperature of about 20 °C. Use modes 2–4 for runs spanning seasons
  (monthly values, latitude and normal temperatures are given data and have no default).
- Modes 3 and 4 are simple methods without radiation, wind or humidity, so match them to the water balance (annual
  runoff and the like) with `evap_kc`. For the same temperatures, Hamon and Thornthwaite differ by about 10 % over a
  year (887 and 808 mm in the trial calculation of Figure 3), and their ratio in winter differs much more.
- If a potential evapotranspiration from observations or from another estimate (such as Penman–Monteith) is
  available, give it directly as monthly values (mode 2) or as a time series (mode 5).
- $`h_{lim}`$ can be estimated as $`(1-p)\,TAW`$ from the total available water of the root zone
  $`TAW = 1000(\theta_{FC} - \theta_{WP})Z_r`$ (mm; $`\theta_{FC}`$ and $`\theta_{WP}`$ are the volumetric water
  contents at field capacity and wilting point, $`Z_r`$ the rooting depth in m) and the depletion fraction $`p`$
  (around 0.5 for many crops)[^allen98]. However, $`h_g`$ in ENCflow is the storage of the whole layer 1 without a
  vertical distribution, so $`h_{lim}`$ does not represent the rooting depth or the water retention of the soil
  directly. Nor can it represent a state in which only the surface layer is wet just after rain, or the difference
  between evaporation from bare soil and transpiration by plants. Treat it as a value to calibrate, for example
  against observed dry-season discharges (no default; without it there is no reduction, i.e. the supply limit only).

## 4. Degree-day snowpack and snowmelt

![Seasonal snow water equivalent by the degree-day method (trial calculation)](../../figs/forcing_snow_en.svg)

**Figure 4:** Snow water equivalent by the degree-day method (a trial calculation with an assumed daily mean
temperature and daily precipitation for a snowy mountain site). (a) Daily mean temperature, (b) daily precipitation
and its split into rain and snow (of the 870 mm of precipitation from November to May, 562 mm is snow), (c) snow water
equivalent. With degree-day factors of 3, 4 and 5 mm/°C/day, the maximum snow water equivalent on 16 March is 415, 387
and 359 mm, and the melt-out is on 3 May, 25 April and 21 April, 12 days apart.

### The rain–snow transition and the degree-day method (general)

Whether precipitation reaching the ground is rain or snow depends not only on the air temperature near the ground but
also on humidity. In Northern Hemisphere observations, the near-surface air temperature at which rain and snow are
equally likely averages 1.0 °C, lies between −0.4 and 2.4 °C at 95 % of the stations, and is 0.7 °C at 90–100 %
relative humidity and 4.5 °C at 40–50 %. Many land surface models split rain and snow by a uniform air-temperature
threshold, but the choice of the threshold is a large source of uncertainty in the computed snowfall[^jennings18].

The degree-day method takes the melt rate as proportional to the excess of air temperature over a threshold; the
factor of proportionality is called the degree-day factor. It is a simple method that folds the melt by radiation,
wind and rain into the factor, yet at the catchment scale it is said to perform as well as energy-balance models and
often better. The degree-day factor varies with place and season; for snow it is smaller under forest and larger in
the open[^hock03]. In a Japanese example, a study on predicting snowmelt runoff from precipitation and air temperature
alone took 0.18 mm/°C/h, counted with hourly temperatures, as the melt factor of a whole basin[^sakai93].

Degree-day factors derived from a US network that weighs the snow every day grow as the melt season advances. The mean of
87 stations in the southern Rocky Mountains rises from 0.5 mm/°C/day in early March to 2.8 mm/°C/day in late June; the
reasons given are more solar radiation and more radiation from the atmosphere, a lower reflectivity of the snow surface,
and a snowpack that comes closer to 0 °C throughout[^fassnacht17]. The mean of 7 stations in the upper Rio Grande is
4.3 mm/°C/day (2.9–5.9 depending on the station), and at the 4 stations with the densest forest the factor grew from day
to day[^dewalle02]. The handbook of the US Department of Agriculture gives 1.6–6.0 mm/°C/day as typical values and
2.74 mm/°C/day as the value often used when there is no other information, with 0 °C as the usual temperature at which
melt starts[^nrcs04].

### ENCflow equations: rain–snow split and melt

Post-interception precipitation is partitioned into rain and snow and the
snow accumulates as snow water equivalent SWE. At $`T \le`$ `snow_t_snow` it
is all snow, at $`T \ge`$ `snow_t_rain` all rain, with a linear mixture
between (require `snow_t_rain ≥ snow_t_snow`; if equal, that temperature
and below give all snow and above it all rain). Only the liquid part reaches the surface as
rainfall. The air temperature is evaluated at the ice-surface elevation when a glacier is active (§2).

After adding the snowfall, the melt of a step (mm; $`\Delta t`$ in seconds)
is capped by the available SWE:

```math
\Delta W_{\mathrm{melt}} = \min\left(\mathrm{SWE},\
\mathtt{snow\_ddf}\,\max(T - \mathtt{snow\_t\_melt},\,0)\,
\frac{\Delta t}{86400}\right)
```

The melt is converted to metres and added directly to the surface water $`h`$ with
the area conversion for void fraction and active channel width (it is not
included in the rainfall intensity `pre`). For example, `snow_ddf` = 4, a
temperature 3 °C above the melt threshold and $`\Delta t`$ = 3600 s give a
melt demand of 0.5 mm; if only 0.2 mm of SWE is available, 0.2 mm melts.
Refreezing, rain retention within the snow and sublimation are not
represented.

### Using snowpack and snowmelt and their defaults

- The default `snow_ddf` = 4 mm/°C/day is in the middle of Hock's compilation (mostly 2.5–6 for snow) and close to
  4.3 mm/°C/day, 24 times the 0.18 mm/°C/h of the Japanese example above. A factor counted with hourly temperatures,
  however, does not equal a degree-day factor counted with daily mean temperatures even when multiplied by 24 (when
  the temperature varies within the day, there are melting hours even on days whose mean is below the threshold, so
  the degree-day factor that represents the same melt is larger than 24 times the hourly one). The range
  3–5 mm/°C/day used in Japanese mountain basins is a rough guide without a source.
- Calibrate the degree-day factor against snow-depth gauges or the waxing and waning of the satellite-derived
  snow-covered area. In the trial calculation (Figure 4), a difference of 3–5 mm/°C/day changes the melt-out by
  12 days and the maximum snow water equivalent by 56 mm.
- With the defaults, too much snow can melt in winter and the snowpack come out too small. Compared with ten years of
  observations at 33 stations in the mountains of the western US, the annual maximum of the snow water equivalent is 0.69
  times the observed one (median) and the snow is gone 16 days too early (example
  [snowpack_snotel](../../../examples/snowpack_snotel/en/README.md)). The degree-day factor derived from the observed loss
  of snow grows from 0.05 in December to 4.0 mm/°C/day in July, so the constant 4 mm/°C/day is the value at the end of the
  melt season.
- Set the degree-day factor by the speed of melting in spring, and reduce excess melt in winter by raising the melt
  threshold `snow_t_melt`: a higher threshold reduces the melt by a larger share on cooler days. In the same comparison a
  threshold of 2 °C gives an annual maximum of 0.87 times the observed one, a difference of 1 day in the day the snow is
  gone, and 0.97 times the observed largest 7-day melt of the year. Lowering the degree-day factor to 2 mm/°C/day brings
  the 7-day melt down to 0.71 times the observed one, which underestimates snowmelt floods.
- No single set of coefficients fits everywhere. With the threshold of 2 °C, 7 of the 33 stations become worse than with
  the defaults. Check the coefficients with snow observations nearby.
- The default rain/snow thresholds of 0 and 2 °C bracket the Northern Hemisphere mean of 1.0 °C above. In dry regions
  the temperature at which rain and snow are equally likely is higher (4.5 °C at 40–50 % relative humidity), so
  consider raising the thresholds. In the comparison above, half of the precipitation stays as snow at 1.0 °C at 31
  stations, and at 0.0 °C at the 2 stations with winter temperatures around 0 °C and much precipitation. These 2 agree
  much better when the thresholds are lowered to −1 and 1 °C.

## 5. Parameters and the basis of their defaults

The labels in the Basis column are explained in [How to read the basis of a default](../users_guide.md#how-to-read-the-basis-of-a-default).

| Parameter | Default | Meaning | Basis |
|---|---:|---|---|
| dt_prupdate | 1 min | update interval of the precipitation series | **numerical** when the time step is longer than 1 minute, the series is updated every step |
| dt_maplist | 60 min | time interval of the distribution files | **given** give the interval of the files; the default assumes hourly rainfall maps |
| runoff_rate | 1 | runoff rate | **method** losses are not subtracted all at once by a runoff rate (represent them with the interception, infiltration and other models) |
| ic_alpha | 0.15 | fixed interception ratio $`\alpha`$ | **literature value** interception loss 10–25 % of broadleaf and mixed forests[^crockford00] |
| ic_smax_mm | 1.5 mm | maximum storage $`S_{\max}`$ of the initial loss | **literature value** canopy storage 0.3–3 mm[^crockford00]; comparable with the urban depression storage 1.3–2.5 mm[^rossman15] |
| ic_alpha_fill | 1 | interception ratio until full $`a_1`$ (0 < $`a_1`$ ≤ 1; two ratios only when given) | **method** 1 is the usual initial loss |
| ic_alpha_full | 0 | interception ratio after full $`a_2`$ (0 ≤ $`a_2`$ ≤ 1) | **method** 0 passes everything after full (the usual initial loss) |
| temp_lapse | 0.65 °C/100 m | temperature lapse rate | **customary value** tropospheric lapse rate of the standard atmosphere, 6.5 °C/km[^ussa76] |
| prec_lapse | 0 | precipitation gradient | **given** no correction by default |
| dt_tempmap_c | 1 day | time interval of the temperature distribution files | **given** give the interval of the files; the default assumes daily temperature maps |
| evap0 | 3 mm/day | constant PET | **literature value** middle of $`ET_0`$ 2–4 in humid and sub-humid temperate regions at a mean daily temperature of about 20 °C[^allen98] |
| evap_kc | 1 | PET conversion coefficient | **calibration** plays the role of a pan or crop coefficient |
| evap_hglim | none (no reduction when unspecified) | subsurface storage $`h_{lim}`$ below which the dryness of the soil reduces evapotranspiration | **given and calibration** start from $`(1-p)\,TAW`$[^allen98] and calibrate against observed dry-season discharges |
| snow_t_snow / snow_t_rain | 0 / 2 °C | rain/snow thresholds | **customary value** a range bracketing the Northern Hemisphere mean of 1.0 °C of the temperature at which rain and snow are equally likely[^jennings18] |
| snow_t_melt | 0 °C | melt threshold | **customary value** standard of the degree-day method[^nrcs04]; 2 °C agrees better with observations in the mountains of the western US (§4) |
| snow_ddf | 4 mm/°C/day | degree-day factor | **literature value** middle of 2.5–6 for snow[^hock03]; close to a Japanese basin example (0.18 mm/°C/h)[^sakai93]; large for winter (§4) |

**Where to look when revising the defaults**

- Interception ratio and canopy storage vary with the forest type
  (conifer / broadleaf / leafless season); the review by Crockford &
  Richardson[^crockford00] gives ranges by type.
- The lapse rate can be taken directly from two nearby weather stations
  at different elevations (about 0.5–0.7 °C/100 m over the seasons; a rough guide without a source).
- Set the constant PET from FAO-56[^allen98] Penman–Monteith evaluated with
  monthly climate; when using Hamon or Thornthwaite (§3), adjust evap_kc to
  close the water balance (annual runoff).
- The degree-day factor is usually calibrated against snow-depth gauges or
  the satellite-derived snow-covered area; Hock's review[^hock03] compiles
  values by region. When too much snow melts in winter, raise the melt threshold `snow_t_melt` (§4).
- Raise the rain/snow thresholds in regions with low humidity (§4).

## 6. Accuracy and limits

**Evapotranspiration**

- The temperature methods (modes 3 and 4) use no radiation, wind or humidity, and for the same temperatures the
  methods give very different values (§3). Do not trust the magnitude of their values until `evap_kc` has been matched
  to the water balance.
- In modes 1–4 the PET is evaluated once a day (in modes 3 and 4 from the temperature at the start of the calendar
  day), and the change within the day (large by day, small at night) is not represented.
- The Hamon and Thornthwaite formulas are discontinuous at their switches. The Hamon formula is 0 below 0 °C and jumps
  to the formula value at 0 °C. The Thornthwaite formula jumps a little where it switches to the high-temperature form
  at 26.5 °C, and above 37.5 °C its value falls as the temperature rises (0 above 58.4 °C). The Thornthwaite formula
  and its high-temperature form are formulas for the monthly mean temperature, and ENCflow puts in the temperature at
  the start of the calendar day as it is. Daily temperatures swing more than the monthly mean, so they cross the
  switches more easily and also reach the side above 37.5 °C more easily.
- It is drawn from the soil and groundwater under snow too (the snow water equivalent is not looked at). In modes 1,
  2 and 5, which give the PET directly, whatever the temperature, and in modes 3 and 4 on days at about 0 °C or above,
  the soil and groundwater keep drying through the snow season.
- The reduction at the groundwater stage is set by the storage $`h_g`$ of layer 1 alone; the rooting depth, the water
  of each soil layer and the difference between evaporation from bare soil and transpiration by plants are not
  represented. Sublimation from snow and evaporation from sea cells are not computed.

**Interception**

- The fixed ratio stores no water on the canopy, and the initial loss is the simplest form of canopy storage.
- Evaporation from the wet canopy is not given a rate separate from the potential evapotranspiration (it evaporates at
  the rate of the potential evapotranspiration during rain as well).
- Drip from the canopy is not represented; rain beyond a full storage passes through as it is. Snow is intercepted by
  the same equations as rain (there is no separate model for snow interception).
- The capacity of the initial loss (the spare capacity of the canopy) recovers only by evapotranspiration, and does not
  recover without evapotranspiration (the treatment between floods differs from the separation of the storage function
  method, which counts again for each flood).

**Elevation corrections of temperature and precipitation**

- The lapse rate is constant over the domain and does not change with season or time of day; temperature inversions
  (warmer air higher up) and the differences by the aspect of slopes (insolation) cannot be represented (when needed,
  make a temperature distribution in preprocessing and give it).
- The precipitation factor is linear in elevation; distributions with a maximum at middle elevations or with less on
  the lee side of mountains cannot be represented. If distributed precipitation can be given, use it instead.

**Snowpack and snowmelt**

- Rain and snow are split by air temperature alone, without humidity (as the general part of §4 shows, humidity moves
  the transition temperature by several °C).
- The degree-day factor is constant over the whole domain and period (the difference between forest and open land and
  the increase late in the melt season are given as averages over the period and the area). With a value that fits the
  speed of melting in spring, too much snow tends to melt in winter and the snowpack to come out too small (the comparison
  with observations in §4).
- Melt by the heat of rain, retention and refreezing of water in the snowpack, sublimation and redistribution of snow
  by wind (drifts) are not represented. Meltwater is added to the surface water without the delay of passing through the
  snowpack.

**What is verified**: test/meteo and test/petmelt (§7) check the transcription of the equations (coefficients, units,
calendar, evaluation times). The periods in which the Hamon and Thornthwaite formulas are checked are March at 35° N in
test/petmelt (for Thornthwaite also the heat of July), and in test/meteo a year at 36° N (Hamon), a year at 43° N
(Thornthwaite) and 4 days of January at 43° N (Hamon). How well the equations fit reality has been compared only for the
snow water equivalent at 33 stations in the mountains of the western US (daily values of ten years; example
[snowpack_snotel](../../../examples/snowpack_snotel/en/README.md), §4). Snow in Japan, snowmelt runoff and
evapotranspiration have not been compared with observations, and the examples that use them are idealized settings.

## 7. Verification cases

- [test/prmap](../../../test/prmap/en/README.md): the time handling of precipitation (the unit and interval of distribution files, holding between the `dt_prupdate` updates, the last time of a series, save → restart in the middle of a frame and between updates) and the runoff rate, checked by the depth in a flat closed domain equalling the accumulated rain. It also checks that, with rainfall maps and the fixed interception rate, interception is applied only once, when the map is rebuilt (Log.txt bit-identical to the configuration with runoff rate 0.75), that distributed rain is placed only on land cells, and the checks of distribution values.
- [test/chichibu_icmap](../../../test/chichibu_icmap/en/README.md): regression of distributing a fixed-interception-ratio file to the bands on real terrain, and the water balance of the total rain after interception.
- [test/icevap](../../../test/icevap/en/README.md): equivalence of minimal input and explicitly specified defaults for fixed-rate interception, initial loss and constant evapotranspiration.
- [test/sfzone](../../../test/sfzone/en/README.md): the effective rainfall through the two interception ratios of the initial loss (Kimura's f1 and R_sa, and a fixed interception ratio after the initial loss) and through the fixed interception rate agrees with the closed form $`(1 - a_1)\min(R, R_f) + (1 - a_2)\max(R - R_f, 0)`$ (the fixed rate as $`a_1 = a_2 = \alpha`$); maps of the interception ratios and the maximum storage are bit-identical to the same uniform values; save → restart while the canopy storage is filling; stop when the save lacks the canopy storage file.
- [test/evapdry](../../../test/evapdry/en/README.md): reduction by the dryness of the soil. In a flat closed domain, the subsurface storage after rain matches the analytical solution of $`dh_g/dt = -E\min(1, h_g/h_{lim})`$ to rounding.
- [test/meteo](../../../test/meteo/en/README.md): compares the equations of §2–§4 (elevation correction, maps and offset of temperature, elevation factor of precipitation, Hamon, Thornthwaite and monthly potential evapotranspiration with the calendar, linear rain–snow mixture, degree-day snowmelt) with values solved in Python by the same procedure as ENCflow. It also shows unfavourable points, such as pet_ref being the value at the temperature of the reference elevation when temperature is corrected for elevation.
- [test/petmelt](../../../test/petmelt/en/README.md): potential evapotranspiration by the Hamon and Thornthwaite formulas and by monthly values (§3), and degree-day snowmelt (§4). In a flat closed domain the depth and the snow water equivalent match, within rounding, the accumulation by the rule that evaluates the calendar day and the temperature at the end time of the step, and their deviation from the continuously evaluated solution stays within a bound proportional to $`\Delta t`$. It also checks which side is used on days that start exactly at a switch of the formulas (0 °C for Hamon, 26.5 °C for Thornthwaite), the high-temperature form of Thornthwaite and its stop at 0 above 58.4 °C.
- [test/gwwidth](../../../test/gwwidth/en/README.md), [test/gwsect](../../../test/gwsect/en/README.md): the increase of evapotranspiration on cells with a river width or a section shape σ (the surface-water stage of §3) equals PET × area × time. gwwidth also checks ponds on channel-width cells (the storage stage) with the same criteria and the total water.
- [test/wqsalt](../../../test/wqsalt/en/README.md): the time-series input of the potential evapotranspiration (mode 5) repeated by the cyclic forcing; the cumulative evaporation matches the integral at the end of each cycle.
- [test/bmi_vars](../../../test/bmi_vars/en/README.md): at or below the snow threshold, all precipitation becomes snow and the snow water equivalent grows by PΔt per step (the all-snow side of §4).
- [test/glacier](../../../test/glacier/en/README.md): the cirque-formation configurations use the temperature lapse rate together with the precipitation elevation gradient (a check that it runs, not a check of the values of the formulas of §2).
- [test/frost](../../../test/frost/en/README.md): comparison with analytical values for the freezing index and infiltration suppression under constant air temperature.
- [test/chichibu](../../../test/chichibu/en/README.md): regression case of uniform rainfall on a real-terrain catchment.

## 8. Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. As a guide when comparing with
results run earlier, the main changes in the meteorological forcing chapter are listed (newest first). "Settings
that reproduce earlier results" state the defaults before that date explicitly; changes with an empty cell cannot be
undone by settings. The development record (developer.md) is in Japanese.

| Date | What changed | Effect on the results | Settings that reproduce earlier results | Development record |
|---|---|---|---|---|
| 2026-12-24 | For ponds on cells with a river width (`fn_width`), the water taken at the storage stage is converted by the volume over the channel's plan area to a depth of the cell before being passed on, and the storage `S`, `S_surf` on the screen and in Log.txt and `ev_pond_m3` in `evap.csv` count the same volume ([§3](#3-potential-evapotranspiration-hamon-and-thornthwaite)) | Runs that combine ponds on channel-width cells with evapotranspiration and groundwater. Before, while such a pond held water, the land part of its cell did not evaporate from the groundwater and evapotranspiration was too small (by 3.5 % in the pond configuration of test/gwwidth). `S`, `S_surf` and `ev_pond_m3` of ponds on channel-width cells left out the share of the width and counted too much (5 times for a 2 m width on a 10 m grid). The intake and withdrawal of the ponds and the water-quality calculation are unchanged | | §218 |
| 2026-12-23 | The NaN checks of distribution files also work in the `OPT = fast` builds of gfortran and LLVM Flang ([precipitation](forcing.md#precipitation-list_precip), [interception](forcing.md#rainfall-interception-list_intercept) and [meteorological forcing field](forcing.md#meteorological-forcing-field-list_meteo) in the chapter) | Runs of an `OPT = fast` build with rainfall, interception or temperature distributions that have NaN on land cells. Before, the NaN was missed (by gfortran in every distribution, by LLVM Flang 20.1 in the distributions of the fixed interception ratio and of the maximum storage of the initial loss), and the amount of water became NaN or a different value without any warning (now, as in the default build, NaN of rainfall is set to 0 with the count shown, and NaN of interception and temperature stops the run). Results of the default build do not change | | §169.8 |
| 2026-12-22 | Potential evapotranspiration by the Hamon formula (`f_evmodel = 3`) is 0 below 0 °C, and the Thornthwaite formula (`f_evmodel = 4`) uses the high-temperature form of Willmott et al. at 26.5 °C and above ([§3](#3-potential-evapotranspiration-hamon-and-thornthwaite)) | Runs with the Hamon formula that have calendar days starting below 0 °C (before, those days also evaporated at the formula value), and runs with the Thornthwaite formula that have days at 26.5 °C or above (before, the form below 26.5 °C was used as is, and the larger the heat index $`I`$, the larger the values at high temperatures; the new values are 13.5 % smaller at 35 °C for $`I`$ = 74.6 and 15 % smaller at 30 °C for $`I`$ = 125) | | §27.5 |
| 2026-12-22 | With `f_temp_lapse = 1` or `f_prec_lapse = 1`, the reference elevations `temp_zref` and `prec_zref` are required, and a run without them stops at start-up ([meteorological forcing field in the chapter](forcing.md#meteorological-forcing-field-list_meteo)) | Runs that omitted a reference elevation stop. Before, the default was the lowest elevation of the cells of the computational domain (sea included), and a restart of a run whose terrain changes took the lowest elevation at the restart time | Give the omitted reference elevation the lowest initial elevation of the cells of the computational domain (m) | §200.2 |
| 2026-12-22 | NaN on land cells of distribution files is set to 0 (also for `prtype` = 3), and negative values stop the run. Each frame of `prtype` = 3 is read at the time it is used, only over the rank's own part, and bil is read with the type of its header .hdr when there is one ([precipitation in the chapter](forcing.md#precipitation-list_precip)) | Runs with distributions that have NaN or negative values on land cells (before, NaN of `prtype` = 3 turned the water of the domain into NaN and negative values became negative rain; now negative values stop the run), and `prtype` = 3 series of bil whose .hdr gives a type other than 4-byte reals (before, they were read as 4-byte reals without looking at the .hdr) | | §200.2 |
| 2026-12-22 | The rain of `prtype` = 3 is placed only on land cells, as for `prtype` = 1, 2 ([precipitation in the chapter](forcing.md#precipitation-list_precip)) | In `prtype` = 3 runs, the output Pr on sea and outside cells (before, the values of the file, including missing values filling the sea and NaN) and the rainfall accumulation of dissolution that reads the rain on sea cells. The water of land cells does not change | | §200.2 |
| 2026-12-22 | Wrong inputs stop at start-up: skipped indices, negative or forgotten values and backward times in the precipitation series `prval`, a negative `runoff_rate`, NaN in the interception distributions, air temperatures below absolute zero, and a restart without snow while `snow.dat` remains ([precipitation](forcing.md#precipitation-list_precip), [interception](forcing.md#rainfall-interception-list_intercept) and [output and monitoring](forcing.md#output-and-monitoring) in the chapter) | Runs with such inputs stop. Before, the interpolation of the series broke, a negative `runoff_rate` was rounded to 0 and the rain vanished, NaN in the interception distributions slipped through the range check, missing values of air temperature were used as temperatures and changed evapotranspiration and snow, and the saved snow water equivalent was dropped | | §200.2 |
| 2026-12-21 | The value of a precipitation time series (`prval`; intensity for `prtype` = 1, multiplier for `prtype` = 2) exactly at its last time is its last value ([precipitation in the chapter](forcing.md#precipitation-list_precip)) | Runs whose series ends exactly at the time of a precipitation update (every `dt_prupdate`) with a last value other than 0. Before, the value at that time was 0, and the rain (the multiplier for `prtype` = 2) from that update to the next was 0 (in the three configurations of test/glacier, the last time of the series, 1 day, coincides with the end of the run, and the last step of 30 s had no precipitation) | | §88.6 |
| 2026-12-21 | At the start of a restart (`f_state_restore = 1`), the precipitation (`prtype` = 1, 2) is built at the time of the last update ([restart chapter](restart.md#agreement-with-an-uninterrupted-run)) | Restarts of runs whose saved time is not a `dt_prupdate` update boundary (when the precipitation changes with time). Before, it was built again at the time of the restart and kept until the next update, so the run differed from an uninterrupted run | | §7.8 |
| 2026-11-04 | On cells with a river width (`fn_width`) or a section shape σ, the water taken at the surface-water stage is converted by volume to a depth of the cell before being passed on (the evapotranspiration of the land part and the banks is drawn from the storage and groundwater; [§3](#3-potential-evapotranspiration-hamon-and-thornthwaite)) | Runs combining evapotranspiration with river widths or section shapes. Before, while the channel held water, the land part and the banks did not evaporate and evapotranspiration was too small (by 6.9, 7.3 and 6.3 % in the configurations of test/gwwidth and gwsect; the total water was conserved) | | §27.1 |
| 2026-10-29 | The runoff rate `runoff_rate` scales both the precipitation intensity passed to the water budget and the output Pr, whatever the `prtype`, and the output Pr is the precipitation entering the water budget in mm/h ([precipitation in the chapter](forcing.md#precipitation-list_precip)) | Runs with `runoff_rate` other than 1, and runs with `prtype` = 3 that output the precipitation intensity (`f_out_pre = 1`). Before, with `prtype` = 1, 2 it scaled only the output Pr and did not affect the water budget, and with `prtype` = 3 it scaled only the water budget and the output Pr stayed at the values of the file (not in mm/h unless `dt_mapunit` was 60 min) |  | §88.5 |
| 2026-10-27 | The times of distributed files are corrected: the value of `dt_mapunit` is read in minutes (before, in seconds), `dt_mapunit_c` takes effect, and `dt_maplist_c` sets the frame interval and the accumulation time. The frames of `prtype` = 3 switch at the steps of the `dt_maplist` boundaries ([precipitation in the chapter](forcing.md#precipitation-list_precip)) | Runs that give `dt_mapunit`, `dt_mapunit_c` or `dt_maplist_c` (`prtype` = 2, 3), and runs with `prtype` = 3 in which the number of steps of `dt_maplist` is not a multiple of that of `dt_prupdate` (default 1 min). Before, `dt_mapunit = 60` gave 60 times the rain, `dt_maplist_c` gave 1/60 of the rain, and `dt_mapunit_c` had no effect. The frames switched only at the common multiples of the two (with dt = 7 s and `dt_maplist` = 60 min, the hourly switch came about every 9 hours) |  | §88.2, §88.4 |

The § numbers of the development record are sections of docs/developer.md.

## References

[^crockford00]: Crockford, R. H. and Richardson, D. P. (2000): Partitioning of rainfall into throughfall, stemflow and interception: effect of forest type, ground cover and climate. *Hydrol. Process.*, 14, 2903–2920. (The ranges quoted in the text were taken down during development; the text has not been checked.)
[^rossman15]: Rossman, L. A. (2015): Storm Water Management Model User's Manual Version 5.1. US EPA, EPA/600/R-14/413b. (customary depression storage)
[^ussa76]: NOAA, NASA and USAF (1976): U.S. Standard Atmosphere, 1976. NOAA-S/T 76-1562, U.S. Government Printing Office, Washington, D.C. (Tropospheric lapse rate 6.5 K/km. The bibliography is from web search results; the text has not been checked.)
[^hamon61]: Hamon, W. R. (1961): Estimating potential evapotranspiration. *J. Hydraul. Div. ASCE*, 87(HY3), 107–120. (The form is from the abstract, seen in search results; the text and the coefficient were not consulted.)
[^lu05]: Lu, J., Sun, G., McNulty, S. G. and Amatya, D. M. (2005): A comparison of six potential evapotranspiration methods for regional use in the southeastern United States. *J. Am. Water Resour. Assoc.*, 41(3), 621–633. (Checked in the Hamon formula of Appendix A and its zero below 0 °C; the results of the comparison of the six methods are from the abstract.)
[^hamon63]: Hamon, W. R. (1963): Computation of direct runoff amounts from storm rainfall. *Int. Assoc. Sci. Hydrol. Publ.*, 63, 52–62. (Bibliographic data from the reference list of Lu et al. 2005; the text was not consulted.)
[^cooper69]: Cooper, P. I. (1969): The absorption of radiation in solar stills. *Solar Energy*, 12(3), 333–346. (The text was not consulted.)
[^nclhamon]: NCAR Command Language: refevt_hamon (description of the function for Hamon's potential evapotranspiration). https://www.ncl.ucar.edu/Document/Functions/Crop/refevt_hamon.shtml
[^thornthwaite48]: Thornthwaite, C. W. (1948): An approach toward a rational classification of climate. *Geogr. Rev.*, 38, 55–94.
[^willmott85]: Willmott, C. J., Rowe, C. M. and Mintz, Y. (1985): Climatology of the terrestrial seasonal water cycle. *J. Climatol.*, 5, 589–606. (The high-temperature form, the switches at 26.5 °C and 0 °C, and the statement that the computations are made daily were checked in the manuscript included in NASA report N84-17729, the final report of NASA grant NAG 5-107, 1984; the published version was not consulted.)
[^allen98]: Allen, R. G., Pereira, L. S., Raes, D. and Smith, M. (1998): Crop Evapotranspiration: Guidelines for Computing Crop Water Requirements. *FAO Irrigation and Drainage Paper*, 56. (The ranges of $`ET_0`$ by region were checked against Table 2 of Chapter 1 on the FAO web edition.)
[^jennings18]: Jennings, K. S., Winchell, T. S., Livneh, B. and Molotch, N. P. (2018): Spatial variation of the rain–snow temperature threshold across the Northern Hemisphere. *Nat. Commun.*, 9, 1148. (The values were checked against the abstract and the results section.)
[^hock03]: Hock, R. (2003): Temperature index melt modelling in mountain areas. *J. Hydrol.*, 282, 104–115. (The abstract is from web search results; the values of the compilation of degree-day factors have not been checked against the text.)
[^sakai93]: Sakai, S. (principal investigator, Iwate University) (FY1992–1993): Improving the accuracy and the practical use of a snowmelt runoff prediction model using only precipitation and air temperature (in Japanese: 降水量と気温のみを用いた融雪流出予測モデルの精度向上と実用化に関する研究). Summary of research results of a Grant-in-Aid for Scientific Research (project number 04650449). https://kaken.nii.ac.jp/grant/KAKENHI-PROJECT-04650449/ (Checked against the summary of research results, which does not name the basin.)
[^fassnacht17]: Fassnacht, S. R., López-Moreno, J. I., Ma, C., Weber, A. N., Pfohl, A. K. D., Kampf, S. K. and Kappas, M. (2017): Spatio-temporal snowmelt variability across the headwaters of the Southern Rocky Mountains. *Frontiers of Earth Science*, 11(3), 505–514. (The values and the reasons were checked against the text. They are slopes of half-monthly regressions of the daily loss on the daily mean temperature and include days below 0 °C.)
[^dewalle02]: DeWalle, D. R., Henderson, Z. and Rango, A. (2002): Spatial and temporal variations in snowmelt degree-day factors computed from SNOTEL data in the Upper Rio Grande Basin. *Western Snow Conference 2002*, 73–80. (The values were checked against the text.)
[^nrcs04]: NRCS (2004): *National Engineering Handbook*, Part 630 Hydrology, Chapter 11 Snowmelt. U.S. Department of Agriculture. (The values were checked against the text.)
[^bergstrom95]: Bergström, S. (1995): The HBV model. In: Singh, V. P. (ed.), *Computer Models of Watershed Hydrology*, Water Resources Publications, 443–476.
[^kimura1961]: Kimura, T. (1961): Flood runoff routing by the storage function method (in Japanese: 貯留関数法による洪水流出追跡法). Public Works Research Institute, Ministry of Construction. (Separation of effective rainfall by the primary runoff ratio and the saturation rainfall. The bibliography is from web search results; the text has not been checked.)
[^harbaugh05]: Harbaugh, A. W. (2005): MODFLOW-2005, the U.S. Geological Survey modular ground-water model — the Ground-Water Flow Process. *U.S. Geological Survey Techniques and Methods*, 6-A16.
