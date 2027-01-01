# snowpack_snotel — Ten years of snow water at 33 stations of the US SNOTEL network computed and compared with the daily observations

English mirror of [examples/snowpack_snotel/README.md](../README.md).

This example compares the snow module (`fn_snow`, the degree-day method) with field observations. SNOTEL, the automatic network of
the US Department of Agriculture, measures the snow water equivalent (the depth of water that the snow on the ground would give),
the precipitation and the air temperature every day in the mountains. The example computes the snow water at 33 stations in the
11 western states for the ten years from October 2008 to September 2018, from nothing but the precipitation and the temperature
measured at the same place.

What is compared is how much snow builds up, and when and how fast it melts. The way of the meltwater to the river and the floods
of a catchment are not compared.

**Summary of the results**:

- **With the default coefficients there is too little snow, and it disappears too early.** The annual maximum of the snow water is
  0.69 times the observed one, and the snow is gone 16 days too early (both are medians). Which years have much or little snow is
  reproduced well (median correlation 0.92).
- **The main reason is too much melt in winter and early spring.** The degree-day factor (the depth of water that melts per °C and
  day), derived from the observed loss of snow, grows through the season, from 0.05 in December to 4.0 mm/°C/day in July. The default
  of 4 is the value at the end of the season.
- **Raising the melt threshold (the temperature at which snow starts to melt) from 0 °C to 2 °C brings most stations into agreement.**
  The annual maximum becomes 0.87 times the observed one, and the difference in the day the snow is gone 1 day. Lowering the degree-day
  factor to 2 agrees about as well overall, but melts the snow 30 % too slowly in spring.
- **No single set of coefficients fits all stations.** With the threshold of 2 °C, 26 stations agree better than with the defaults
  and 7 worse. At two stations west of the crest of the Cascade Range, with winter temperatures around 0 °C and much precipitation, the
  annual maximum becomes 1.6 and 2.4 times the observed one. These two agree much better when the temperatures that separate rain from
  snow are also lowered by 1 °C. Check the coefficients with snow observations near the place where you use them.

**Contents**

