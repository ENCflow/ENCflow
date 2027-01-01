# snowmelt_frost — snowmelt, frozen ground and the spring flood (does the same snow give a different flood when the ground freezes differently?)

English mirror of [examples/snowmelt_frost/README.md](../README.md)

Much of the water in rivers in spring is melted snow. If the meltwater soaks into the ground, it reaches the river through
the soil over several days, but if the ground is frozen, it flows over the frozen ground and reaches the river at once. How
the ground freezes depends not only on the cold of the winter but also on when the snow falls (because snow insulates the
ground). This example, on a model catchment of two slopes and a valley,

1. compares the floods under the same snowpack (200 mm) and the same spring temperatures, changing only how the ground is
   frozen (stage A), and
2. keeps the winter snowfall the same and changes only when the snow falls, to see whether the way the winter goes changes
   the spring flood (stage B).

The values are schematic, chosen to show the phenomena clearly; this is not a reproduction of a real catchment. The
frozen-ground model is the simplest one, lowering the infiltration capacity by a freezing index accumulated from the air
temperature, and it does not compute how the permeability of frozen soil depends on the soil moisture before freezing (the
frozen dry soil of stage A is a case represented by a parameter instead). No rain is given; the floods come from snowmelt
only (see "What this model cannot represent" below).

**Key results** (numbers in "Results" below)

- If the ground is not frozen, meltwater soaks in and comes out later through the soil (62 % of the melt leaves during the
  melt, the centroid of the outflow lags by 4.2 days, and the soil water rises by up to 82 mm).
- If snow insulates frozen ground, the ground does not thaw until the snow has almost gone, and nearly all the melt (99 %)
  leaves at once. The peak outflow is 1.9 times that of unfrozen ground, and almost nothing enters the soil.
- Without snow insulation, frozen ground thaws within days once melting starts. Only the peak of the first warm days, while
  the ground is still frozen, is higher (1.2 times), and the later melt soaks in.
- If 5 % of the infiltration capacity (1 mm/h) remains when frozen (a proxy for frozen dry soil), outflow increases only on
  the days when the melt exceeds 1 mm/h (peak 1.4 times). If the remaining capacity exceeds the strongest melt (1.4 mm/h),
  the result is the same as for unfrozen ground.
- With the same 200 mm of snow, if the snow comes before the cold, the ground hardly freezes (infiltration reduction factor
  0.81 as a basin mean at melt onset) and the flood is the same as without frozen ground. If the snow comes after the ground
  has cooled, the frozen ground stays under the snow until spring, the peak is 1.6 times larger, all the melt leaves at once,
  and nothing enters the soil. The winter temperature is the same; only the time the snow falls differs.
- In real catchments, the effect of frozen ground has been reported to show on small plots and in extreme events and to be
  hard to see in large catchments (Shanley & Chalmers 1999). The differences in this example are for a model catchment with
  uniform soil, uniform snow and no rain.

**Contents**

