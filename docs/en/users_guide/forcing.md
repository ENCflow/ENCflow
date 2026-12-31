# Rainfall and Meteorology (&list_precip / intercept / meteo / evap / snow)

> English mirror of docs/users_guide/forcing.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md) | [Rainfall-runoff chapter (choosing how to combine)](runoff.md) | [Rainfall and meteorology models explained](forcing_models.md)

This chapter covers the five features that drive the hydrologic computation (precipitation, rainfall interception,
the meteorological forcing field, evapotranspiration, and snowpack and snowmelt). Enable the needed features with
`fn_*` and satisfy their temperature, calendar and other dependencies when combining them. The equations of each
model, the basis of the defaults and the limits are in
[Rainfall and meteorology models explained](forcing_models.md). How to combine the parts of a computation that goes
from rain to river discharge (losses, flow through the soil, overland flow) is chosen in the
[Rainfall-runoff chapter](runoff.md).

**Contents**

- [What it can and cannot do](#what-it-can-and-cannot-do)
- [Just try it (minimal input)](#just-try-it-minimal-input)
- [Precipitation (&list_precip)](#precipitation-list_precip)
- [Rainfall interception (&list_intercept)](#rainfall-interception-list_intercept)
- [Meteorological forcing field (&list_meteo)](#meteorological-forcing-field-list_meteo)
- [Evapotranspiration (&list_evap)](#evapotranspiration-list_evap)
- [Snowpack and snowmelt (&list_snow)](#snowpack-and-snowmelt-list_snow)
- [Output and monitoring](#output-and-monitoring)
- [Summary of combination requirements](#summary-of-combination-requirements)
- [Verification cases](#verification-cases)
- [Examples](#examples)

**Precipitation (`fn_precip`) supplies mass to the water budget**;
**meteorological forcing (`fn_meteo`) supplies temperature and elevation
corrections**. Rain alone does not require `fn_meteo` unless elevation
corrections or temperature-dependent processes are enabled.

![Precipitation pathways, meteorological controls and ET withdrawal order](../../figs/forcing_chain_en.svg)

**Figure 1:** Precipitation pathways, meteorological controls and the order of ET withdrawal. (a) Precipitation passes
through canopy interception and is partitioned into rain and snow. Rain reaches the surface as rainfall; snow is stored
as snow water equivalent (SWE) and released by melting. (b) Meteorological forcing controls the elevation correction of
precipitation, rain/snow partition and melt, and temperature-based potential evapotranspiration (PET). (c) After
surface flow, infiltration and related processes, ET withdraws water in this order, as far as the remaining demand
reaches: canopy water, surface water, pond and dam/lake capture-cell storage, then groundwater. Blue solid arrows carry
water, grey dashed arrows carry information/corrections, and orange solid arrows pass remaining ET demand. Orange
arrows do not transfer water between stores. This is a schematic for active land cells, not a complete water-budget
diagram. It assumes `runoff_rate=1`. Each file named by `fn_*` contains the corresponding `&list_*` group.

Without interception, precipitation passes through unchanged. Without snow processing, all precipitation is treated
as rain. ET acts only when enabled. How to read the results (fields, ledgers, measurement columns, restart) is
summarized in [Output and monitoring](#output-and-monitoring) on this page. Each feature section also starts with a
short note on just the outputs that concern it.

## What it can and cannot do

**What it can do**

- **Rain in three ways**: a uniform time series, a fixed distribution × a time-series multiplier, and a series of
  distribution files such as radar rainfall (`prtype`). The losses before the water reaches the ground can also be
  subtracted uniformly with a runoff coefficient.
- **Interception by canopies and depressions**: a constant fraction of the rain (fixed interception ratio), the first
  rain up to a maximum storage (initial loss), or both (two interception ratios; they can also represent the separation
  of effective rainfall of the [storage function method](sfm.md)).
- **Air temperature given in one place and passed to the features**: from a uniform constant, a time series or a series
  of distribution files, to evapotranspiration, snow, [glaciers](glacier.md),
  [frozen ground](gwflow.md#infiltration-suppression-by-frozen-ground-f_gwfrost1-list_gwflow_frost) and the cooling of
  [lava](lavaflow.md). A lapse rate of temperature with elevation, an elevation gradient of precipitation and a
  long-period temperature offset (cooling and warming trends or glacial cycles) can be superimposed.
- **Potential evapotranspiration in five ways**: constant, monthly, the Hamon formula, the Thornthwaite formula and a
  time series. It is withdrawn in the order canopy → surface water → storage such as ponds → groundwater, capped by the
  water present, and the withdrawal from groundwater can be reduced as the soil dries.
- **Snowpack and snowmelt**: precipitation is split into rain and snow by air temperature, and the snow is stored as
  snow water equivalent and melted by the degree-day method.

**What it cannot do** (reasons and effects in [Accuracy and limits of the explanation](forcing_models.md#6-accuracy-and-limits))

- Evapotranspiration (Penman–Monteith and the like) and snowmelt (energy balance) that use radiation, wind and
  humidity. The simple methods based on air temperature alone are used instead, calibrated against observations with
  `evap_kc`, `snow_ddf` and `snow_t_melt`. The Hamon and Thornthwaite formulas are discontinuous at their switches
  (0 °C and 26.5 °C), and the monthly formula of Thornthwaite is fed the daily temperature.
- Rain–snow partition by humidity; retention, refreezing and sublimation of water in the snowpack; redistribution of
  snow by wind (drifts); a seasonal change of the degree-day factor.
- A separate treatment of evaporation from the wet canopy, and drip from the canopy. Snow is intercepted by the same
  equations as rain, and the spare capacity of the canopy recovers only by evapotranspiration.
- Suppression of evapotranspiration by snow cover (it is also drawn from the soil and groundwater under the snow), and
  evaporation from the sea surface.
- Differences of temperature by inversions or by the aspect of slopes (insolation). The lapse rate of temperature is
  constant over the domain (when needed, make a temperature distribution in preprocessing and give it).
- Spatial interpolation of gauge rainfall, correction of radar rainfall, and building the distribution of
  precipitation from the terrain. The elevation correction is only a factor linear in elevation; distributions such as
  rain shadows are given with distribution files made in preprocessing. A series of distribution files is not
  interpolated between frames (constant over `dt_maplist`).
- Verification of evapotranspiration and snowmelt runoff against observations. The snowpack has been compared only
  with observations in the mountains of the western US, in the example
  [snowpack_snotel](../../../examples/snowpack_snotel/en/README.md), and not with snow in Japan. The verification cases
  check that the formulas are computed as written, and the examples that use evapotranspiration and the other examples
  with snow are idealized settings.

## Just try it (minimal input)

For rain alone, `fn_precip` with a `&list_precip` time series (the example
below) is enough. Each fn_\* may point to the same file name, so the
meteorological inputs can be kept in a single file (recommended layout).

```
&list_sysparam
  ...
  fn_precip = "forcing.txt"
  fn_meteo  = "forcing.txt"
  fn_snow   = "forcing.txt"
/
```

```
! ---- forcing.txt ----
&list_precip
  prtype = 1
  prval(:,1) = 0, 10        ! (time (min), rainfall intensity (mm/h))
  prval(:,2) = 1440, 10
/
&list_meteo
  temp0 = 2.0               ! uniform air temperature (deg C)
/
&list_snow
  snow_ddf = 3.0            ! degree-day factor (mm/degC/day)
/
```

## Precipitation (&list_precip)

Select how rainfall is given with `prtype`. When `fn_precip` reads a settings file, set one of 1 to 3
(the run stops if `prtype` is left at its default 0 or set to 0). A run without precipitation only needs
`fn_precip` to be omitted (or `fn_precip = ""`); no `&list_precip` is needed.

| prtype | How rainfall is given | Parameters used |
|---|---|---|
| 1 | Uniform time series | prval |
| 2 | Fixed distribution x time-series multiplier | fn_prmap, prval (multiplier) |
| 3 | Series of distribution files (e.g. radar rainfall) | fn_maplist, dt_maplist |

| Parameter | Default | Meaning |
|---|---|---|
| prval | - | Time-series pairs `(time (min), value)` (up to 999 points). The value is rainfall intensity (mm/h) for prtype=1 and a multiplier for prtype=2. Linearly interpolated between points; before the first time the first value applies and after the last time the last value persists ("How the series is read" below) |
| dt_prupdate | 1 | Rainfall update interval (min) (prtype=1, 2). The series is evaluated at this interval and the value is held until the next update. Rounded to a whole number of time steps dt. Not used with prtype=3 |
| fn_prmap | "" | Precipitation distribution file (prtype=2) |
| fn_maplist | "" | List of distribution file names (one file per line; prtype=3). **Paths inside the list are also relative to dir_data** (not relative to the list file). The file format follows f_input_mode (text, bil, GeoTIFF) |
| dt_maplist(_c) | 60 | Time interval of the distribution files (min) (prtype=3). Rounded to a whole number of time steps dt. `_c` takes a string with a unit (below) |
| dt_mapunit(_c) | 0 | Specifies over how many minutes the values in the distribution files are accumulated rainfall (mm) (prtype=2, 3). With 0 (default), prtype=2 assumes one day (= mm/day) and prtype=3 assumes the file interval (accumulated mm between dt_maplist frames; with a 1-hour interval this equals mm/h). `_c` takes a string with a unit (below) |
| runoff_rate | 1.0 | Runoff coefficient. A factor on the given precipitation that scales both the precipitation passed to the water budget and the output Pr (the same in every prtype; below). Use 1.0 with groundwater computation or interception |

Worked examples of the format for the three types are in
[examples/List_samples/list_precip.txt](../../../examples/List_samples/en/list_precip.txt).

**Outputs for this section**: the rainfall intensity field `Pr0001...` (`f_out_pre=1`; mm/h for every prtype; the liquid precipitation reaching the ground, that is, the given precipitation × runoff rate after the elevation correction, interception and the rain/snow split). The total entering the domain is the sum over land cells of Pr (mm/h) converted to m/s and multiplied by time and area, Σ Pr / (3.6 × 10⁶) × Δt × A (Δt in seconds, A the cell area in m²), to be compared with the increase of S in the log ([Output and monitoring](#output-and-monitoring)).

### Time units

The numbers `dt_prupdate`, `dt_maplist` and `dt_mapunit`
are in minutes. `dt_maplist_c` and `dt_mapunit_c` take strings with a unit
such as `"1d"`, `"24h"`, `"30m"` or `"600s"` (the same format as "Specifying
times as strings" in [Time Management](time.md)). **A number written without a
unit is taken as minutes** (not seconds, as it is for the `_c` parameters of
`&list_sysparam`). If both are written, `_c` takes precedence. The adopted
value is shown on the screen, for example
`precip: dt_mapunit = 1440.00000 min (default)`, so a mix-up of units can be
checked there.

### How the series is read (prtype = 1, 2)

`prval` is linearly interpolated
between points; before the first time the first value applies and after the last
time the last value. The value is evaluated at the time of each update step (every
`dt_prupdate`) and held until the next update, so rain that changes in time is given
as a staircase with the update interval (shorten `dt_prupdate` for short peaked
storms). Write the times in increasing order from `prval(:,1)` without skipping
indices; to switch a value in a step, repeat the same time (for example
`prval(:,3) = 1440, 15` followed by `prval(:,4) = 1440, 0`). Times that go backward,
negative values, forgotten values and skipped indices stop the run at start-up with
the reason. With [cyclic forcing](time.md#cyclic-forcing-for-long-term-runs)
`t_cycle_c`, the series is folded by the period and repeated.

```
&list_precip                ! example: uniform 15 mm/h (a trapezoid rising over 0-10 min and ending over 1440-1450 min)
  prtype = 1
  prval(:,1) =    0,  0
  prval(:,2) =   10, 15
  prval(:,3) = 1440, 15
  prval(:,4) = 1450,  0
/
```

```
&list_precip                ! example: map of 1-hour rainfall (mm) x multiplier
  prtype = 2
  fn_prmap = "rain_1h.txt"
  dt_mapunit = 60           ! values are rainfall accumulated over 60 minutes (= mm/h); same as dt_mapunit_c = "1h"
  prval(:,1) =    0, 1
  prval(:,2) = 1440, 1
/
```

![Time handling of rainfall: how the series is read, the staircase of updates and the series of distribution files](../../figs/forcing_prtime_en.svg)

**Figure 2:** Time handling of rainfall (values are examples for illustration; time step dt = 10 minutes). (a) The
series `prval` of prtype = 1, 2 is interpolated linearly between points, and outside its range the end values are used.
Two points at the same time make a step. The rain given is a staircase that holds the value at the end of the update
step until the next update, and each step of the staircase starts one time step before the update time. (b) Difference
of the cumulative rainfall between the staircase and the integral of the interpolation. The longer the update interval,
the larger the difference (up to 8 mm along the way against a total of 81 mm in this example). (c) The series of
distribution files of prtype = 3 ("Series of distribution files" below).

### Series of distribution files (prtype = 3)

Frames are counted from the start of
the time axis (step 0, time t0), and the frame that contains the end time of the step
is used. So only the first frame is one step short, and each later frame starts one
step early (Figure 2(c); with dt = 600 s and hourly frames, the first hour gets 1/6 less rain and
later frames start 10 minutes early). When `dt_maplist` is not divisible by the time
step, the frames switch at the rounded number of steps (with dt = 7 s and hourly
frames, every 514 steps = 3598 s) and the frame times drift. After the list ends the
rain is 0 (unlike `prval`, the last value is not continued; the end is shown once).
Frames are not repeated by cyclic forcing either. Blank lines at the end of the list
are not counted; a blank line in the middle and a listed file that does not exist stop
the run at start-up. Each frame is read at the time it is used, only over the rank's
own part.

### Values in distribution files and the cells that receive rain

**Values in distribution files (prtype = 2, 3)**: the values on sea and outside
cells are not used, so missing values can be placed only there. NaN on land cells
is treated as 0 and the number of such cells is shown. Negative values on land cells
(such as a map that left the missing value -9999 on land) stop the run (for
prtype = 3 at the time the frame is read).

**Cells that receive rain**: rain falls only on land cells (inside the domain and
outside the sea mask). On cells with a building porosity (`fn_gv`) the volume that
fell on the whole cell is added to the water between the buildings, and on cells with
a river width (`fn_width`) to the water of the channel. In a run that gives the
precipitation intensity through BMI `set_value` (without `&list_precip`;
[BMI](../../../bmi/README.en.md)), the runoff rate and the elevation correction of
precipitation are not applied to that value; from interception and the rain/snow
split on it is treated the same.

### Runoff coefficient runoff_rate

A constant factor on the given
precipitation (prval or the map values converted to an intensity). In every
prtype it scales both the precipitation intensity passed to the water budget
and the output Pr in the same way. It is a simple treatment that subtracts the
losses before the water reaches the ground all at once, so combined with
models of infiltration, groundwater, interception and the like it counts the
losses twice. For a coupled chain of forcings such as Figure 1, keep the default `1.0`. A value
other than 1 is shown on the screen, for example
`precip: runoff_rate = .50000 (applied to the rainfall and Pr)`. A negative value
stops the run at start-up, and a value above 1 is used but warned about. It acts
before the rain/snow split, so with snow it also scales the snow. Differences
from earlier versions are in [the table of the explanation](forcing_models.md#8-changes-that-altered-results-for-comparing-with-earlier-versions)
(developer.md §88.5).

### Rainfall type guides

Rainfall is given data, but as a starting point for the settings, guides by type are listed below. They are guides we
compiled ourselves (there is no source), and they vary by about a factor of 2 with region and return period. The Japan
Meteorological Agency calls an hourly rainfall of 10–20 mm "somewhat heavy rain", 20–30 mm "heavy rain", 30–50 mm
"intense rain", 50–80 mm "very intense rain" and 80 mm or more "extreme rain"[^jma_rain]. The names in quotes are
literal translations of the Japanese terms.

| Type | Intensity (mm/h) | Duration | Total (mm) | How to give it |
|---|---|---|---|---|
| Prolonged frontal rain (Baiu) | 10-30 | 6-24 h | 100-300 | prtype=1 trapezoid |
| Typhoon | 20-50 (peak 50-80) | 12-24 h | 200-600 | prtype=1 hump, or prtype=3 analyzed rainfall |
| Stationary rain band | 50-100 | 3-6 h | 200-400 | prtype=1 rectangle |
| Urban design storm (5-10 yr, 60 min) | 50-80 | 1 h | 50-80 | prtype=1 rectangle (pluvial flooding, sewers) |
| Inundation mapping (maximum assumed scale) | 100+ (peak) | several hours | 300-1000 | prtype=1 hyetograph |
| Snowmelt runoff | 0 (no rain) to 10 | daily | - | air temperature 5-10 degC via fn_meteo + fn_snow |

## Rainfall interception (&list_intercept)

Applies canopy interception to precipitation before the rain/snow
partition. When snow is enabled, the same interception model acts before
rain and snow are distinguished.

| Parameter | Default | Meaning |
|---|---|---|
| f_icmodel | 0 | 0: none (temporarily disabled), 1: fixed interception ratio, 2: initial loss (storage type) |

Model-specific settings go in dedicated groups within the same file. How the cumulative rain reaching the ground
differs among the three models, and how the storage of the initial loss recovers by evaporation, are shown in
[Figure 1 of the explanation](forcing_models.md#1-rainfall-interception).

**Outputs for this section**: no field or ledger of interception. `Pr0001...` is the value after interception (the part reaching the ground), so without snow the interception is the difference between the given precipitation (after the runoff rate and the elevation correction) and Pr. In a closed domain it also follows by difference: total given precipitation − increase of S_total − evaporation from other than the canopy (`ev_total_m3` − `ev_canopy_m3` of evap.csv). The canopy storage of the initial-loss model is saved in `intercept_initloss.dat` ([Output and monitoring](#output-and-monitoring)).

### Fixed interception ratio (f_icmodel = 1)

Written in `&list_intercept_fixed`. Removes a constant fraction α of the rainfall as a loss and passes the remainder to
the rain/snow partition (no canopy storage). Use `ic_alpha` (uniform value; default 0.15; 0 < α < 1) or `fn_icalpha`
(distribution; ic_alpha is ignored when given; 0 ≤ α < 1 per cell, 0 meaning no interception).

### Initial loss (f_icmodel = 2)

Written in `&list_intercept_initloss`. Stores the first part of the rainfall up to a maximum storage, then passes
everything through once the storage is full. Use `ic_smax_mm` (uniform value, mm; default 1.5; greater than 0) or
`fn_icsmax` (distribution; 0 or more per cell, 0 meaning no interception). ET through `fn_evap` reduces the canopy
water and restores capacity (without ET the spare capacity does not recover). Drip from the canopy is not represented;
rain beyond a full storage passes through as it is.

Optionally, **two interception ratios** can be given: `ic_alpha_fill` (the
fraction of the rain intercepted and stored until the storage is full;
default 1) and `ic_alpha_full` (the fraction of the rain removed as a loss
after the storage is full; default 0; not stored). Distributions are
`fn_icalpha_fill` and `fn_icalpha_full`. If neither is given, it is the
usual initial loss. They represent a fixed interception ratio after the
initial loss (`ic_alpha_fill = 1`, `ic_alpha_full = α`) and the separation
of effective rainfall of the [storage function method](sfm.md) (Kimura's
primary runoff ratio f1 and saturation rainfall R_sa:
`ic_alpha_fill = 1 − f1`, `ic_smax_mm = (1 − f1)·R_sa`,
`ic_alpha_full = 0`) (equations in [the explanation](forcing_models.md#1-rainfall-interception) §1).
With two interception ratios, a cell with a maximum storage of 0 is taken as full
and `ic_alpha_full` of the rain is removed.

### Distribution files and defaults

The values in the distribution files are checked on land cells; values outside the range and NaN stop the run at
start-up. When the uniform value is unspecified the default is adopted and printed with "(default)" (the minimal input
is f_icmodel and an empty model group). The equations and the basis of the defaults are in
[the explanation](forcing_models.md#1-rainfall-interception) §1.

### Guide values by vegetation

These are calibration quantities. The ranges of interception ratio and canopy storage by forest type are the review
values in §1 of the explanation; the leafless row and the canopy storage of grassland are rough guides without a source.

| Type | ic_alpha (interception ratio) | ic_smax_mm (canopy storage, mm) |
|---|---|---|
| Conifer forest | 0.2-0.4 | 1.5-3 |
| Broadleaf / mixed forest (default) | 0.1-0.25 | 0.8-1.5 |
| Leafless deciduous forest | 0.05-0.1 (rough guide) | 0.3-0.8 (rough guide) |
| Grassland / cropland | 0.05-0.1 | 0.3-0.5 (rough guide) |
| Urban (initial loss as depression storage) | - | 1.3-2.5 (depression storage of impervious surfaces; SWMM convention) |

## Meteorological forcing field (&list_meteo)

Manages air temperature in one place and provides it to evapotranspiration
(Hamon and Thornthwaite, modes 3 and 4), snow and snowmelt,
[glaciers](glacier.md),
[frozen ground](gwflow.md#infiltration-suppression-by-frozen-ground-f_gwfrost1-list_gwflow_frost)
and the cooling of [lava](lavaflow.md). The temperature input is **exactly one of three forms**. The elevation
correction of precipitation is also given in this group.

**Outputs for this section**: no temperature field. Temperature shows up through snowmelt (decrease of `Sw0001...`) and PET (`pet_ref_mmday` of `evap.csv`) ([Output and monitoring](#output-and-monitoring)).

### Temperature input

| Parameter | Default | Meaning |
|---|---|---|
| temp0 | - | Uniform constant (deg C) |
| tempval | - | Uniform time series `(elapsed days, deg C)` (up to 4000 points; about 11 years of daily values). Times are elapsed **days** from t=0. Linearly interpolated between points, end values held. Folded by the cyclic forcing t_cycle |
| fn_tempmap | "" | List of temperature distribution files (one file per line, applied sequentially at dt_tempmap_c intervals; the last frame persists). All files are checked to exist at start-up. Not folded by the cyclic forcing |
| dt_tempmap_c | "1 day" | Time interval of the distribution files |
| tempofs | - | Long-period air temperature offset series `(elapsed days, dT degC)` (up to 4000 points), added to the temperature input (uniform and distributed alike). It is interpolated on the real time axis, which is not folded by the cyclic forcing t_cycle, so **a cooling/warming trend or a glacial cycle can be superimposed on a repeated representative year** |

Give one of `temp0`, `tempval` and `fn_tempmap`. `tempofs` is an option for long-term runs ([glaciers](glacier.md),
long-term landform change). Air temperatures below absolute zero (-273.15 °C; `temp0`, `tempval` and land cells of the
distributions, such as the missing value -9999) and NaN on land cells of the distributions stop the run (a distribution
is checked at the time its file is used).

### Elevation corrections (temperature lapse rate and precipitation gradient)

| Parameter | Default | Meaning |
|---|---|---|
| f_temp_lapse | 0 | 1: enable the temperature lapse rate with elevation (uniform inputs only) |
| temp_lapse | 0.65 | Lapse rate (degC/100 m) |
| temp_zref | - | Reference elevation for the temperature lapse rate (m). Required when `f_temp_lapse = 1` |
| f_prec_lapse | 0 | 1: enable the precipitation elevation gradient (a simple representation of orographic precipitation and glacier accumulation; prefer distributed input when available) |
| prec_lapse | 0.0 | Precipitation increase rate (%/100 m) |
| prec_zref | - | Reference elevation of the precipitation gradient (m). Required when `f_prec_lapse = 1` |

For uniform input with `f_temp_lapse=1`, the temperature is lowered by the lapse rate times the elevation above the
reference (0.65 °C/100 m over 1000 m gives 6.5 °C). The reference elevation `temp_zref` is the elevation at which the
uniform temperature input applies (the elevation of the site where the temperature was measured); without it the run
stops at start-up (for the default of earlier versions see
[the table of the explanation](forcing_models.md#8-changes-that-altered-results-for-comparing-with-earlier-versions)).
Combining the lapse rate with temperature maps (`fn_tempmap`) is rejected at initialization. With snow enabled, the
lapse rate produces elevation-dependent rain/snow partitioning and melt.

The precipitation correction multiplies the precipitation, when it is updated and before interception, by a factor
that grows with the elevation above the reference (10 %/100 m over 500 m gives 1.5; negative factors are clamped to 0).
The reference elevation `prec_zref` is required as well. The precipitation correction and the snow temperature use the
ice-surface elevation `z + hi` when a glacier is active; ET uses the ground elevation `z`. The relation of air
temperature, snow fraction and precipitation factor to elevation is shown in
[Figure 2 of the explanation](forcing_models.md#2-elevation-corrections-of-temperature-and-precipitation), and the
equations are in §2 of the explanation.

## Evapotranspiration (&list_evap)

Select how potential evapotranspiration (PET) is given with `f_evmodel`; each time step withdraws it from the canopy,
surface water, storages and groundwater.

**Outputs for this section**: the reference PET and the cumulative evaporated volumes (m³, reset at restart) from canopy, surface water, storages and groundwater in `result/evap.csv`; the columns tell which store the water left ([Output and monitoring](#output-and-monitoring)).

### How potential evapotranspiration is given (f_evmodel)

| f_evmodel | Method | Requirements |
|---|---|---|
| 0 (default) | None (temporarily disabled; shown as disabled) | - |
| 1 | Constant rate evap0 (mm/day) | - |
| 2 | Monthly climatology evap_monthly (mm/day x 12; constant within a month, switched at the month boundary) | Calendar (date0_c) |
| 3 | Hamon formula (estimated from temperature and daylight hours) | Calendar, temperature (fn_meteo), latitude lat |
| 4 | Thornthwaite formula | As 3, plus monthly normal temperatures temp_normal (x 12) |
| 5 | Time series evap_val (elapsed days, mm/day) given directly | - (the calendar is not used) |

| Parameter | Default | Meaning |
|---|---|---|
| evap0 | 3.0 | Mode 1: PET (mm/day). When unspecified the default is adopted and printed with "(default)" |
| evap_monthly | - | Mode 2: monthly PET (mm/day). 12 months |
| evap_val | - | Mode 5: time series of PET (elapsed days, mm/day; up to 4000 points). Linear interpolation, end values held. Folded by the cyclic forcing t_cycle |
| evap_kc | 1.0 | Conversion coefficient (pan coefficient / calibration; common to all modes) |
| evap_hglim | - | Subsurface storage (m) below which the dryness of the soil reduces evapotranspiration (common to all modes). When given, the evapotranspiration taken from groundwater is reduced to the fraction hg/evap_hglim while the subsurface storage hg is smaller than this. No reduction when unspecified. Has no effect without groundwater computation (fn_gwflow; a warning is shown) |
| lat | - | Representative latitude (deg). Required for modes 3, 4 |
| temp_normal | - | Monthly normal mean temperatures (deg C). Required for mode 4 |

Modes 3 and 4 are simple methods estimating PET from temperature and daylight hours only, without radiation, wind or
humidity (equations in [the explanation](forcing_models.md#3-potential-evapotranspiration-hamon-and-thornthwaite) §3);
calibrate with `evap_kc`. A trial calculation of how the PET of modes 2–4 differs for the same seasonal temperature is
in [Figure 3 of the explanation](forcing_models.md#3-potential-evapotranspiration-hamon-and-thornthwaite).

### Giving it as a time series (mode 5)

Mode 5 is for giving a potential evapotranspiration obtained from observations or a separate
estimate directly as a time series. The time is in days elapsed from t=0 (as in the air
temperature series `tempval`) and is evaluated by linear interpolation every step (modes 1-4
are evaluated daily). With the [cyclic forcing](time.md#cyclic-forcing-for-long-term-runs)
`t_cycle_c`, the series is folded like the rainfall and air temperature series, so the seasonal
change of a representative year can be repeated. This is also the mode to use when giving a
shortened seasonal change with
[time compression](time.md#time-compression-long-term-water-and-salt-balances) (the monthly
values of mode 2 are tied to the calendar and cannot be shortened).

```
&list_evap
  f_evmodel = 5
  evap_val(1:2,1) =   0.0, 1.0     ! (elapsed days, mm/day)
  evap_val(1:2,2) = 182.5, 5.0
  evap_val(1:2,3) = 365.0, 1.0
/
```

### Order of withdrawal

PET is scaled by `evap_kc` and evaluated (daily for modes 1-4, every step
for mode 5), and each step withdraws the
depth `PET × dt` in the order **canopy water (storage interception only)
→ surface water `h` → storage `hrs` (ponds and dam/lake capture cells) →
groundwater `hg`**, each capped by the available water. It is withdrawn the
same way under snow (the snow water equivalent is not looked at). Surface water
evaporates over the area of its water surface: on channel-width cells
(`fn_width`) over the channel's water surface, and on section-shape cells
(`p_sect_m`) over the current water-surface width; the rest of the demand
(the land part outside the channel and the banks outside the water surface)
passes on to the storage and the groundwater
([the explanation](forcing_models.md#3-potential-evapotranspiration-hamon-and-thornthwaite) §3). Cumulative evaporation volumes
for canopy, surface, storage and groundwater, plus their total, are written
to `evap.csv` in the result directory (accumulated from the start of the
run; reset on restart). Missing requirements (e.g.
mode 2 without a calendar) stop initialization. On the zone cells of the
[storage function method](sfm.md), the remaining demand is drawn from the
storage of the tank of each zone (that amount is counted in vevap of
`sfm_zone.csv`, not in `evap.csv`).

### Reduction by the dryness of the soil (evap_hglim)

By default, the
evapotranspiration taken from groundwater stays at the rate of the potential
evapotranspiration as long as subsurface storage `hg` remains (supply limit
only). When `evap_hglim` is given, only the groundwater stage is reduced to the
fraction `hg / evap_hglim` while `hg` is smaller than it (the same linear
reduction as the water stress coefficient of FAO-56). Without recharge, once
`hg` falls below `evap_hglim` it decreases exponentially with the time
constant `evap_hglim / E` (E is the rate of the demand reaching the
groundwater stage; with no water in the stages above it is `evap_kc × PET`;
12.5 days for `evap_kc` = 1, a PET of 4 mm/day and an `evap_hglim` of
0.05 m). Evaporation from the canopy, surface water and water
surfaces such as ponds is not reduced. The value is given data of the soil and
vegetation and has no default. How to estimate it from the available water of
the root zone and the depletion fraction, and its limits, are in
[the explanation](forcing_models.md#3-potential-evapotranspiration-hamon-and-thornthwaite) §3.

### Defaults and runs through the seasons

The mode-1 default of 3 mm/day is in the middle of the reference evapotranspiration (2–4 mm/day as a rough guide of
FAO-56) in humid temperate regions in a season with a mean daily temperature of about 20 °C (basis in
[the explanation](forcing_models.md#3-potential-evapotranspiration-hamon-and-thornthwaite) §3). Use modes 2-4 for runs
spanning seasons (monthly values, latitude and normal temperatures are given data and have no default). Give modes 3
and 4 a series of daily mean temperatures (the value of a day is set by the temperature at the start of the calendar
day).

## Snowpack and snowmelt (&list_snow)

Degree-day snowpack and snowmelt. **Air temperature (fn_meteo) is
required.**

| Parameter | Default | Meaning |
|---|---|---|
| f_snow | 1 | 0 temporarily disables while keeping the file |
| snow_t_snow | 0.0 | Temperature threshold below which all precipitation is snow (deg C) |
| snow_t_rain | 2.0 | Temperature threshold above which all precipitation is rain (deg C). In between, rain and snow mix linearly |
| snow_t_melt | 0.0 | Temperature threshold for snowmelt (deg C) |
| snow_ddf | 4.0 | Degree-day factor (mm/degC/day). When unspecified the default is adopted and printed with "(default)" (basis in [the explanation](forcing_models.md#4-degree-day-snowpack-and-snowmelt) §4) |
| snow_swe0 / fn_snow_swe0 | - / "" | Initial snow water equivalent (mm) (uniform value / distribution; mutually exclusive; omit both to start without snow; cells of the sea mask fn_sw are zeroed) |

**Outputs for this section**: snow water equivalent `Sw0001...` (mm, automatic), included in S_total of the log, restart in `snow.dat`. While no snow falls and no water is exchanged with a glacier, melt = decrease of Sw × A; the melt runoff appears as an increase of S_surf and of transect Q ([Output and monitoring](#output-and-monitoring)).

### Rain–snow partition and melt

Post-interception precipitation is partitioned into rain and snow (all
snow at or below `snow_t_snow`, all rain at or above `snow_t_rain`, a
linear mixture between) and the snow accumulates as snow water equivalent
(SWE). The melt is the degree-day factor times the temperature excess over
the melt threshold, capped by the SWE (equation and a numerical example in
[the explanation](forcing_models.md#4-degree-day-snowpack-and-snowmelt) §4). Melt is added directly to the
surface water `h` and is not included in the rainfall intensity `pre`.
Refreezing, rain retention within snow and sublimation are not
represented. Initial SWE can melt without new precipitation.
The runoff rate `runoff_rate` acts before the rain/snow split, so it also scales
the snow. A trial calculation of the seasonal snow water equivalent and of how the melt-out date changes with the
degree-day factor is in [Figure 4 of the explanation](forcing_models.md#4-degree-day-snowpack-and-snowmelt).

The minimal input to "just try it" is **an empty &list_snow in
fn_snow** (plus the air temperature of fn_meteo).

### Features it cannot be combined with

Snow cannot be combined with [vertical unsaturated infiltration (VZ)](vz.md) or the [storage function method](sfm.md)
(the meltwater would not pass through their soil columns or tanks), nor with the [soil water index](swi.md) (its
definition takes the rainfall at the ground itself as the input); the run stops at start-up.

### Guide values of the degree-day factor

The basis of the default `snow_ddf` = 4 mm/°C/day is in
[the explanation](forcing_models.md#4-degree-day-snowpack-and-snowmelt) §4. The table below gives rough guides without
a source; the factor is a calibration quantity.

| Type | snow_ddf (mm/degC/day) | Notes |
|---|---|---|
| Forest (under a conifer canopy) | 2-3 | Small because radiation is shaded |
| Open land / sparse forest (default) | 3.5-5 | The range used for snowmelt floods in Japanese mountain basins |
| Late melt season, open high elevation | 5-7 | Larger with dirty snow and stronger radiation (no seasonal variation is implemented, so give a period average) |
| Snow on a glacier | 3-5 | The ice surface uses gl_ddfi ([Glaciers](glacier.md)) |

**With the defaults, too much snow can melt in winter and the snowpack come out too small.** Compared with ten years at
33 stations in the mountains of the western US, the annual maximum of the snow water equivalent is 0.69 times the
observed one (median) and the snow is gone 16 days too early
([snowpack_snotel](../../../examples/snowpack_snotel/en/README.md)). When you fit the snowpack to observations, set the
degree-day factor by the speed of melting in spring, and reduce excess melt in winter by raising the melt threshold
`snow_t_melt`. In the same comparison a threshold of 2 °C brought the annual maximum to 0.87 times the observed one and
the difference in the day the snow is gone to 1 day, but 7 of the 33 stations became worse than with the defaults (for
the reasons, see [the explanation](forcing_models.md#4-degree-day-snowpack-and-snowmelt) §4).

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section.

### Fields

Rasters in `result/`, written every `dt_file`.

| File | How | Contents |
|---|---|---|
| Pr0001... | f_out_pre = 1 | intensity of the liquid precipitation reaching the ground (mm/h): the given precipitation × runoff_rate after the elevation correction, interception and the rain/snow split (the liquid part); the same quantity as the precipitation entering the water budget. The starting Pr0000 is the value before the initial-loss interception and the rain/snow split (with the fixed interception ratio applied) |
| Sw0001... | automatic (fn_snow) | snow water equivalent SWE (mm of water; geometric area basis) |

Temperature, interception and evapotranspiration are not written as fields.

### Ledgers and log

Used for budget checks.

- With snow enabled the S column of Log.txt splits into S_surf / S_grnd /
  S_total, and S_total includes the snow water (S_grnd is 0 without
  groundwater).
- With evapotranspiration, `result/evap.csv` records every `dt_recrd` the
  time `time_s`, the reference PET `pet_ref_mmday` (mm/day) and the
  cumulative evaporated volumes (m³) from the canopy `ev_canopy_m3`,
  surface water `ev_surface_m3`, storages (ponds, dam capture zones)
  `ev_pond_m3`, groundwater `ev_gw_m3` and the total `ev_total_m3`
  (following the record time window `st_recrd`, `et_recrd`; accumulated from the
  start of the run; reset at restart). The reference PET is the value with
  `evap_kc` applied; in modes 3 and 4 it is computed, for uniform temperature
  input, from the temperature at the reference elevation (before the lapse rate)
  and, for a distribution, from the mean temperature of the domain cells. The first
  row (the start and the restart time) is 0 because PET has not been evaluated yet.
- There is no ledger of interception or snowmelt; derive them by
  difference as in "How to read and check" below.

### Measurements (probes and transects)

No forcing-specific column. Read the response to rainfall in the probe `h` and the transect Q.

### Restart

- Snow uses `snow.dat` and the canopy storage of the initial-loss
  interception model `intercept_initloss.dat` automatically. Fixed-ratio
  interception, temperature and evapotranspiration have no saved state. When the
  file of a model used on restart is missing from `dir_save`, the run stops. When
  restarting without snow (no `fn_snow`, or `f_snow = 0`) while `snow.dat` remains in
  `dir_save`, the run stops (so the saved snow water equivalent is not dropped
  silently).
- The series of rainfall distribution files (`prtype` = 3) reads the frame of the
  current time again right after the restart, so a restart in the middle of a frame
  agrees with the uninterrupted run (also with interception).
- Precipitation series (`prtype` = 1, 2) are rebuilt every `dt_prupdate` and held until the next update. A restart
  from a state saved between updates gives the value at the time of the last update from the first step on, so it
  agrees with the uninterrupted run (for the difference from earlier versions see
  [the table of the explanation](forcing_models.md#8-changes-that-altered-results-for-comparing-with-earlier-versions)). The factor of the precipitation elevation correction
  (`f_prec_lapse`), however, is computed again from the surface elevation at the restart time (the ice surface when a
  glacier is active), so in runs whose terrain changes by erosion, deposition or glaciers, the rain from the restart
  to the next update differs slightly from the uninterrupted run.

### How to read and check

- Precipitation check: liquid water reaching the ground = Σ Pr / (3.6 × 10⁶) × Δt × A
  over land cells (Pr is the value in mm/h after interception and the rain/snow split,
  Δt in seconds). In a closed
  domain without snow it equals the increase of S_total × number of valid
  cells × A plus `ev_total_m3` − `ev_canopy_m3` of evap.csv (evaporation from
  other than the canopy). Summing the output frames (instantaneous values every
  `dt_file`) takes the rain between frames as constant, so it is off while the rain
  changes. The interception is the difference between the given
  precipitation (after the runoff rate and the elevation correction) and Pr.
- None of precipitation, interception, evapotranspiration or snow acts on
  the cells of the sea mask (fn_sw) (Pr is 0 over the sea, SWE stays 0,
  and no sea-surface evaporation is computed). The number of valid cells
  in the check above also excludes the sea cells ([Tide](tide.md)).
- Check the rain/snow split by placing Sw next to Pr (between the
  thresholds snow_t_snow / snow_t_rain the precipitation is split; the part
  that turns into snow is not in Pr and is added to Sw). Read snowmelt as the
  decrease of Sw matched by the increase of S_surf; the meltwater runs off as
  surface water (it does not appear in Pr).

## Summary of combination requirements

| Feature | Other features required | Features it cannot be combined with |
|---|---|---|
| Precipitation | None (works on its own) | - |
| Interception | Acts when precipitation is present; no mandatory dependency for enabling it | - |
| Meteorological forcing field | None (used together with a consuming feature) | - |
| Evapotranspiration (modes 1 and 5) | None | - |
| Evapotranspiration (modes 2-4) | Calendar date0_c; 3 and 4 also need meteorological forcing and latitude; 4 also needs temp_normal | - |
| Reduction of evapotranspiration by dryness (evap_hglim) | Groundwater computation (without it there is no effect, with a warning) | - |
| Snowpack / snowmelt | Meteorological forcing; precipitation supplies new snow but is not required to enable the module | VZ, storage function method |
| Glaciers ([dedicated chapter](glacier.md)) | Meteorological forcing + active snowpack/snowmelt; precipitation supplies accumulation but is not required to enable the module | VZ, storage function method |
| Frozen ground ([groundwater chapter](gwflow.md#infiltration-suppression-by-frozen-ground-f_gwfrost1-list_gwflow_frost)) | Groundwater computation and meteorological forcing. Snow insulation (`fro_swe0 > 0`) also needs snowpack/snowmelt (stopping the snow with `f_snow = 0` also removes the insulation) | - |

Settings that lack a required feature and combinations that are not allowed stop at
start-up with the reason (except the warning for `evap_hglim`). The
[soil water index](swi.md) cannot be combined with the processes other than the fixed
interception ratio (meteorological forcing, evapotranspiration, snow, glaciers and so on).

## Verification cases

- [test/chichibu](../../../test/chichibu/en/README.md): uniform rainfall on a real-terrain catchment, with regression checks for runoff collection and flood-wave propagation.
- [test/prmap](../../../test/prmap/en/README.md): the time units of rainfall distributions (dt_mapunit, dt_maplist), the runoff rate runoff_rate, the holding of precipitation between updates of `dt_prupdate`, the last time of a series, saves and restarts in the middle of a frame and between updates, and the combination with the fixed interception ratio, checked by the depth in a flat closed domain equalling the accumulated rain. It also checks that distributed rain is placed only on land cells, the checks of distribution values (NaN and negative values of rainfall, NaN of interception and air temperature), reading bil, GeoTIFF and lists with more frames than the number of files that can be open, and the format of the time column of Log.txt in long runs.
- [test/chichibu_icmap](../../../test/chichibu_icmap/en/README.md): regression of distributing a fixed-interception-ratio file to the bands on real terrain whose domain-mask window does not start at the origin, and the water balance of the total rain after interception.
- [test/icevap](../../../test/icevap/en/README.md): equivalence of minimal input and explicitly specified defaults for fixed-rate interception, initial loss and constant evapotranspiration.
- [test/sfzone](../../../test/sfzone/en/README.md): the effective rainfall through the two interception ratios of the initial loss (Kimura's f1 and R_sa, and a fixed ratio after the initial loss) matches the closed form, a distribution file and a uniform value agree bit for bit, and a save and restart agrees.
- [test/evapdry](../../../test/evapdry/en/README.md): reduction by the dryness of the soil (evap_hglim). In a flat closed domain, the subsurface storage after rain matches the analytical solution (linear, then exponential decay).
- [test/meteo](../../../test/meteo/en/README.md): the temperature series, maps, elevation correction and offset, modes 2–4 of potential evapotranspiration (monthly, Hamon, Thornthwaite) with the calendar, the elevation factor of precipitation, and the rain–snow partition and degree-day snowmelt, compared with the same equations solved in Python (pet_ref, accumulated evaporation, mean depth, field and mean of the snow water equivalent, total water).
- [test/petmelt](../../../test/petmelt/en/README.md): potential evapotranspiration by the Hamon and Thornthwaite formulas and by monthly values (`f_evmodel` = 3, 4 and 2), and degree-day snowmelt. In a flat closed domain the depth and the snow water equivalent match, within rounding, the accumulation by the rule that evaluates the calendar day and the temperature at the end time of the step, and their deviation from the continuously evaluated solution stays within a bound proportional to Δt. The calendar across a leap day is also checked.
- [test/gwwidth](../../../test/gwwidth/en/README.md), [test/gwsect](../../../test/gwsect/en/README.md): on cells with a river width or a section shape σ, the increase of evapotranspiration equals PET × area × time (gwsect also has a snowmelt configuration in which the sum of the snow and the surface water stays constant).
- [test/wqsalt](../../../test/wqsalt/en/README.md): time-series input of the potential evapotranspiration (case evts: a triangular series repeated twice by the cyclic forcing; the cumulative evaporation matches the integral at the end of each cycle and exceeds it by (Δt/2)·PET, at most 0.033 mm, in between).
- [test/bmi_vars](../../../test/bmi_vars/en/README.md): in a closed domain whose air temperature is at or below the snow threshold, all precipitation becomes snow and the snow water equivalent grows by PΔt per step (the all-snow side of the rain/snow split).
- [test/glacier](../../../test/glacier/en/README.md): the cirque-formation configurations use the temperature lapse rate together with the precipitation elevation gradient (a check that it runs, not a check of the values of the elevation corrections).
- [test/frost](../../../test/frost/en/README.md): comparison with analytical values for the freezing index and infiltration suppression under constant air temperature.

## Examples

- [examples/chichibu_flood](../../../examples/chichibu_flood/en/README.md): a flood example with a one-hour heavy rain on
  the Chichibu catchment; its loss case adds a fixed interception ratio (0.2) and infiltration. Interception cuts the
  total of the rain, and infiltration acts most at the start of the rain.
- [examples/badland_storm](../../../examples/badland_storm/en/README.md): a rainfall with a one-hour period (10 mm/h for
  50 minutes + 60 mm/h for 10 minutes), given as steps by writing both ends of each interval of `prval`, shows the
  erosion of a cliff where surface flow appears only during the downpours.
- [examples/street_washoff](../../../examples/street_washoff/en/README.md): with a rain distribution made from the
  measurements of 144 gauges (`prtype = 2`) and an initial loss of 0.5 mm set from the rise of the runoff, the runoff of a
  street is compared with measurements.
- [examples/first_flush](../../../examples/first_flush/en/README.md): maps of the initial loss of a town (1 mm on roofs,
  pavement and roads; 10 mm in gardens, where 80 % of the later rain also soaks in), and four triangular storms, compared by
  the load that reaches the river.
- [examples/source_area](../../../examples/source_area/en/README.md): the same rain falls twice on a mountain headwater
  catchment to show the source area of runoff expanding and shrinking. Evapotranspiration and interception are not
  included, so between the rains the soil water decreases only by drainage to the valley.
- [examples/snowmelt_frost](../../../examples/snowmelt_frost/en/README.md): compares the snowmelt runoff (no rain) of the
  same 200 mm of snow, changing how the ground freezes and when the snow falls in winter (degree-day factor
  4 mm/°C/day).
- [examples/snowpack_snotel](../../../examples/snowpack_snotel/en/README.md): computes ten years of the snow water
  equivalent at 33 stations in the mountains of the western US from precipitation and temperature, and compares it with
  the daily observations. It also shows the effect of the melt threshold, the degree-day factor and the thresholds that
  separate rain from snow.
- [examples/glacier_valley](../../../examples/glacier_valley/en/README.md): with a lapse rate of 0.65 °C/100 m and a
  precipitation elevation gradient, snow accumulates above the equilibrium line and a glacier grows. The climate is a
  constant value without seasons.
- [examples/catchment_metal](../../../examples/catchment_metal/en/README.md): the last stage of the catchment
  heavy-metal example adds a constant potential evapotranspiration (4 mm/day) and the reduction by the dryness of the
  soil (`evap_hglim`), and compares how the dry-season discharge and concentration change.
- [examples/irrigation_salt](../../../examples/irrigation_salt/en/README.md): a potential evapotranspiration of
  1500 mm a year and `evap_hglim` are given with
  [time compression](time.md#time-compression-long-term-water-and-salt-balances), and the salt accumulating in the soil
  of irrigated farmland is compared over 30 years.
- [examples/terminal_lake](../../../examples/terminal_lake/en/README.md): the evaporation from the lake surface (a
  constant 1 m a year) is given with time compression, and the shrinking of a lake whose inflow has decreased, and
  where its salt goes, are followed over 25 years.
- Worked examples of the format: list_precip / list_intercept / list_meteo / list_evap / list_snow in
  [examples/List_samples/](../../../examples/List_samples/en/).

## References

The sources of the models, formulas and default values used in this chapter are collected in the references of [Rainfall and meteorology models explained](forcing_models.md#references).

[^jma_rain]: Japan Meteorological Agency: Rainfall intensity and how rain falls (forecast terms; in Japanese: 雨の強さと降り方). https://www.jma.go.jp/jma/kishou/know/yougo_hp/amehyo.html