- [Observations and data](#observations-and-data)
- [Making the input](#making-the-input)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [Choosing the coefficients](#choosing-the-coefficients)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Source of the data and terms of use](#source-of-the-data-and-terms-of-use)
- [Related documents](#related-documents)

## Observations and data

![Position and elevation class of the 33 stations, and their winter temperature and annual maximum of the snow water](figs/stations.svg)

Most SNOTEL stations stand in small openings of mountain forests, and have a snow pillow that weighs the snow, a storage
precipitation gauge and an air temperature sensor (DeWalle et al. 2002). The 33 stations cover a wide range of conditions, with mean
winter temperatures from −10 to +2 °C and mean annual maxima of the snow water from 109 to 1470 mm.

The stations were chosen before looking at any computed result, by the following rule (`fetch_snotel.py --select`).

- **Candidates**: the stations of the 11 western states of the contiguous US that started before 1 October 2008 and are still
  operating.
- **Conditions**: in the daily values of the ten years, no gap in the snow water and the precipitation, and at most 10 missing days
  of temperature. At least 90 % of the temperatures are the reconverted values described below. The mean annual maximum of the snow
  water is at least 100 mm.
- **Choice**: in each state, the stations are examined starting from the lowest, from the one nearest to the median elevation and from the
  highest, and the first that meets the conditions is taken in each case.

The data are in `data_snotel/` (for the source, see "Source of the data and terms of use").

| File | Content |
|---|---|
| `stations.csv` | State, elevation class, number, name, elevation (ft), latitude and longitude of the stations |
| `swe.csv` | Snow water equivalent at the start of the day (inch) |
| `precip.csv` | Precipitation of the day (inch) |
| `temp.csv` | Mean air temperature of the day (°F) |

These errors of the observations matter for reading the results.

- **The temperatures are reconverted values.** The sensor that became the standard of SNOTEL in the 1990s reported values about 1.2 °C too
  high near 0 °C, because the equation that converts its voltage to temperature was off (Brown et al. 2019). More than 90 % of the values
  used here were obtained by applying another equation to the voltage (quality flag C of the database). The daily mean temperatures of the
  station Niwot (number 663) in Colorado and of a station of another network, USCRN (Boulder 14 W), less than 1 km away, were compared for
  6531 days of 2006–2023; the mean difference is −0.11 °C, so the error is gone.
- **The precipitation can be measured too low.** At the same two places, the ratio of the precipitation in November–April is 0.9 on
  average (0.6–1.1 depending on the year). At the 33 stations, the observed annual maximum of the snow water exceeds the total
  precipitation until then in 37 of the 330 station-years. The gauge probably missed part of the snow, or the wind carried snow in.
- **The snow water and the precipitation are recorded in steps of 0.1 inch (2.54 mm).**

## Making the input

`make_init.py` writes the input and the settings from the daily values.

- **One cell is one year of one station.** The 33 columns from west to east are the stations, and the 10 rows from north to south the water
  years (1 October to 30 September). A single run of 366 days computes all years of all stations. No water flows between the cells.
- **Precipitation and temperature**: the daily values are converted to mm and °C and written as one map per day. Missing temperatures
  (70 days in all) are filled by a straight line between the days before and after.
- **Initial snow**: the observed snow water at 0:00 on 1 October (0 in 313 of the 330 station-years, 91 mm at most).
- **Input with more precipitation** (`input_adj/`): on days with less precipitation than the increase of the snow, the precipitation is
  raised to that increase. This input shows the effect of snow missed by the gauge. The total precipitation grows by 10 %.

## Settings of the computation

| Item | Value |
|---|---|
| Time step | 1800 s |
| Computed time | 366 days |
| Grid | 33 × 10 cells (flat; the grid spacing does not affect the snow water) |
| Surface water | All cells are free outfalls (`stage_eta = -999`), which discard rain and meltwater on the spot |
| Rain or snow, `snow_t_snow` and `snow_t_rain` | 0 °C and 2 °C (default) |
| Melt threshold `snow_t_melt` | `base` 0 °C (default), `tm2` 2 °C |
| Degree-day factor `snow_ddf` | 4 mm/°C/day (default) |
| Output | Map of the snow water `Sw` every day |

The degree-day method determines the amount of snow and the speed of melting from the air temperature $`T`$ alone
([background](../../../docs/en/users_guide/forcing_models.md#4-degree-day-snowpack-and-snowmelt)). The share $`s`$ of the precipitation that falls as
snow and the melt $`M`$ of a day are:

```math
s = \min\left(\max\left(\frac{T_r - T}{T_r - T_s},\,0\right),\,1\right),\qquad M = C\,\max(T - T_m,\,0)
```

Here $`T_s`$ and $`T_r`$ are the temperatures that separate rain from snow (`snow_t_snow` and `snow_t_rain`), $`T_m`$ the melt threshold
and $`C`$ the degree-day factor. The melt never exceeds the snow water at the place.

The results of ENCflow differ from the same equations solved once a day by only 0.2 mm (root mean square), and by 3.6 mm at most. A time
step of 600 s changes the NSE (see "Results") by 0.0005 at most. The differences from the observations shown below therefore do not come
from numerical errors, but from the equations and coefficients of the degree-day method and from errors of the input.

## How to run

```bash
cd examples/snowpack_snotel
make              # link to the executable, input and settings (make_init.py)
make run          # the 2 computations (base = defaults, tm2 = melt threshold 2 °C)
make sens         # the 13 sensitivity cases (see "Sensitivity"; optional)
make figs         # figures (Japanese and English) and tables (English)
```

One case takes a few seconds. To run cases side by side on a computer with 4 cores, use for example
`OMP_NUM_THREADS=1 make -j4 sens`. The results are written to `result_<case>/` and the screen output to `Screen_<case>.log`.
`plot_results.py` uses only the cases whose computation has finished.

To try other stations, edit the lines of `data_snotel/stations.csv`, fetch the daily values again with `python3 fetch_snotel.py` (needs a
network connection), and set `nx` in `param.txt` to the number of stations.

## Results

The numbers are taken from the tables printed by `plot_results.py`. Four measures show the agreement.

- **NSE** (Nash–Sutcliffe efficiency): agreement of the daily snow water. 1 is perfect agreement, and 0 is as good as using the mean of the
  observations on every day. It is computed for each station from all days of the ten years.
- **Annual maximum of the snow water**: the ratio (computed / observed) of the ten-year means at each station.
- **Day the snow is gone**: the first day after the annual maximum with at most 2.6 mm of snow water.
- **7-day melt**: the largest decrease of the snow water within 7 days in the year. The ratio is taken in the same way as for the annual
  maximum. It matters for the size of snowmelt floods.

### Seasonal course of the snow

![Seasonal course of the snow water at the 33 stations (10-year mean): observed, computed with the defaults, and computed with the melt threshold of 2 °C](figs/season.svg)

The figure shows all 33 stations (the numbers are the NSE with the defaults → with the threshold of 2 °C).

Table 1 Summary of the 33 stations. "Middle half" is the range of the middle half of the sorted values.

| | Defaults (`base`) | Threshold 2 °C (`tm2`) |
|---|---|---|
| Median NSE | 0.66 | 0.84 |
| Stations with an NSE above 0.8 | 8 | 20 |
| Stations with an NSE below 0.5 | 11 | 4 |
| Ratio of the annual maximum (median and middle half) | 0.69 (0.62–0.84) | 0.87 (0.78–1.04) |
| Difference in the day of the annual maximum (median) | 8 days early | 0 days |
| Difference in the day the snow is gone (median) | 16 days early | 1 day late |
| Size of the difference in the day the snow is gone (mean) | 24 days | 14 days |
| Ratio of the 7-day melt (median) | 0.86 | 0.97 |
| Correlation of the annual maxima from year to year (median) | 0.92 | 0.96 |

- **With the defaults, the annual maximum is smaller than observed at 30 of the 33 stations.**
- **Both computations reproduce which years have much or little snow.** The precipitation and the temperature determine the differences
  between the years; the coefficients shift their level.

![Snow water over the ten years at three stations: those with the highest, the median and the lowest NSE for the threshold of 2 °C](figs/years.svg)

![Observed and computed annual maximum of the snow water and day the snow is gone (330 pairs of station and year)](figs/peak_meltout.svg)

- **The scatter between years and stations remains with the threshold of 2 °C.** The day the snow is gone is off by 14 days on average. The
  error is smaller in years with more snow: 6 days when the observed annual maximum is 500 mm or more, and 20 days when it is below 300 mm.

### Why the default coefficients give too little snow

Summed over the 33 stations and the ten years, the precipitation from 1 October to the day of the observed annual maximum is 1.46 times
the annual maximum of the snow water. In the observations, 1.00 of this remains as snow. In the computations it goes to:

| | Taken as rain | Melted | Snow left |
|---|---|---|---|
| Defaults | 0.34 | 0.49 | 0.63 |
| Threshold 2 °C | 0.34 | 0.25 | 0.87 |

With the defaults, one third of the precipitation that falls until the annual maximum melts away.

![Seasonal change of the degree-day factor derived from the observations, and share of the precipitation that stayed as snow](figs/factors.svg)

Panel (a) of the figure is, for days without precipitation, with at least 50 mm of snow water and with a temperature above 0 °C, the total
decrease of the snow water divided by the total temperature.

Table 2 Degree-day factor (mm/°C/day). "Computed" is an apparent value: the melt that the equation with the threshold of 2 °C gives on the
same days, divided by the temperature.

| Month | Days | Observed (all days) | Median of the stations (middle half) | Computed (threshold 2 °C) |
|---|---|---|---|---|
| 11 | 386 | 0.09 | 0.04 (0.01–0.18) | 1.89 |
| 12 | 480 | 0.05 | 0.01 (0.00–0.12) | 1.64 |
| 1 | 1198 | 0.22 | 0.16 (0.11–0.57) | 1.64 |
| 2 | 1301 | 0.69 | 0.78 (0.35–0.97) | 1.81 |
| 3 | 2531 | 1.52 | 1.58 (0.43–2.14) | 2.06 |
| 4 | 2390 | 2.32 | 2.50 (1.50–2.99) | 2.26 |
| 5 | 1961 | 3.00 | 2.75 (2.52–3.38) | 2.71 |
| 6 | 672 | 3.50 | 3.56 (3.38–3.59) | 3.05 |
| 7 | 86 | 3.99 | – (fewer than 5 stations) | 3.38 |

- **The degree-day factor is small in winter and grows through the season.** The constant 4 is the value of July, and 2.6 times the observed
  value of March. On warm winter days, only the computation loses snow.
- **The literature shows the same trend.** The mean of the values that Fassnacht et al. (2017) derived for 87 SNOTEL stations in the southern
  Rocky Mountains grows from 0.5 in early March to 2.8 in late June (they are slopes of a regression that includes days below 0 °C, so they
  cannot be compared directly with Table 2). For 7 stations in the upper Rio Grande, DeWalle et al. (2002) found a mean of 4.3 (2.9–5.9),
  growing by 0.05–0.10 per day at 4 of them.
- **As reasons for the growth**, Fassnacht et al. (2017) name the increase of solar radiation and of the radiation from the atmosphere, a snow
  surface that absorbs more of the sunlight, and snow that comes closer to 0 °C throughout, so that more of the heat goes into melting.
- **The observed value is the speed at which water leaves the snow.** The weight of the snow includes water held in it. When water that melts
  in winter freezes again inside the snow, the snow water does not decrease. ENCflow does not treat water held in the snow, so its snow water
  decreases by all that melts.

### Rain or snow

Panel (b) of the figure is, for days with at least 5 mm of precipitation, the total increase of the snow water divided by the total
precipitation.

Table 3 Share of the precipitation that stayed as snow.

| Daily mean temperature (°C) | −2 to −1 | −1 to 0 | 0 to 1 | 1 to 2 | 2 to 3 | 3 to 4 |
|---|---|---|---|---|---|---|
| Observed (31 stations) | 0.93 | 0.85 | 0.65 | 0.36 | 0.22 | 0.10 |
| Observed (Marion Forks and Pepper Creek) | 0.91 | 0.66 | 0.36 | 0.06 | 0.01 | 0.00 |
| Computed (default, mixed at 0–2 °C) | 1 | 1 | 0.75 | 0.25 | 0 | 0 |

- **At 31 stations the default separation is about right.** Half of the precipitation stays as snow at 1.0 °C, the middle of the default range.
  In the observations the share changes more gradually, over a wider range of temperatures.
- **At two stations west of the crest of the Cascade Range the separation is 1 °C lower.** Marion Forks (Oregon, 789 m) and Pepper Creek
  (Washington, 652 m) have mean winter temperatures around 0 °C and the largest December–February precipitation of the 33 stations (806 and
  682 mm). Half of the precipitation stays as snow at 0.0 °C, so the default separation gives too much snow.

### Computation with a higher melt threshold

![Annual maximum of the snow water and 7-day melt for different coefficients (medians of the stations)](figs/tradeoff.svg)

- **A lower degree-day factor slows down the melt in spring.** With a factor of 2 the NSE is 0.84, the same as with the threshold of 2 °C, but
  the 7-day melt drops to 0.71 times the observed one. A computation of a snowmelt flood would then underestimate the speed of melting.
- **A higher threshold keeps the speed of melting in spring.** It reduces the melt by a larger share on cooler days. Less snow melts in winter,
  and the snow that is left melts quickly once it is warm, so the 7-day melt is 0.97 times the observed one. The apparent degree-day factor
  grows from 1.6 in January to 3.1 in June, closer to the observed seasonal change (Table 2). In November–February it is still larger than
  observed, so some of the excess melt in winter remains.
- **The threshold of 2 °C was chosen by looking at the results of the ten years at these 33 stations.** This is not an independent
  verification. For the first and the last five years separately, the median NSE is 0.86 and 0.84, almost the same. When only the degree-day
  factor is changed, the best values of the first half, 2 and 2.5 (0.87 each), drop to 0.81 and 0.72 in the second half.

Table 4 The two stations west of the crest of the Cascade Range. The difference in the day the snow is gone is a ten-year mean; + is late.

| Setting | Marion Forks: NSE, ratio of the annual maximum, day the snow is gone | Pepper Creek: NSE, ratio of the annual maximum, day the snow is gone | NSE of the other 31 (median) |
|---|---|---|---|
| Defaults | −0.09, 1.79, +2 days | 0.87, 1.02, −11 days | 0.66 |
| Threshold 2 °C | −3.00, 2.35, +27 days | 0.12, 1.62, +19 days | 0.85 |
| Threshold 2 °C, rain and snow mixed at −1 to 1 °C (`tm2_mixm11`) | 0.57, 1.32, +15 days | 0.92, 0.96, +3 days | 0.85 |

- **With the separation of rain and snow lowered by 1 °C, the two stations agree much better, and the median NSE of the other 31 does not
  change.** Pepper Creek agreed with the defaults only because two errors cancelled: too much snowfall and too much melt.

### Results at each station

Table 5 The 33 stations. The temperature is the mean of December–February; the observed annual maximum and the difference in the day the snow is
gone (computed − observed, days) are ten-year means.

| State | Station | Elevation (m) | Temperature (°C) | Observed annual maximum (mm) | Defaults: ratio of the annual maximum | Defaults: day the snow is gone | Defaults: NSE | 2 °C: ratio of the annual maximum | 2 °C: day the snow is gone | 2 °C: NSE |
|---|---|---|---|---|---|---|---|---|---|---|
| AZ | White Horse Lake | 2192 | +0.7 | 124 | 0.83 | −17 | 0.78 | 1.05 | −9 | 0.78 |
| AZ | Promontory | 2417 | +1.1 | 308 | 0.60 | −49 | 0.42 | 0.75 | −27 | 0.75 |
| AZ | Baldy | 2807 | −1.8 | 175 | 0.67 | −28 | 0.71 | 0.82 | −4 | 0.91 |
| CA | Spratt Creek | 1847 | −0.2 | 150 | 0.62 | −28 | 0.35 | 0.78 | +4 | 0.85 |
| CA | Hagans Meadow | 2359 | −3.0 | 411 | 0.74 | −8 | 0.87 | 0.99 | +17 | 0.80 |
| CA | Leavitt Lake | 2926 | −3.0 | 1470 | 0.50 | −37 | 0.48 | 0.61 | −12 | 0.72 |
| CO | Dry Lake | 2512 | −6.6 | 580 | 0.72 | −15 | 0.77 | 0.86 | 0 | 0.96 |
| CO | Butte | 3106 | −7.0 | 363 | 0.74 | −18 | 0.74 | 0.87 | +1 | 0.94 |
| CO | Grayback | 3542 | −8.0 | 308 | 1.07 | +21 | 0.66 | 1.27 | +34 | 0.16 |
| ID | Sherwin | 972 | −2.4 | 250 | 0.84 | −13 | 0.82 | 1.24 | +15 | 0.64 |
| ID | Wildhorse Divide | 1975 | −5.1 | 366 | 0.66 | −35 | 0.51 | 0.85 | −10 | 0.89 |
| ID | Smiley Mountain | 2908 | −7.5 | 551 | 0.65 | −25 | 0.54 | 0.78 | −5 | 0.84 |
| MT | Garver Creek | 1295 | −6.7 | 297 | 0.90 | −16 | 0.84 | 1.13 | +5 | 0.90 |
| MT | Whiskey Creek | 2070 | −9.4 | 395 | 0.92 | −13 | 0.86 | 1.04 | +2 | 0.97 |
| MT | Carrot Basin | 2804 | −9.8 | 791 | 0.84 | −11 | 0.84 | 0.93 | +3 | 0.98 |
| NV | Taylor Canyon | 1926 | −5.1 | 126 | 0.66 | −5 | 0.71 | 0.86 | +8 | 0.83 |
| NV | Diamond Peak | 2448 | −3.0 | 163 | 0.65 | −23 | 0.36 | 0.92 | 0 | 0.59 |
| NV | Berry Creek | 2850 | −5.9 | 413 | 0.61 | −27 | 0.57 | 0.80 | −6 | 0.92 |
| NM | Signal Peak | 2557 | +1.8 | 109 | 0.56 | −32 | 0.31 | 0.77 | −26 | 0.65 |
| NM | Vacas Locas | 2850 | −3.9 | 237 | 0.69 | −26 | 0.61 | 0.90 | +6 | 0.91 |
| NM | Santa Fe | 3499 | −5.9 | 331 | 0.78 | −26 | 0.67 | 0.99 | −3 | 0.94 |
| OR | Marion Forks | 789 | −0.3 | 267 | 1.79 | +2 | −0.09 | 2.35 | +27 | −3.00 |
| OR | Madison Butte | 1570 | −1.7 | 141 | 0.53 | −28 | 0.26 | 0.70 | −14 | 0.52 |
| OR | Aneroid Lake #2 | 2265 | −6.0 | 637 | 0.87 | −20 | 0.79 | 1.06 | +1 | 0.95 |
| UT | Little Bear | 1993 | −3.1 | 280 | 0.62 | −43 | 0.45 | 0.81 | −12 | 0.84 |
| UT | Timberline | 2658 | −6.9 | 242 | 0.88 | −2 | 0.90 | 1.00 | +19 | 0.87 |
| UT | Brown Duck | 3222 | −8.8 | 500 | 0.79 | −10 | 0.88 | 0.92 | +8 | 0.96 |
| WA | Pepper Creek | 652 | +0.3 | 248 | 1.02 | −11 | 0.87 | 1.62 | +19 | 0.12 |
| WA | Blewett Pass | 1292 | −2.9 | 358 | 0.82 | −12 | 0.80 | 1.09 | +9 | 0.85 |
| WA | Touchet | 1682 | −3.0 | 790 | 0.63 | −20 | 0.59 | 0.84 | −3 | 0.91 |
| WY | Cole Canyon | 1807 | −5.4 | 165 | 0.41 | −54 | −0.17 | 0.49 | −26 | 0.16 |
| WY | Grave Springs | 2609 | −8.1 | 267 | 0.41 | −35 | 0.09 | 0.62 | −17 | 0.55 |
| WY | Hobbs Park | 3072 | −8.6 | 526 | 0.57 | −23 | 0.47 | 0.76 | −2 | 0.84 |

Besides the two stations of Table 4, the stations with poor agreement have the following features.

- **Grayback (Colorado) becomes worse with the threshold of 2 °C.** The snow melts fast there for the temperature: the observed degree-day factor is
  5.7 in March–April and 8.2 in May–July, the largest of the 33. The computed melt is too slow, and the snow stays 34 days too long.
- **Cole Canyon and Grave Springs (Wyoming) have too little snow even with the threshold of 2 °C.** Their degree-day factor in March–April is
  only 0.7: the snow hardly decreases even on warm days.
- **Leavitt Lake (California) lacks precipitation.** The observed annual maximum of the snow water is 1.14 times the total precipitation until
  then. With the precipitation raised to the increase of the snow (`tm2_adj`), the NSE becomes 0.94.

## Sensitivity

Computations with other coefficients and another input (`make sens`).

Table 6 Sensitivity: medians of the 33 stations. In the difference of the day the snow is gone, + is late.

| Case | Changed setting | NSE | NSE, first 5 years | NSE, last 5 years | Ratio of the annual maximum | Day the snow is gone (days) | Ratio of the 7-day melt |
|---|---|---|---|---|---|---|---|
| `base` | Defaults | 0.66 | 0.71 | 0.53 | 0.69 | −16 | 0.86 |
| `tm1` | Melt threshold 1 °C | 0.80 | 0.85 | 0.73 | 0.80 | −6 | 0.92 |
| `tm2` | Melt threshold 2 °C | 0.84 | 0.86 | 0.84 | 0.87 | +1 | 0.97 |
| `tm3` | Melt threshold 3 °C | 0.82 | 0.86 | 0.81 | 0.97 | +8 | 1.03 |
| `tm4` | Melt threshold 4 °C | 0.77 | 0.74 | 0.75 | 1.04 | +16 | 1.06 |
| `ddf15` | Degree-day factor 1.5 | 0.82 | 0.80 | 0.83 | 0.85 | +14 | 0.67 |
| `ddf20` | Degree-day factor 2 | 0.84 | 0.87 | 0.81 | 0.80 | +4 | 0.71 |
| `ddf25` | Degree-day factor 2.5 | 0.81 | 0.87 | 0.72 | 0.76 | −2 | 0.77 |
| `ddf30` | Degree-day factor 3 | 0.77 | 0.81 | 0.69 | 0.73 | −8 | 0.82 |
| `ddf50` | Degree-day factor 5 | 0.56 | 0.59 | 0.47 | 0.66 | −22 | 0.85 |
| `mix13` | Rain and snow mixed at 1–3 °C | 0.68 | 0.73 | 0.62 | 0.70 | −13 | 0.88 |
| `tm2_mix13` | Threshold 2 °C, mixed at 1–3 °C | 0.86 | 0.85 | 0.83 | 0.92 | +2 | 0.99 |
| `tm2_mixm11` | Threshold 2 °C, mixed at −1 to 1 °C | 0.85 | 0.88 | 0.81 | 0.85 | −1 | 0.91 |
| `adj` | More precipitation | 0.77 | 0.81 | 0.74 | 0.90 | −11 | 0.96 |
| `tm2_adj` | Threshold 2 °C, more precipitation | 0.84 | 0.86 | 0.84 | 1.08 | +4 | 1.05 |

- **Both the melt threshold and the degree-day factor matter.** Raising the factor from 4 to 5 makes the agreement even worse.
- **The separation of rain and snow has little effect on the medians of the 31 stations other than the two west of the Cascade crest.** At
  those two it has a large effect: with the threshold of 2 °C, raising it by 1 °C lowers the NSE at Marion Forks to −7.87.
- **Snow missed by the gauge explains part of the shortage of snow.** With more precipitation, the annual maximum becomes 0.90 times the
  observed one even with the default coefficients. The snow is still gone 11 days too early, however. When you fit the coefficients, look not only at
  the amount of snow but also at the day it is gone and the speed of melting.

## Choosing the coefficients

- **With observations of the snow water nearby**: compute with the precipitation and the temperature of that place and fit the melt threshold.
  Where winter temperatures are around 0 °C, also fit the separation of rain and snow. When the best threshold from 0 to 4 °C was chosen for each of the
  33 stations in the first five years, the median NSE of the last five years was 0.90 (defaults 0.53, threshold of 2 °C everywhere 0.84).
- **Without observations**: of the 31 stations other than the two west of the Cascade crest, 26 agreed better with a melt threshold of 2 °C than
  with the default, and 5 worse. To try it in mountains with a similar climate, use the following setting. Compare it with a run with the defaults
  to see how much the coefficients matter.

  ```fortran
  &list_snow
    snow_t_melt = 2.0
  /
  ```

- **There is one set of coefficients for the whole domain.** In a domain with different elevations and climates, the error grows with the distance from
  the place where they were fitted.

For reference, the handbook of the US Department of Agriculture (NRCS 2004) states that the degree-day factor varies with the season and the place, that
typical values are 1.6–6.0 mm/°C/day, and that 2.74 is often used when there is no other information.

## What this model cannot represent, and the limits of accuracy

- **Only 33 places in the mountains of the western US.** The snow of Japan has not been compared. In regions with winter temperatures around 0 °C and much
  precipitation, the result probably depends strongly on the separation of rain and snow and on the melt in winter, as at the two stations of Table 4.
- **The degree-day factor does not change with the season.** The higher threshold is an approximate substitute. Some of the excess melt in winter remains.
- **Water held in the snow, refreezing, sublimation and drifting snow are not treated.** Part of the seasonal change of the degree-day factor and the error at
  places such as Leavitt Lake come from this.
- **The computation uses daily mean temperatures.** With hourly temperatures the snow also melts in the daytime of days whose mean is below the threshold, so the
  same coefficients give another result.
- **The values are for the point of the station.** Snow in a forest opening does not necessarily represent the mean of a catchment. Differences due to the
  aspect of the slope, forest and wind have not been checked.
- **Snowmelt floods are not compared.** The way of the meltwater to the river and the discharge of a catchment are outside the scope of this example.

## Source of the data and terms of use

The daily values in `data_snotel/` are data of the following network. They were obtained with `fetch_snotel.py` from the AWDB REST API
(`https://wcc.sc.egov.usda.gov/awdbRestApi/`) on 24 December 2026.

- U.S. Department of Agriculture, Natural Resources Conservation Service: Snow Telemetry (SNOTEL) network, daily data.

They are data of an agency of the US government and in the public domain in the US. The Department of Agriculture asks for the source to be named. The data
are subject to later revision, so the values can differ when they are fetched again. The only processing is the choice of stations and years and the
arrangement in tables; the units are the original ones (inch, °F).

The values of USCRN (U.S. Climate Reference Network, National Oceanic and Atmospheric Administration) used to check the temperature are not included in the
repository.

## References

- Brown, C. R., Domonkos, B., Brosten, T., DeMarco, T. and Rebentisch, A. (2019): Transformation of the SNOTEL temperature
  record – methodology and implications. *Western Snow Conference 2019*. (The error in the conversion of the temperature sensors and the equation to
  convert the values again.)
- DeWalle, D. R., Henderson, Z. and Rango, A. (2002): Spatial and temporal variations in snowmelt degree-day factors computed
  from SNOTEL data in the Upper Rio Grande Basin. *Western Snow Conference 2002*, 73–80.
- Fassnacht, S. R., López-Moreno, J. I., Ma, C., Weber, A. N., Pfohl, A. K. D., Kampf, S. K. and Kappas, M. (2017):
  Spatio-temporal snowmelt variability across the headwaters of the Southern Rocky Mountains. *Frontiers of Earth Science*,
  11(3), 505–514. doi:10.1007/s11707-017-0641-4
- NRCS (2004): *National Engineering Handbook*, Part 630 Hydrology, Chapter 11 Snowmelt. U.S. Department of Agriculture.

## Related documents

- [Rainfall and weather](../../../docs/en/users_guide/forcing.md) (settings and output of snow and snowmelt, what it cannot do)
- [Background: degree-day snowpack and snowmelt](../../../docs/en/users_guide/forcing_models.md#4-degree-day-snowpack-and-snowmelt)
  (equations and grounds of the defaults)
- [Verification cases test/petmelt](../../../test/petmelt/en/README.md) and [test/meteo](../../../test/meteo/en/README.md) (the degree-day method and the
  temperature input are computed as the equations say)
- [Example snowmelt_frost](../../snowmelt_frost/en/README.md) (spring floods with snowmelt and frozen ground)
- [List of examples](../../README.en.md)