- [What happens with real frozen ground and snowmelt floods](#what-happens-with-real-frozen-ground-and-snowmelt-floods)
- [Mechanisms needed to reproduce it](#mechanisms-needed-to-reproduce-it)
- [Geometry and setup](#geometry-and-setup)
- [How to run](#how-to-run)
- [Results](#results)
- [What this model cannot represent (differences from the real phenomena)](#what-this-model-cannot-represent-differences-from-the-real-phenomena)
- [Notes](#notes)
- [Entry points for sensitivity experiments](#entry-points-for-sensitivity-experiments)
- [Related documents](#related-documents)

## What happens with real frozen ground and snowmelt floods

- **Infiltration into frozen soil**: Granger et al. (1984) divided how readily snowmelt infiltrates frozen Canadian Prairie
  soils into three classes: unlimited, limited and restricted. Zhao & Gray (1999) gave an expression for snowmelt
  infiltration into frozen soils in terms of, among others, the saturation of the soil by water and ice together. Soil that
  was wetter before freezing passes less water once frozen.
- **Decreasing frost depth in Tokachi**: Hirota et al. (2006) showed that the annual maximum frost depth in Memuro,
  Tokachi, Hokkaido, decreased significantly over the 20 years 1986–2005, and that the cause was not rising air temperature
  but thick snow cover forming in early winter and insulating the ground. The annual maximum frost depth correlates well
  with a freezing index that combines air temperature and snow cover.
- **Snow insulation and snowmelt infiltration**: Iwata et al. (2010) compared, in a field in Tokachi, a plot where snow was
  removed to enhance freezing with a plot under natural snow. The maximum frost depth was 0.43 m in the snow-removal plot
  and 0.11 m in the natural plot. In the natural plot, meltwater infiltrated unimpeded by the thin frozen layer; in the
  snow-removal plot, the thick frozen layer impeded infiltration and generated 63 mm of runoff. They conclude that changes
  in the timing and thickness of snow cover greatly change the frost depth and the movement of soil water.
- **How it shows at the catchment scale**: Shanley & Chalmers (1999) showed at Sleepers River, Vermont, USA, that the frost
  depth varies greatly from year to year in inverse relation to snow depth (annual maximum 70–390 mm). In a 111 km²
  catchment the runoff ratio in the snowmelt period had no significant correlation with the annual maximum frost depth,
  while in a 59 ha agricultural catchment the hypothesis that frozen soil increases runoff appeared to be supported. The
  enhancement of runoff by soil frost is evident on small plots and in extreme events such as rain on frozen snow-free soil;
  in large catchments it is often masked by meltwater storage in the snowpack, differences in melt timing with elevation and
  aspect, forest, and the timing of thawing relative to the runoff peak.

## Mechanisms needed to reproduce it

![Schematic of the mechanisms](figs/mechanism.svg)

A schematic of real frozen ground and snowmelt floods (not a model result; the scale is exaggerated). (a) On unfrozen
ground, meltwater soaks in and reaches the river slowly through the soil. (b) On frozen ground, meltwater flows over the
ground and reaches the river at once. (c) If snow comes before the cold, the snow insulates and the ground freezes only
shallowly. (d) If snow comes after the ground has cooled, the snow covers deeply frozen ground, which thaws late even during
the spring melt.

| Real phenomenon | How ENCflow represents it | Settings |
|---|---|---|
| Air temperature (falling with elevation) | A temperature time series at the outlet elevation, with a lapse rate applied by elevation | `fn_meteo` (`tempval`, `f_temp_lapse = 1`, `temp_lapse`, `temp_zref`) |
| Snow accumulates and melts | Degree-day method: precipitation at 0 °C or below is added to the snow water equivalent as snow, and melt is the excess over 0 °C × the degree-day factor. Meltwater is added to the surface water | `fn_snow` (`snow_ddf`, `snow_swe0`), snowfall in `&list_precip` |
| The ground freezes and thaws | Freezing index: grows with degree-days below 0 °C and decreases with degree-days above (with a cap) | `f_gwfrost = 1`, `fro_fi0`, `fro_fimax`, `fro_ct` |
| Frozen ground passes little water | The infiltration capacity is multiplied by the reduction factor max(fro_fmin, 1 − freezing index/fro_fifull) | `fro_fifull`, `fro_fmin` |
| Snow insulates the ground | The change of the freezing index is multiplied by exp(−snow water equivalent/fro_swe0) (both freezing and thawing are slow under snow) | `fro_swe0` |
| Water that soaked in flows through the soil and seeps out in the valley | Green-Ampt infiltration and lateral flow in the soil layer (Dupuit approximation). Cells whose soil is full release water to the surface | `f_gwvertical = 2`, `f_gwlateral = 1`, `gw_ksv_mmh`, `gw_ksh_mmh`, `sd0`, `sy0` |
| Catchment outlet | The outlet cell is kept empty by a prescribed stage (surface water and soil water both leave here) | `&list_bound_stage` (`stage_eta = -999`) |

## Geometry and setup

![Setup](figs/setup.webp)

The setup, drawn only from the inputs written by gen_case.py and the snowfall in param_*.txt (not a model result). (a) The
model catchment. The valley descends to the north (valley-floor slope 0.05), and the slopes on both sides run 500 m from the
valley floor to the ridges (slope 0.2). The outlet cell at the north end is kept empty, and surface flow is measured across
the full width of the row just south of it. (b) Stage A temperature. It warms by 0.3 °C a day, with warm days on days 16–19
and 24–27. (c) Stage B temperature and snowfall, over 200 days from 1 November with the same temperature. The 200 mm of
snow falls either before the cold (days 28–43) or after the ground has cooled (days 95–110).

| Item | Value | Source / basis |
|---|---|---|
| Catchment | 1050 m east–west × 1500 m north–south (1.58 km²), 50 m grid. Valley floor at the outlet 100 m, highest point of the ridges 272 m | assumed |
| Soil layer | 1.5 m thick, specific yield 0.25, infiltration capacity 20 mm/h (constant), lateral hydraulic conductivity 1×10⁻³ m/s. Initial soil water 5 % of the capacity (close to drained) | assumed. The lateral conductivity is within the guide for forested catchments in the groundwater chapter of the users guide (1000–10000 mm/h) |
| Lapse rate | 0.65 °C/100 m | default |
| Snowmelt | degree-day method, factor 4 mm/°C/day. Rain–snow threshold default (0–2 °C) | default (middle of the compilation of Hock 2003; supplement of the users guide) |
| Snow | stage A: 200 mm at the start (uniform). Stage B: 200 mm of snowfall spread over 15 days | assumed |
| Freezing index and reduction factor | fro_fifull = 20 °C·day (default), fro_fimax = 40 °C·day, fro_ct = 1. The frozen ground of stage A starts with a freezing index of 30 °C·day | defaults. fro_fimax as recommended in the users guide (1–2 times fro_fifull) |
| Snow insulation | fro_swe0 = 0.03 m | chosen so that, with the Stefan conversion (frost depth ≈ 0.06√freezing index m; users guide supplement §8), it gives freezing indices (3–4 and 40–50) matching the frost-depth contrast of Iwata et al. (2010) (natural snow 0.11 m, snow removed 0.43 m). Smaller than the guide in the users guide (0.05–0.2 m) |
| Proxy for frozen dry soil | fro_fmin = 0.05 (5 % of the infiltration capacity, 1 mm/h, remains when frozen) | assumed (the model does not compute the permeability of frozen soil from soil moisture) |
| Time step | 10 s | Courant number 0.25 or less ("Notes" below) |

There are 7 runs.

| Run | Contents |
|---|---|
| `spring_unfrozen` | stage A. Unfrozen ground (frozen ground not computed) |
| `spring_frozen` | stage A. Frozen ground (initial freezing index 30 °C·day). No snow insulation |
| `spring_frozen_snow` | stage A. `spring_frozen` with snow insulation added |
| `spring_frozen_dry` | stage A. `spring_frozen_snow` with 5 % of the infiltration capacity remaining when frozen (proxy for frozen dry soil) |
| `winter_early_snow` | stage B. 200 mm of snow before the cold (days 28–43) |
| `winter_late_snow` | stage B. 200 mm of snow after the ground has cooled (days 95–110) |
| `winter_nofrost` | stage B. The snow of `winter_early_snow`, without frozen ground (control) |

| File | Contents |
|---|---|
| `gen_case.py` | writes the ground elevation, the domain mask and the `&list_meteo` temperatures of stages A and B to `data/` (called by make) |
| `param_*.txt` | the 7 runs above |
| `plot_setup.py` | the schematic and setup figures above (drawn only from the inputs; usable before running; the argument `en` gives the English version) |
| `plot_results.py` | the result figures and tables below (with the argument `en`, the English version to `en/figs/`) |

## How to run

```bash
cd examples/snowmelt_frost
make                      # links to the executables in bin/ and the inputs
python3 plot_setup.py     # schematic and setup figures (can be drawn before running)
make -j4 run              # the 7 runs (about 7 minutes with 4 in parallel, about 25 minutes one at a time)
python3 plot_results.py   # result figures and tables
```

## Results

The outflow at the outlet is the hourly decrease of the catchment storage (snow, surface and soil) with the snowfall added
back: all the water leaving through the outlet cell over the surface and through the soil. Snowmelt is the decrease of the
basin-mean snow water equivalent (+ snowfall), and the infiltration reduction factor is a basin mean (1 = unfrozen, 0 = passes
no water).

### Stage A: the same snow and spring temperatures, changing only how the ground is frozen

![Stage A results](figs/spring.svg)

(a) Outflow at the outlet and basin snowmelt (grey, as discharge). On frozen ground with snow insulation (purple), the
outflow follows the snowmelt exactly. On unfrozen ground (green), the outflow is lower, delayed and lasts longer. (b) The
infiltration reduction factor and the basin-mean snow water equivalent (dotted). Without insulation (orange) the ground
thaws on days 19–26; with insulation (purple, yellow) it thaws from day 26, when the snow has almost gone. (c) Soil water.
On unfrozen ground the melt is stored in the soil (up to 82 mm more); on frozen ground with insulation it hardly increases.

| Run | Reduction factor at melt onset | Peak outflow (m³/s) | Day of peak | Outflow during melt / melt | Max soil-water gain (mm) | Lag of outflow (d) |
|---|---:|---:|---:|---:|---:|---:|
| `spring_unfrozen` | 1.00 | 0.318 | 25.9 | 62 % | 82 | 4.2 |
| `spring_frozen` | 0.00 | 0.375 | 19.0 | 64 % | 77 | 2.7 |
| `spring_frozen_snow` | 0.00 | 0.595 | 25.7 | 99 % | 0 | 0.4 |
| `spring_frozen_dry` | 0.05 | 0.431 | 25.7 | 67 % | 69 | 3.9 |

"During melt" is from when the catchment snow starts melting until it is gone (days 13.6–27.3), and "lag of outflow" is the
difference between the time centroids of outflow and melt. Over the 60 days, every case releases the 200 mm of melt plus
the water drained from the initial soil water (4–7 mm). What differs is when it leaves and whether it enters the soil.

- **Snow insulation keeps the ground frozen**: with insulation, the freezing index hardly decreases while the snow is thick
  (the reduction factor stays 0), and the ground starts to thaw only on day 26, when the snow has almost gone. The melt of
  the second warm days therefore also flows over the surface, and the peak is 1.9 times that of unfrozen ground
  (0.595 m³/s). Without insulation, the ground thaws in the first half of the melt, and only the first warm days (day 19),
  while the ground is frozen, give a higher peak (1.2 times). Opposite to stage B, insulation here works towards a larger
  flood.
- **Remaining capacity and melt intensity**: if 1 mm/h of infiltration capacity remains when frozen, the melt of the first
  warm days (up to 0.85 mm/h) all soaks in, and on the second (up to 1.35 mm/h) only the part above 1 mm/h flows over the
  surface (peak 1.4 times). If the remaining capacity exceeds the strongest melt (in this setting, fro_fmin of 0.07 or
  more), the result equals that of unfrozen ground. The effect of frozen ground depends not only on whether the ground is
  frozen but also on how much infiltration capacity the frozen soil keeps (set by the soil moisture before freezing).

### Stage B: the same snowfall, changing only when the snow falls

![Stage B results](figs/winter.svg)

(a) Infiltration reduction factor (solid) and snow water equivalent (dotted) through the winter. If the snow comes before
the cold (blue), the reduction factor stops at 0.85 and falls only to 0.81 through the winter. If the snow comes after the
ground has cooled (purple), the ground freezes fully (0) in December before the snow, stays frozen under the snow until
spring, and thaws only from day 160, after the snow has gone. (b) Spring outflow at the outlet. Snow before the cold (blue,
dashed) coincides with no frost (green). (c) Soil water.

| Run | Reduction factor at melt onset | Peak outflow (m³/s) | Day of peak | Outflow during melt / melt | Max soil-water gain (mm) | Lag of outflow (d) |
|---|---:|---:|---:|---:|---:|---:|
| `winter_early_snow` | 0.81 | 0.327 | 154.6 | 77 % | 93 | 5.1 |
| `winter_late_snow` | 0.00 | 0.527 | 154.0 | 100 % | 0 | 0.1 |
| `winter_nofrost` | 1.00 | 0.327 | 154.6 | 77 % | 93 | 5.1 |

("During melt" is days 140.4–160.8. Totals over days 120–200)

- **The way the winter goes changes the spring flood**: the winter temperature and the amount of snow are the same; only the
  time the snow falls differs. In the winter with snow before the cold, the reduction factor at melt onset is 0.81 as a
  basin mean (0.64 on the highest ridge), and the remaining capacity (12.8 mm/h or more) is much larger than the melt (up to
  1.2 mm/h), so the flood is the same as without frozen ground. In the winter with snow after the cold, all the melt leaves
  during the melt, the peak is 1.6 times larger, and nothing at all enters the soil (the spring groundwater recharge is
  lost).
- **Indicative frost depth**: with the Stefan conversion of the users guide (frost depth ≈ 0.06√freezing index m), the
  winter with snow before the cold has a freezing index of about 4 (basin mean), about 0.12 m, and the winter with snow
  after the cold has the cap of 40, about 0.38 m. The snow insulation fro_swe0 is chosen to approach the contrast of
  Iwata et al. (2010) between the natural snow plot (0.11 m) and the snow-removal plot (0.43 m) (table above).

**Check**: at the valley-floor cell just above the outlet (elevation 100 m; the reference of the temperature, so no lapse
rate applies), the daily snow water equivalent and reduction factor are compared with values computed from the given
temperature with the degree-day method and the freezing-index formula in 10-second steps. The snow water equivalent
differs by less than 0.001 mm in stage A and by 0.004 mm or less in stage B, and the reduction factor by less than 0.0001
(the stage B difference comes from the handling of the snowfall time series).

## What this model cannot represent (differences from the real phenomena)

- **Dependence on soil moisture before freezing**: the permeability of real frozen soil varies greatly with the soil
  moisture before freezing (the saturation by water and ice) (Granger et al. 1984, Zhao & Gray 1999). The reduction factor
  of the model is set only by the freezing index accumulated from the air temperature, independent of soil moisture. Frozen
  dry soil can only be represented by fro_fmin instead, a value to be fitted to runoff observations.
- **Soil temperature, frost depth and heat from below**: the model does not solve soil temperature or frost depth, and snow
  insulation only slows the change of the freezing index. If the cold continues, the freezing index grows slowly even under
  deep snow (even in the winter with snow before the cold, the reduction factor falls from 0.85 to 0.81 through the winter),
  and heat from below never thaws the frozen layer under the snow from beneath.
- **Degree-day snowmelt**: melt by solar radiation, wind and the heat of rain is folded into the degree-day factor.
  Retention and refreezing of water in the snowpack and refreezing of meltwater in the ground (formation of ice layers) are
  not treated.
- **No rain**: rain on frozen snow-free ground (which Shanley & Chalmers 1999 cite as an example where the frozen-ground
  effect is evident) and rain on snow are not computed (they can be computed by giving rain, but are outside this example).
- **Uniform soil and snow**: there are no differences between forest and farmland, no differences in melt and freezing with
  slope aspect, and no snowdrifts. Shanley & Chalmers (1999) report that these mask the frozen-ground effect in large
  catchments.
- **A small model catchment**: the channel is not resolved; the valley-floor cells act as the river. Evapotranspiration and
  sublimation are not included.

## Notes

- **Total outflow and surface flow**: the outlet cell releases both surface water and soil water, so the total outflow is
  computed from the hourly decrease of storage. The surface-flow transect measures 88–95 % of the total outflow; the rest
  enters the outlet cell through the soil (most of the water that soaked in seeps out onto the valley floor before the
  outlet).
- **Time column of Log.txt**: from 1000 hours the time column becomes hours:minutes:seconds in the same width
  (`hhhhhh:mm:ss`; input/output chapter of the users guide). plot_results.py counts time by the order of the Log lines,
  one per hour.
- **Time step**: with dt = 10 s the Courant number is at most 0.25. Compared with dt = 5 s in a prototype configuration, the
  peak discharge agreed to 4 digits and the hourly outflow differed by at most 1.7 % of the peak. With dt = 30 s the Courant
  number reached 0.7 and the discharge sometimes jumped (surface water held back and then released at once).
- **Strong dependence on the snow insulation**: with fro_swe0 at the lower end of the guide, 0.05 m, even the winter with
  snow before the cold reaches a freezing index at melt onset of 12 at the outlet elevation (reduction factor 0.4) and 21 on
  the highest ridge (passes no water), and the difference in stage B becomes smaller (values computed from the given
  temperature and snowfall with the formula). fro_fifull, fro_fimax and fro_ct also directly set how the ground freezes and
  when it thaws. All are in practice fitted to observations of runoff or frost depth.
- **Initial state**: the frozen ground of stage A is given by an initial freezing index (30 °C·day), not computed from a
  winter. The initial soil water is 5 % of the capacity; starting from wet soil increases the water leaving during the melt.
- **The warm days are given**: the periods of warm days in stages A and B are given to create flood peaks.

## Entry points for sensitivity experiments

- `fro_swe0` (snow insulation): how much the winter with snow before the cold freezes; the size of the difference in stage B.
- `fro_fmin` (capacity remaining when frozen) and `gw_ksv_mmh` (infiltration capacity): whether the frozen-ground effect
  appears, through the ratio of the remaining capacity to the melt intensity.
- `fro_fifull`, `fro_fimax`, `fro_ct`: the strength of freezing and when the ground thaws in spring.
- `snow_ddf` (degree-day factor) and the temperature in gen_case.py (strength of the warm days): melt intensity and peaks.
- Timing of snowfall (`prval` in the param files): where, between before the cold and after it, the freezing switches.
- `gw_ksh_mmh` (lateral hydraulic conductivity) and `sd0` (soil depth): the delay until the water that soaked in comes out.

## Related documents

- [docs/en/users_guide/forcing.md](../../../docs/en/users_guide/forcing.md) — snow and snowmelt (degree-day method) and air temperature
- [docs/en/users_guide/gwflow.md](../../../docs/en/users_guide/gwflow.md) — infiltration suppression by frozen ground (f_gwfrost) and lateral flow in the soil
- [docs/en/users_guide/gwflow_models.md](../../../docs/en/users_guide/gwflow_models.md) — equations of the freezing index and the reduction factor (§8)
- [docs/en/users_guide/forcing_models.md](../../../docs/en/users_guide/forcing_models.md) — degree-day method (§4)
- [docs/en/users_guide/runoff_guide.md](../../../docs/en/users_guide/runoff_guide.md) — primer on rainfall-runoff (how the paths of water differ with climate and land)
- [test/frost](../../../test/frost/en/README.md) — analytical verification of infiltration suppression by frozen ground
- developer.md §159 (record of this example; Japanese only)

## References

- Granger, R. J., Gray, D. M., Dyck, G. E. (1984): Snowmelt infiltration to frozen Prairie soils. *Canadian Journal of
  Earth Sciences*, 21(6), 669–677. https://doi.org/10.1139/e84-073 (indexed abstract only checked)
- Zhao, L., Gray, D. M. (1999): Estimating snowmelt infiltration into frozen soils. *Hydrological Processes*, 13,
  1827–1842. (bibliographic data and a secondary account of the content only checked)
- Hirota, T., Iwata, Y., Hayashi, M., Suzuki, S., Hamasaki, T., Sameshima, R., Takayabu, I. (2006): Decreasing soil-frost
  depth and its relation to climate change in Tokachi, Hokkaido, Japan. *Journal of the Meteorological Society of Japan*,
  84(4), 821–833. https://doi.org/10.2151/jmsj.84.821 (abstract only checked)
- Iwata, Y., Hayashi, M., Suzuki, S., Hirota, T., Hasegawa, S. (2010): Effects of snow cover on soil freezing, water
  movement, and snowmelt infiltration: A paired plot experiment. *Water Resources Research*, 46, W09504.
  https://doi.org/10.1029/2009WR008070 (abstract only checked)
- Shanley, J. B., Chalmers, A. (1999): The effect of frozen soil on snowmelt runoff at Sleepers River, Vermont.
  *Hydrological Processes*, 13(12–13), 1843–1857. https://doi.org/10.1002/(SICI)1099-1085(199909)13:12/13%3C1843::AID-HYP879%3E3.0.CO;2-G
  (abstract only checked)
- Hock, R. (2003): Temperature index melt modelling in mountain areas. *Journal of Hydrology*, 282, 104–115. (bibliographic
  data only checked; cited in the users guide supplement)
- Andersland, O. B., Ladanyi, B. (2004): *Frozen Ground Engineering*, 2nd ed. Wiley. (Stefan formula; bibliographic data
  only checked; cited in the users guide supplement)
