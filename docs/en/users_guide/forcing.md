# Rainfall and Meteorology (&list_precip / intercept / meteo / evap / snow)

> English mirror of docs/users_guide/forcing.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

This chapter covers five features that drive the hydrologic computation.
Enable the needed features with `fn_*` and satisfy their temperature,
calendar and other dependencies when combining them.

**Contents**

- [Just try it (minimal input)](#just-try-it-minimal-input)
- [Precipitation (&list_precip)](#precipitation-list_precip)
- [Rainfall interception (&list_intercept)](#rainfall-interception-list_intercept)
- [Meteorological forcing field (&list_meteo)](#meteorological-forcing-field-list_meteo)
- [Evapotranspiration (&list_evap)](#evapotranspiration-list_evap)
- [Snowpack and snowmelt (&list_snow)](#snowpack-and-snowmelt-list_snow)
- [Output and monitoring](#output-and-monitoring)
- [Summary of combination requirements](#summary-of-combination-requirements)
- [Tests and examples](#tests-and-examples)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)

**Precipitation (`fn_precip`) supplies mass to the water budget**;
**meteorological forcing (`fn_meteo`) supplies temperature and elevation
corrections**. Rain alone does not require `fn_meteo` unless elevation
corrections or temperature-dependent processes are enabled.

![Precipitation pathways, meteorological controls and ET withdrawal order](../../figs/forcing_chain_en.svg)

(a) Precipitation passes through canopy interception and is partitioned
into rain and snow. Rain reaches the surface as rainfall; snow is stored
as snow water equivalent (SWE) and released by melting. (b) Meteorological
forcing controls the elevation correction of precipitation, rain/snow
partition and melt, and temperature-based potential evapotranspiration
(PET). (c) After surface flow, infiltration and related processes, ET
withdraws water in this order: canopy water, surface water, pond and
dam/lake capture-cell storage, then groundwater. Blue solid arrows carry
water, grey dashed arrows carry information/corrections, and orange solid
arrows pass remaining ET demand. Orange arrows do not transfer water
between stores. This is a schematic for active land cells, not a complete
water-budget diagram. It assumes `runoff_rate=1`. Each file named by
`fn_*` contains the corresponding `&list_*` group.

Without interception, precipitation passes through unchanged. Without
snow processing, all precipitation is treated as rain. ET acts only when
enabled.
The equations of each model and the basis of the defaults are in
[Rainfall and meteorology models explained](forcing_models.md).

How to read the results (fields, ledgers, measurement columns, restart) is summarized in [Output and monitoring](#output-and-monitoring) on this page. Each feature section also ends with a short note on just the outputs that concern it.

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
| prval | - | Time-series pairs `(time (min), value)`. The value is rainfall intensity (mm/h) for prtype=1 and a multiplier for prtype=2. After the last time, the last value persists |
| dt_prupdate | 1 | Rainfall update interval (min). The value built at the time of the update step is used until the next update (prtype=1, 2; not used with prtype=3) |
| fn_prmap | "" | Precipitation distribution file (prtype=2) |
| fn_maplist | "" | List of distribution file names (one file per line; prtype=3). **Paths inside the list are also relative to dir_data** (not relative to the list file) |
| dt_maplist(_c) | 60 | Time interval of the distribution files (min) (prtype=3). `_c` takes a string with a unit (below) |
| dt_mapunit(_c) | 0 | Specifies over how many minutes the values in the distribution files are accumulated rainfall (mm) (prtype=2, 3). With 0 (default), prtype=2 assumes one day (= mm/day) and prtype=3 assumes the file interval (accumulated mm between dt_maplist frames; with a 1-hour interval this equals mm/h). `_c` takes a string with a unit (below) |
| runoff_rate | 1.0 | Runoff coefficient. A factor on the given precipitation that scales both the precipitation passed to the water budget and the output Pr (the same in every prtype; below). Use 1.0 with groundwater computation or interception |

**Time units**: the numbers `dt_prupdate`, `dt_maplist` and `dt_mapunit`
are in minutes. `dt_maplist_c` and `dt_mapunit_c` take strings with a unit
such as `"1d"`, `"24h"`, `"30m"` or `"600s"` (the same format as "Specifying
times as strings" in [Time Management](time.md)). **A number written without a
unit is taken as minutes** (not seconds, as it is for the `_c` parameters of
`&list_sysparam`). If both are written, `_c` takes precedence. The adopted
value is shown on the screen, for example
`precip: dt_mapunit = 1440.00000 min (default)`, so a mix-up of units can be
checked there.

```
&list_precip                ! example: map of 1-hour rainfall (mm) x multiplier
  prtype = 2
  fn_prmap = "rain_1h.txt"
  dt_mapunit = 60           ! values are rainfall accumulated over 60 minutes (= mm/h); same as dt_mapunit_c = "1h"
  prval(:,1) =    0, 1
  prval(:,2) = 1440, 1
/
```

**Runoff coefficient `runoff_rate`**: a constant factor on the given
precipitation (prval or the map values converted to an intensity). In every
prtype it scales both the precipitation intensity passed to the water budget
and the output Pr in the same way. It is a simple treatment that subtracts the
losses before the water reaches the ground all at once, so combined with
models of infiltration, groundwater, interception and the like it counts the
losses twice. For the coupled chain shown here, keep the default `1.0`. A value
other than 1 is shown on the screen, for example
`precip: runoff_rate = .50000 (applied to the rainfall and Pr)`. Differences
from earlier versions are in the table of §7 of the [supplement](forcing_models.md)
(developer.md §88.5).

```
&list_precip                ! example: uniform 15 mm/h from minute 10 for 24 hours
  prtype = 1
  prval(:,1) =    0,  0
  prval(:,2) =   10, 15
  prval(:,3) = 1440, 15
  prval(:,4) = 1450,  0
/
```

Worked examples of the format for all four types are in
[examples/List_samples/list_precip.txt](../../../examples/List_samples/en/list_precip.txt).
The rainfall intensity distribution can be output as `Pr0001` with
`f_out_pre = 1` (in mm/h for every prtype).

**Rainfall type guides** (rainfall is given data; as a starting point.
Values vary by about a factor of 2 with region and return period)

| Type | Intensity (mm/h) | Duration | Total (mm) | How to give it |
|---|---|---|---|---|
| Prolonged frontal rain (Baiu) | 10-30 | 6-24 h | 100-300 | prtype=1 trapezoid |
| Typhoon | 20-50 (peak 50-80) | 12-24 h | 200-600 | prtype=1 hump, or prtype=3 analyzed rainfall |
| Stationary rain band | 50-100 | 3-6 h | 200-400 | prtype=1 rectangle |
| Urban design storm (5-10 yr, 60 min) | 50-80 | 1 h | 50-80 | prtype=1 rectangle (pluvial flooding, sewers) |
| Inundation mapping (maximum assumed scale) | 100+ (peak) | several hours | 300-1000 | prtype=1 hyetograph |
| Snowmelt runoff | 0 (no rain) to 10 | daily | - | air temperature 5-10 degC via fn_meteo + fn_snow |

**Outputs for this section**: the rainfall intensity field `Pr0001...` (`f_out_pre=1`; mm/h; the liquid precipitation reaching the ground, that is, the given precipitation × runoff rate after the elevation correction, interception and the rain/snow split). The total entering the domain is Σ(Pr × dt / 1000 × A), to be compared with the increase of S in the log ([Output and monitoring](#output-and-monitoring)).

## Rainfall interception (&list_intercept)

Applies canopy interception to precipitation before the rain/snow
partition. When snow is enabled, the same interception model acts before
rain and snow are distinguished.

| Parameter | Default | Meaning |
|---|---|---|
| f_icmodel | 0 | 0: none (temporarily disabled), 1: fixed interception ratio, 2: initial loss (storage type) |

Model-specific settings go in dedicated groups within the same file.

**Fixed interception ratio (f_icmodel = 1, &list_intercept_fixed)** -
removes a constant fraction alpha as a loss and passes the remainder to
the rain/snow partition (no canopy storage). Use `ic_alpha` (uniform
value; default 0.15) or `fn_icalpha` (distribution; ic_alpha is ignored
when given).

**Initial loss (f_icmodel = 2, &list_intercept_initloss)** - stores
the first part of the rainfall up to a maximum storage, then passes
everything through once the storage is full. Use `ic_smax_mm` (uniform
value, mm; default 1.5) or `fn_icsmax` (distribution). ET through
`fn_evap` reduces the canopy water and restores capacity (without ET the
spare capacity does not recover).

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
`ic_alpha_full = 0`) (equations in [the explanation](forcing_models.md) §1).

When the uniform value is unspecified the default is adopted and
printed with "(default)" (the minimal input is f_icmodel and an empty
model group). The equations and the basis of the defaults are in
[the explanation](forcing_models.md) §1. Guide values by vegetation
(calibration quantities):

| Type | ic_alpha (interception ratio) | ic_smax_mm (canopy storage, mm) |
|---|---|---|
| Dense conifer forest | 0.25-0.4 | 1.5-3 |
| Broadleaf / mixed forest (default) | 0.1-0.2 | 0.8-1.5 |
| Leafless deciduous forest | 0.05-0.1 | 0.3-0.8 |
| Grassland / cropland | 0.05-0.1 | 0.3-0.5 |
| Urban (initial loss as depression storage) | - | 1-2.5 (depression storage of impervious surfaces; SWMM convention) |

**Outputs for this section**: no field or ledger of interception. `Pr0001...` is the value after interception (the part reaching the ground), so without snow the interception is the difference between the given precipitation (after the runoff rate and the elevation correction) and Pr. In a closed domain it also follows by difference: total given precipitation − increase of S_total − evaporation from other than the canopy (`ev_total_m3` − `ev_canopy_m3` of evap.csv). The canopy storage of the initial-loss model is saved in `intercept_initloss.dat` ([Output and monitoring](#output-and-monitoring)).

## Meteorological forcing field (&list_meteo)

Manages air temperature in one place and provides it to
evapotranspiration, snowmelt, water quality, and so on. The input is
**exactly one of three forms**.

| Parameter | Default | Meaning |
|---|---|---|
| temp0 | - | Uniform constant (deg C) |
| tempval | - | Uniform time series `(elapsed days, deg C)`. Times are elapsed **days** from t=0 |
| fn_tempmap | "" | List of temperature distribution files (one file per line, applied sequentially at dt_tempmap_c intervals; the last frame persists) |
| dt_tempmap_c | "1 day" | Time interval of the distribution files |
| f_temp_lapse | 0 | 1: enable the temperature lapse rate with elevation (uniform inputs only) |
| temp_lapse | 0.65 | Lapse rate (degC/100 m) |
| temp_zref | lowest elevation in the domain | Reference elevation for the temperature lapse rate (m) |

For uniform input with `f_temp_lapse=1`, the temperature is lowered by the
lapse rate times the elevation above the reference (0.65 °C/100 m over
1000 m gives 6.5 °C; equation in [the explanation](forcing_models.md) §2).
Combining the lapse rate with temperature maps (`fn_tempmap`) is rejected
at initialization. With snow enabled, the lapse rate produces
elevation-dependent rain/snow partitioning and melt.

Two further options target long-term runs
([glaciers](glacier.md), long-term landform change).

| Parameter | Default | Meaning |
|---|---|---|
| tempofs | - | Long-period air temperature offset series `(elapsed days, dT degC)`, added to the temperature input (uniform and distributed alike). It is interpolated on the real time axis, which is not folded by the cyclic forcing t_cycle, so **a cooling/warming trend or a glacial cycle can be superimposed on a repeated representative year** |
| f_prec_lapse | 0 | 1: enable the precipitation elevation gradient (a simple representation of orographic precipitation and glacier accumulation; prefer distributed input when available; factor in [the explanation](forcing_models.md) §2) |
| prec_lapse | 0.0 | Precipitation increase rate (%/100 m) |
| prec_zref | lowest elevation in the domain | Reference elevation of the precipitation gradient (m) |

The precipitation correction multiplies the precipitation, when it is
updated and before interception, by a factor that grows with the elevation
above the reference (10 %/100 m over 500 m gives 1.5; negative factors are
clamped to 0). The precipitation correction and the snow temperature use
the ice-surface elevation `z + hi` when a glacier is active; ET uses the
ground elevation `z`.

**Outputs for this section**: no temperature field. Temperature shows up through snowmelt (decrease of `Sw0001...`) and PET (`pet_ref_mmday` of `evap.csv`) ([Output and monitoring](#output-and-monitoring)).

## Evapotranspiration (&list_evap)

Select how potential evapotranspiration (PET) is given with `f_evmodel`.

| f_evmodel | Method | Requirements |
|---|---|---|
| 0 (default) | None (temporarily disabled) | - |
| 1 | Constant rate evap0 (mm/day) | - |
| 2 | Monthly climatology evap_monthly (mm/day x 12) | Calendar (date0_c) |
| 3 | Hamon formula (estimated from temperature and daylight hours) | Calendar, temperature (fn_meteo), latitude lat |
| 4 | Thornthwaite formula | As 3, plus monthly normal temperatures temp_normal (x 12) |
| 5 | Time series evap_val (elapsed days, mm/day) given directly | - (the calendar is not used) |

| Parameter | Default | Meaning |
|---|---|---|
| evap0 | 3.0 | Mode 1: PET (mm/day). When unspecified the default is adopted and printed with "(default)" |
| evap_monthly | - | Mode 2: monthly PET (mm/day). 12 months |
| evap_val | - | Mode 5: time series of PET (elapsed days, mm/day; up to 4000 points). Linear interpolation, end values held. Folded by the cyclic forcing t_cycle |
| evap_kc | 1.0 | Conversion coefficient (pan coefficient / calibration; common to all modes) |
| evap_hglim | - | Subsurface storage (m) below which the dryness of the soil reduces evapotranspiration (common to all modes). When given, the evapotranspiration taken from groundwater is reduced to the fraction hg/evap_hglim while the subsurface storage hg is smaller than this. No reduction when unspecified |
| lat | - | Representative latitude (deg). Required for modes 3, 4 |
| temp_normal | - | Monthly normal mean temperatures (deg C). Required for mode 4 |

Modes 3 and 4 are simple methods estimating PET from temperature and
daylight hours only, without radiation, wind or humidity (equations in
[the explanation](forcing_models.md) §3); calibrate with `evap_kc`.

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

PET is evaluated daily, scaled by `evap_kc`, and each step withdraws the
depth `PET × dt` in the order **canopy water (storage interception only)
→ surface water `h` → storage `hrs` (ponds and dam/lake capture cells) →
groundwater `hg`**, each capped by the available water. Surface water
evaporates over the area of its water surface: on channel-width cells
(`fn_width`) over the channel's water surface, and on section-shape cells
(`p_sect_m`) over the current water-surface width; the rest of the demand
(the land part outside the channel and the banks outside the water surface)
passes on to the storage and the groundwater
([the explanation](forcing_models.md) §3). Cumulative evaporation volumes
for canopy, surface, storage and groundwater, plus their total, are written
to `evap.csv` in the result directory (accumulated from the start of the
run; reset on restart). Missing requirements (e.g.
mode 2 without a calendar) stop initialization. On the zone cells of the
[storage function method](sfm.md), the remaining demand is drawn from the
storage of the tank of each zone (that amount is counted in vevap of
`sfm_zone.csv`, not in `evap.csv`).

**Reduction by the dryness of the soil (evap_hglim).** By default, the
evapotranspiration taken from groundwater stays at the rate of the potential
evapotranspiration as long as subsurface storage `hg` remains (supply limit
only). When `evap_hglim` is given, only the groundwater stage is reduced to the
fraction `hg / evap_hglim` while `hg` is smaller than it (the same linear
reduction as the water stress coefficient of FAO-56). Without recharge, once
`hg` falls below `evap_hglim` it decreases exponentially with the time
constant `evap_hglim / PET` (12.5 days for a PET of 4 mm/day and an
`evap_hglim` of 0.05 m). Evaporation from the canopy, surface water and water
surfaces such as ponds is not reduced. The value is given data of the soil and
vegetation and has no default. How to estimate it from the available water of
the root zone and the depletion fraction, and its limits, are in
[the explanation](forcing_models.md) §3.

The mode-1 default of 3 mm/day is the lower side of the warm-season
reference evapotranspiration of a humid temperate climate (basis in
[the explanation](forcing_models.md) §3). Use modes 2-4 for runs spanning
seasons (monthly values, latitude and normal temperatures are given data
and have no default).

**Outputs for this section**: the reference PET and the cumulative evaporated volumes (m³, reset at restart) from canopy, surface water, storages and groundwater in `result/evap.csv`; the columns tell which store the water left ([Output and monitoring](#output-and-monitoring)).

## Snowpack and snowmelt (&list_snow)

Degree-day snowpack and snowmelt. **Air temperature (fn_meteo) is
required.**

| Parameter | Default | Meaning |
|---|---|---|
| f_snow | 1 | 0 temporarily disables while keeping the file |
| snow_t_snow | 0.0 | Temperature threshold below which all precipitation is snow (deg C) |
| snow_t_rain | 2.0 | Temperature threshold above which all precipitation is rain (deg C). In between, rain and snow mix linearly |
| snow_t_melt | 0.0 | Temperature threshold for snowmelt (deg C) |
| snow_ddf | 4.0 | Degree-day factor (mm/degC/day). When unspecified the default is adopted and printed with "(default)" (basis in [the explanation](forcing_models.md) §4) |
| snow_swe0 / fn_snow_swe0 | - / "" | Initial snow water equivalent (mm) (uniform value / distribution; mutually exclusive; omit both to start without snow; cells of the sea mask fn_sw are zeroed) |

Post-interception precipitation is partitioned into rain and snow (all
snow at or below `snow_t_snow`, all rain at or above `snow_t_rain`, a
linear mixture between) and the snow accumulates as snow water equivalent
(SWE). The melt is the degree-day factor times the temperature excess over
the melt threshold, capped by the SWE (equation and a numerical example in
[the explanation](forcing_models.md) §4). Melt is added directly to the
surface water `h` and is not included in the rainfall intensity `pre`.
Refreezing, rain retention within snow and sublimation are not
represented. Initial SWE can melt without new precipitation.

The minimal input to "just try it" is **an empty &list_snow in
fn_snow** (plus the air temperature of fn_meteo). The default
`snow_ddf` = 4 mm/°C/day is the middle of the customary 3–5 of snowmelt
floods in Japanese mountain basins (basis in
[the explanation](forcing_models.md) §4). Guide values of the degree-day
factor (a calibration quantity):

| Type | snow_ddf (mm/degC/day) | Notes |
|---|---|---|
| Forest (under a conifer canopy) | 2-3 | Small because radiation is shaded |
| Open land / sparse forest (default) | 3.5-5 | The observed range of snowmelt floods in Japanese mountain basins |
| Late melt season, open high elevation | 5-7 | Larger with dirty snow and stronger radiation (no seasonal variation is implemented, so give a period average) |
| Snow on a glacier | 3-5 | The ice surface uses gl_ddfi ([Glaciers](glacier.md)) |

**Outputs for this section**: snow water equivalent `Sw0001...` (mm, automatic), included in S_total of the log, restart in `snow.dat`. Melt = decrease of Sw × A; the melt runoff appears as an increase of S_surf and of transect Q ([Output and monitoring](#output-and-monitoring)).

## Output and monitoring

The three ways a field gets written (automatic / flag / riding on a flag) and the area basis of column quantities are explained in [Input and output formats](io.md#how-state-variables-are-written); a reverse lookup from the quantity you want to the output is at the end of that section.

**Fields** (rasters in `result/`, every `dt_file`)

| File | How | Contents |
|---|---|---|
| Pr0001... | f_out_pre = 1 | intensity of the liquid precipitation reaching the ground (mm/h): the given precipitation × runoff_rate after the elevation correction, interception and the rain/snow split (the liquid part); the same quantity as the precipitation entering the water budget |
| Sw0001... | automatic (fn_snow) | snow water equivalent SWE (mm of water; geometric area basis) |

Temperature, interception and evapotranspiration are not written as fields.

**Ledgers and log** (budget checks)

- With snow enabled the S column of Log.txt splits into S_surf / S_grnd /
  S_total, and S_total includes the snow water (S_grnd is 0 without
  groundwater).
- With evapotranspiration, `result/evap.csv` records every `dt_recrd` the
  time `time_s`, the reference PET `pet_ref_mmday` (mm/day) and the
  cumulative evaporated volumes (m³) from the canopy `ev_canopy_m3`,
  surface water `ev_surface_m3`, storages (ponds, dam capture zones)
  `ev_pond_m3`, groundwater `ev_gw_m3` and the total `ev_total_m3`
  (accumulated from the start of the run; reset at restart).
- There is no ledger of interception or snowmelt; derive them by
  difference as below.

**Measurements** (probe and transect columns)

- No forcing-specific column. Read the response to rainfall in the probe
  `h` and the transect Q.

**Restart**

- Snow uses `snow.dat` and the canopy storage of the initial-loss
  interception model `intercept_initloss.dat` automatically. Fixed-ratio
  interception, temperature and evapotranspiration have no saved state.

**How to read and check**

- Precipitation check: liquid water reaching the ground = Σ(Pr × dt / 1000 × A)
  (Pr is the value after interception and the rain/snow split). In a closed
  domain without snow it equals the increase of S_total × number of valid
  cells × A plus `ev_total_m3` − `ev_canopy_m3` of evap.csv (evaporation from
  other than the canopy). The interception is the difference between the given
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

| Feature | Other features required |
|---|---|
| Precipitation | None (works on its own) |
| Interception | Acts when precipitation is present; no mandatory dependency for enabling it |
| Meteorological forcing field | None (used together with a consuming feature) |
| Evapotranspiration (modes 1 and 5) | None |
| Evapotranspiration (modes 2-4) | Calendar date0_c; 3 and 4 also need meteorological forcing and latitude; 4 also needs temp_normal |
| Snowpack / snowmelt | Meteorological forcing; precipitation supplies new snow but is not required to enable the module |
| Glaciers ([dedicated chapter](glacier.md)) | Meteorological forcing + active snowpack/snowmelt; precipitation supplies accumulation but is not required to enable the module |

For worked examples of the settings, see list_precip / list_intercept /
list_meteo / list_evap / list_snow in
[examples/List_samples/](../../../examples/List_samples/en/).

## Tests and examples

- [test/chichibu](../../../test/chichibu/en/README.md): uniform rainfall on a real-terrain catchment, with regression checks for runoff collection and flood-wave propagation.
- [test/prmap](../../../test/prmap/en/README.md): the time units of rainfall distributions (dt_mapunit, dt_maplist), the runoff rate runoff_rate, the holding of precipitation between updates of `dt_prupdate`, and saves and restarts in the middle of a frame and between updates, checked by the depth in a flat closed domain equalling the accumulated rain. It also checks the format of the time column of Log.txt in long runs.
- [test/icevap](../../../test/icevap/en/README.md): equivalence of minimal input and explicitly specified defaults for fixed-rate interception, initial loss and constant evapotranspiration.
- [test/evapdry](../../../test/evapdry/en/README.md): reduction by the dryness of the soil (evap_hglim). In a flat closed domain, the subsurface storage after rain matches the analytical solution (linear, then exponential decay).
- [test/petmelt](../../../test/petmelt/en/README.md): potential evapotranspiration by the Hamon and Thornthwaite formulas and by monthly values (`f_evmodel` = 3, 4 and 2), and degree-day snowmelt. In a flat closed domain the depth and the snow water equivalent match, within rounding, the accumulation by the rule that evaluates the calendar day and the temperature at the end time of the step, and their deviation from the continuously evaluated solution stays within a bound proportional to Δt. The calendar across a leap day is also checked.
- [test/wqsalt](../../../test/wqsalt/en/README.md): time-series input of the potential evapotranspiration (case evts: a triangular series repeated twice by the cyclic forcing; the cumulative evaporation matches the integral at the end of each cycle and exceeds it by (Δt/2)·PET, at most 0.033 mm, in between).
- [test/frost](../../../test/frost/en/README.md): comparison with analytical values for the freezing index and infiltration suppression under constant air temperature.

## What it cannot do, and the limits of accuracy

- **Precipitation is used as given**: the model does not interpolate gauge rainfall in space,
  correct radar rainfall or generate orographic precipitation (build a distribution in
  preprocessing and give it with `prtype` = 3; the only elevation correction is the uniform
  factor above). The values of a `prtype` = 3 distribution stay constant over the frame interval
  `dt_maplist` and are not interpolated between frames.
- **Interception uses simple models**: the fixed interception rate stores no water in the canopy,
  and the initial loss is the simplest form of canopy storage. The free canopy capacity recovers
  only through evapotranspiration (it does not recover without it), and the evaporation rate from
  the canopy is not computed from wind or radiation
  ([explanation §1](forcing_models.md#1-rainfall-interception)).
- **The elevation correction of temperature uses a constant lapse rate**: the correction of a
  uniform temperature does not represent inversions or temperature differences due to slope
  aspect (insolation); when they matter, build a temperature distribution in preprocessing and
  give it instead.
- **Potential evapotranspiration comes from a temperature formula or a given value**: the Hamon and
  Thornthwaite formulas (`f_evmodel` = 3 and 4) are simple methods that use no radiation, wind or
  humidity, and are meant to be calibrated with `evap_kc`. Both are discontinuous at their
  switches. The Hamon formula is 0 below 0 °C and jumps to the formula value at 0 °C. The
  Thornthwaite formula jumps a little where it switches to the high-temperature form at 26.5 °C,
  and above 37.5 °C its value falls as the temperature rises (0 above 58.4 °C). The Thornthwaite
  formula and its high-temperature form are formulas for monthly mean temperatures, and ENCflow
  uses the temperature at the start of the calendar day as is. Daily temperatures swing more than
  monthly means, so they cross the switches more easily and also fall more easily above 37.5 °C
  ([explanation §3](forcing_models.md#3-potential-evapotranspiration-hamon-and-thornthwaite)). The
  temperature at the start of each calendar day sets that day's value, which stays constant within
  the day. There is no
  Penman-Monteith or similar formula. Evapotranspiration is taken, as far as water is available,
  from the canopy storage, then surface water, then storage, then groundwater; the vertical
  distribution of soil moisture, the difference between bare-soil evaporation and plant
  transpiration, and sublimation from snow are not represented
  ([explanation §3](forcing_models.md#3-potential-evapotranspiration-hamon-and-thornthwaite)).
- **Snow uses the degree-day method**: melt depends only on the temperature and the degree-day
  factor (no energy balance is solved), and refreezing, liquid water held in the snow and
  sublimation are not treated. Redistribution of snow by wind (drifts) is not represented either.
- **What has been verified**: interception (fixed, initial loss and two-stage), the time units of
  rainfall distributions and restarts, constant evapotranspiration with the reduction by soil
  dryness, the time series of potential evapotranspiration, potential evapotranspiration by the
  Hamon and Thornthwaite formulas and by monthly values, and the degree-day melt are checked
  against analytical solutions or closed forms (the list above). The check of Hamon and
  Thornthwaite covers only March at 35° N (and, for Thornthwaite, high temperatures in July) and
  confirms that ENCflow computes the formulas as written. No comparison has been made with observed evapotranspiration, snowpack or snowmelt
  runoff (the examples with snow or evapotranspiration are idealized set-ups).

## References

The sources of the models, formulas and default values used in this chapter are collected in the references of [Rainfall and meteorology models explained](forcing_models.md#references).
