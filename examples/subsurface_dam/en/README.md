# subsurface_dam — tides across the cutoff wall of a subsurface dam, compared with field observations

English mirror of [examples/subsurface_dam/README.md](../README.md).

A subsurface dam stores groundwater behind a wall built underground that lets little water through (a cutoff wall). Near the sea it also keeps
seawater out of the aquifer. The wall is underground, so damage and leaks cannot be seen. For this reason, methods are being studied that find
leaks from the rise and fall of the water level with the tide in wells on the seaward and landward sides of the wall. If the wall is sound,
hardly any tide reaches the landward side.

This example calculates the observations at a subsurface dam in the south of Okinawa Island (Shirahata, Fukumoto and Yoshimoto 2024) with the
thin cutoff wall of ENCflow (`f_gwwall = 1`). The wall is given a permeability (hydraulic conductivity of the wall ÷ its thickness). Two pairs
of wells are compared.

- **West pair (seaward Wd, landward Wu)**: on the two sides of an ordinary cutoff wall. The question is whether, with the design value of the
  wall, the tide disappears on the landward side as observed.
- **East pair (seaward Ed, landward Eu)**: here a horizontal borehole, made to keep the springs on the coast flowing, passes through the wall.
  The source uses this pair as a stand-in for a wall damaged by an earthquake or the like. A small tide appears on the landward side too. The
  question is what kind of leak gives its size and its lag.

**Summary of the results**:

- **For the ordinary wall, the design value does not disagree with the observation.** With a conductivity of the wall of 6 × 10⁻⁹ to
  1 × 10⁻⁸ m/s, the calculated ratio of the amplitudes (landward ÷ seaward) is 0.06 to 0.29 %. The observed ratio is 0.09 to 0.29 %, but this
  is as small as the noise. All that can be said for certain from the observation is "0.3 % or less".
- **If the pierced wall is treated as leaking equally everywhere, the ratio can be matched but not the lag.** The observed ratio of 8.4 to 8.8 %
  is obtained with a conductivity of the wall of 3.0 to 9.4 × 10⁻⁷ m/s. The lag on the landward side is then 1.5 to 1.6 hours, longer than the
  observed 1.0 to 1.1 hours.
- **With a wall that leaks at one place only, some combinations match both the ratio and the lag.** In 2 of the 4 calculations, a point 24 to 34 m
  from the leak has the observed ratio and lag. This is only one possible explanation, however. The position of the borehole has not been
  published, so it cannot be checked.
- **The ratio alone does not give the conductivity of the wall.** For the same ratio, the conductivity of the wall is about 3 times larger when
  that of the aquifer is 10 times larger.
- **The disagreements above are not errors of the calculation.** For the wall that leaks equally everywhere, the calculation agrees with theory
  within 0.3 % for the ratio and 0.02 hours for the lag.

**Contents**

- [The observations](#the-observations)
- [Setup of the calculation](#setup-of-the-calculation)
- [How to run](#how-to-run)
- [Results](#results)
- [Reading a leak of the wall from the tides](#reading-a-leak-of-the-wall-from-the-tides)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Source and terms of use of the data](#source-and-terms-of-use-of-the-data)
- [Related documents](#related-documents)

## The observations

![Groundwater levels in the four wells](figs/obs.svg)

These are the groundwater levels in the four wells from 11 September to 21 October 2023, read off Fig. 2 of the source (for the errors of
reading, see [Source and terms of use of the data](#source-and-terms-of-use-of-the-data)).

- **Seaward wells (Wd, Ed)**: the level rises and falls with the tide about twice a day.
- **Landward well in the west (Wu)**: no tide can be seen. The small rise and fall about once a day is thought to come from the pumps of a
  pumping station (source).
- **Landward well in the east (Eu)**: a tide of a few centimetres can be seen. The water is thought to pass through the borehole (source).

The comparison uses the M2 constituent, the largest part of the tide (caused by the moon, with a period of 12.42 hours). Slow changes and five
tidal constituents are fitted together to 29 days of water level to find the amplitude and the lag. The length of the analysis is the same as in
the source.

Table 1. The observed M2 constituent. The ratio is landward ÷ seaward, and the lag is the time by which the landward side is later than the
seaward side in the east.

| Start of the analysis | Wd | Wu | Ratio, west | Ed | Eu | Ratio, east | Lag, east |
|---|---|---|---|---|---|---|---|
| 11 September | 189 mm | 0.2 mm | 0.09 % | 210 mm | 18.2 mm | 8.7 % | 1.12 h |
| 16 September | 190 mm | 0.2 mm | 0.11 % | 221 mm | 19.5 mm | 8.8 % | 1.05 h |
| 21 September | 186 mm | 0.5 mm | 0.29 % | 222 mm | 18.5 mm | 8.4 % | 1.04 h |
| Noise (median / 90 % value) | 1.6 / 3.8 mm | 0.2 / 0.6 mm | – | 3.3 / 7.0 mm | 1.0 / 1.7 mm | – | – |

- **Noise**: the apparent amplitude when the same fit is made at periods without a tide. The amplitude at Wu is as small as the noise, so it
  cannot be called a tide.
- **Smallest ratio that can be read**: the 90 % value of the noise at Wu divided by the amplitude at Wd is about 0.3 %. Smaller ratios cannot be
  read from these observations.
- **Why the other constituents are not used**: S2 (12.00 hours) and K1 (23.93 hours) overlap with the effect of the pumps, which run on a daily
  cycle. O1 is as small as the noise.

## Setup of the calculation

![Section of the wall and the wells, and the layout of the two calculations](figs/setup.svg)

The observed water level is given just seaward of the wall, and the water level in the aquifer on the landward side is calculated. The wall is a
resistance without thickness that stands on the boundary between cells. Because the wall reflects the tide and makes the amplitude on the seaward
side larger, the calculation starts from the level in the well beside the wall, not from the tide in the sea.

Table 2. The two sets of calculations.

| Item | Strips (`strip`) | Plan (`opening`) |
|---|---|---|
| How the wall leaks | equally everywhere; the conductivity of the wall differs from strip to strip | only one cell in the middle (10 m wide) leaks; the rest is a wall with the design value |
| Area | 8 strips reaching 400 m inland (5 m cells) | 610 m along the wall and 300 m inland (10 m cells) |
| Conductivity of the wall | 8 values from 6 × 10⁻⁹ to 3 × 10⁻⁶ m/s | Table 4 |
| Conductivity of the aquifer K | 1.0 × 10⁻⁴, 2.2 × 10⁻⁴ and 1.0 × 10⁻³ m/s | 1.0 × 10⁻³, 2.0 × 10⁻³ and 4.0 × 10⁻³ m/s |
| Level on the seaward side | Wd (2 strips) and Ed (6 strips) | Ed |
| Time step | 72, 30 and 7.2 s | 24, 12 and 7.2 s |
| Length of the calculation | 35 days | 35 days |

- **Initial water level**: the landward side also starts from the mean level of the seaward side. In reality the landward side is higher by 1.3 m
  (east) to 2.8 m (west) on average, but this difference is not given. It has hardly any effect on the ratio and the lag of the tide.
- **Edges of the area**: boundaries without flow.
- **Time compared**: 29 days, from day 5 to day 34. The first 5 days are left out as the start-up.

Table 3. Values and their sources.

| Value | Size | Source |
|---|---|---|
| Thickness of the wall, elevation of its crest | 0.55 m, +4 m | Yoshimoto (2013) |
| Conductivity of the ordinary wall | 6 × 10⁻⁹ to 1 × 10⁻⁸ m/s | Shirahata et al. (2024), from the literature and the design |
| Effective porosity (specific yield) | 0.09 | Yoshimoto (2013) |
| K of the aquifer | 1.0 × 10⁻⁴ m/s | Yoshimoto (2013), approximate value for the Ryukyu Limestone |
| K of the aquifer | 2.2 × 10⁻⁴ m/s | calculated backwards for this example from Table 1 of Shirahata et al. (2024) |
| K of the aquifer | 1.0 × 10⁻³ m/s and more | assumed: places with many caves, where water passes easily |
| Flow through the borehole | 2,086 m³/day | Yoshimoto (2013), discharge that keeps the springs on the coast flowing |
| Elevation of the aquifer base | −40 m | assumed |
| Distance from the borehole to the landward well | 30 m | assumed; used only to choose the conductance of the borehole |

- **Name of the dam**: it is not given in Shirahata et al. (2024). Because the dam is of the type that keeps seawater out and releases water for the
  springs on the coast, this example takes it to be the Komesu subsurface dam in Itoman City, Okinawa, and uses the values of Yoshimoto (2013).
- **Flow through the borehole**: the horizontal borehole of Shirahata et al. (2024) is taken to be the one made for this release.
- **K where there are many caves**: the model of Yoshimoto (2013) uses larger conductivities at the depths with many caves. Its equation multiplies
  the conductivity by the effective porosity to find the discharge; with this factor, the values correspond to a K of 6 × 10⁻⁴ to 4 × 10⁻³ m/s in
  this example.

### Giving the wall

The permeability of the wall is given as a map of the leakance (conductivity of the wall ÷ its thickness, in 1/day). The position of the wall is
given by a number map. A wall stands on the boundary between cells with different numbers.

```fortran
&list_gwflow
  f_gwvertical = 2
  f_gwlateral = 1
  f_gwwall = 1              ! thin cutoff wall
  gw_sat0 = 0.9
/
&list_gwflow_wall
  fn_gwwall_zone = 'strip_zone.txt'   ! 0 on the seaward side, 1 on the landward side
  fn_gwwall_leak = 'strip_leak.txt'   ! leakance (1/day); 1.57e-3 for 1e-8 m/s ÷ 0.55 m
  gwwall_crest = 4.0                  ! elevation of the crest (m)
/
```

**The wall that leaks at one place (`opening`).** The conductance of the borehole $`C`$ (discharge ÷ difference of the water levels) is not known.
It is chosen so that the discharge $`Q`$ passes at the observed mean level difference of 1.27 m. The water loses head not only in the borehole but
also in the aquifer. This part is taken off, and the rest is taken as the resistance of the borehole.

```math
\frac{1}{C} = \frac{\Delta H}{Q} - \frac{1}{K b}\left(1 + \frac{1}{\pi}\ln\frac{30}{0.403\,\Delta x}\right)
```

$`b`$ is the saturated thickness (41.4 m) and $`\Delta x`$ the cell size. In the brackets, the 1 is the resistance between the two cells beside the
wall, and the rest is the resistance from the cell of the borehole to a well 30 m away
([derivation](../../../docs/en/users_guide/gwflow_models.md#10-thin-cutoff-wall-f_gwwall--1)). If K is smaller than 7.5 × 10⁻⁴ m/s, this discharge
does not pass even with no resistance in the borehole. This is why K starts from 1.0 × 10⁻³ m/s in the plan calculations.

Table 4. Conductance of the borehole. `half` is a calculation that assumes half of the discharge, because the discharge at the time of the
observations is not known.

| Calculation | K of the aquifer | Flow through the borehole | Head lost in the aquifer | Conductance of the borehole | Leakance |
|---|---|---|---|---|---|
| `k1.0e-3` | 1.0 × 10⁻³ m/s | 2,086 m³/day | 75 % | 0.0760 m²/s | 15.9 1/day |
| `k2.0e-3` | 2.0 × 10⁻³ m/s | 2,086 m³/day | 38 % | 0.0304 m²/s | 6.33 1/day |
| `k4.0e-3` | 4.0 × 10⁻³ m/s | 2,086 m³/day | 19 % | 0.0234 m²/s | 4.87 1/day |
| `half` | 1.0 × 10⁻³ m/s | 1,043 m³/day | 38 % | 0.0152 m²/s | 3.17 1/day |

## How to run

```bash
cd examples/subsurface_dam
make              # links to the executables, and the settings (make_init.py)
make -j4 run      # all sets (7 calculations; about 10 minutes with four side by side)
make figs         # figures (Japanese and English) and tables (English)
```

- For one set only, use `make -j4 strip` (about 1.5 minutes).
- For one calculation only, use `./encflow param_strip.txt` (about 20 seconds; the results go to `result_strip/`). `param_strip.txt` and
  `param_opening.txt` are templates with explanations of the settings (in Japanese).
- The results are the maps of the amount of groundwater `Hg` in `runs/<set>/<calculation>/result/`. The groundwater level is the ground elevation −
  the thickness of the soil layer + `Hg` ÷ the effective porosity.
- `plot_results.py` prints the tables and draws the figures for the calculations that have finished.

## Results

The numbers are taken from the tables of `plot_results.py`, which it prints on the screen.

### Wall that leaks equally everywhere

![Conductivity of the wall and the ratio of the amplitudes across it](figs/ratio.svg)

Table 5. Ratio of the amplitudes of the M2 constituent and lag on the landward side for a wall that leaks equally everywhere (values in the cell next
to the wall).

| Conductivity of the wall | K = 1.0 × 10⁻⁴ m/s | K = 2.2 × 10⁻⁴ m/s | K = 1.0 × 10⁻³ m/s |
|---|---|---|---|
| 6 × 10⁻⁹ m/s | 0.18 %, 1.73 h | 0.12 %, 1.68 h | 0.06 %, 1.61 h |
| 1 × 10⁻⁸ m/s | 0.29 %, 1.73 h | 0.21 %, 1.67 h | 0.10 %, 1.61 h |
| 3 × 10⁻⁸ m/s | 0.89 %, 1.71 h | 0.62 %, 1.66 h | 0.30 %, 1.60 h |
| 1 × 10⁻⁷ m/s | 2.9 %, 1.68 h | 2.0 %, 1.64 h | 1.0 %, 1.59 h |
| 3 × 10⁻⁷ m/s | 8.2 %, 1.60 h | 5.9 %, 1.59 h | 3.0 %, 1.57 h |
| 5.4 × 10⁻⁷ m/s | 13.9 %, 1.51 h | 10.2 %, 1.52 h | 5.2 %, 1.53 h |
| 1 × 10⁻⁶ m/s | 22.9 %, 1.38 h | 17.5 %, 1.41 h | 9.3 %, 1.47 h |
| 3 × 10⁻⁶ m/s | 45.5 %, 1.02 h | 38.8 %, 1.09 h | 24.1 %, 1.26 h |
| Value that gives the observed ratio in the east | 3.0 to 3.2 × 10⁻⁷ m/s | 4.4 to 4.6 × 10⁻⁷ m/s | 8.9 to 9.4 × 10⁻⁷ m/s |

- **Comparison with theory**: in all 24 combinations, the ratio is 0.997 to 1.001 times the periodic solution for a thin wall. The difference in the
  lag is within 0.02 hours.
- **West pair (ordinary wall)**: a wall of 6 × 10⁻⁹ to 1 × 10⁻⁸ m/s gives a ratio of 0.06 to 0.29 %, below the smallest ratio that can be read
  (0.3 %). This agrees with the fact that no tide can be seen at Wu. The other way round, a ratio of 0.3 % or less means that the conductivity of the
  wall is at most 1.0 to 3.0 × 10⁻⁸ m/s, depending on the K of the aquifer.
- **East pair (pierced wall)**: the conductivity of the wall that gives the observed ratio is 3.0 to 9.4 × 10⁻⁷ m/s, depending on the K of the
  aquifer. This is 30 to 160 times that of the ordinary wall.
- **The lag of the east pair does not agree.** When the ratio is 8.4 to 8.8 %, the lag is 1.5 to 1.6 hours. The observed one is 1.0 to 1.1 hours. The
  values compared here are those of the cell next to the wall. If the well is some distance from the wall, the lag is even longer. No choice of the K
  of the aquifer or the conductivity of the wall closes this gap.

![Time series of the tidal part of the water level](figs/series.svg)

- **Time series**: on the landward side in the east (b), both kinds of leak give about the right size of the rise and fall. The observation also has
  bumps that the calculation does not have. They are thought to come from the pumps and from rain, which are not in the calculation. On the landward
  side in the west (c), the observed rise and fall has a period different from that of the tide.

### Wall that leaks at one place

![Distance from the leaking place, and the ratio of the amplitudes and the lag](figs/opening.svg)

Table 6. Distance from the borehole where the ratio of the amplitudes is the same as that observed for the east pair (8.4 to 8.8 %), and the lag there.
The observed lag is 1.04 to 1.12 hours.

| Calculation | K of the aquifer | Flow through the borehole | Distance from the borehole | Lag there | Lag compared with the observed one |
|---|---|---|---|---|---|
| `k1.0e-3` | 1.0 × 10⁻³ m/s | 2,086 m³/day | 49 to 52 m | 1.65 to 1.72 h | long |
| `k2.0e-3` | 2.0 × 10⁻³ m/s | 2,086 m³/day | 32 to 34 m | 1.02 to 1.07 h | about the same |
| `k4.0e-3` | 4.0 × 10⁻³ m/s | 2,086 m³/day | 13 to 14 m | 0.53 to 0.56 h | short |
| `half` | 1.0 × 10⁻³ m/s | 1,043 m³/day | 24 to 25 m | 1.05 to 1.10 h | about the same |

- **Near the leaking place the lag is short.** Water that spreads from one point loses head in the aquifer, so the level near the borehole moves
  together with the amount of water flowing in. Behind a wall that leaks equally everywhere, the level rises only after the water has collected, so the
  lag is long.
- **Two combinations match both.** They are at about 33 m from the borehole in `k2.0e-3` and at about 25 m in `half`. In both calculations 38 % of the
  head is lost in the aquifer.
- **A match is not a proof.** Two values are unknown (the distance from the borehole and the K of the aquifer) and two observations are matched (the
  ratio and the lag), so there is usually a place where they match. What can be checked is whether the matched values are plausible.
  - **K of the aquifer**: 1 to 2 × 10⁻³ m/s is 10 to 20 times the approximate value of this aquifer, 1 × 10⁻⁴ m/s. It lies within the values for places
    with many caves (below Table 3).
  - **Distance**: measured at the centre of its symbol in Fig. 1 of the source, Eu is about 40 m from the line of the wall. This is similar to 24 to 34 m,
    but the figure is schematic, and the position of the borehole is not drawn.

![Map of the ratio of the amplitudes](figs/map.webp)

This is the map of the ratio of the amplitudes for `k2.0e-3`. The ratio falls quickly away from the borehole. Even just behind the wall, it is below 1 %
at 200 m from the borehole. When the pairs of wells are far apart, a leak at one place is hard to find.

### Comparison with the estimates of the source

Shirahata et al. (2024) find the conductivity of the wall from the ratio of the amplitudes. The new method is the one that considers the reflection of the
tide at the wall.

Table 7. The values in Table 1 of Shirahata et al. (2024), and the ratio of the amplitudes across a wall with those values.

| Pair | Estimate without the reflection | Estimate with the reflection | Ratio for the values with the reflection (theory) | Observed ratio (read off) |
|---|---|---|---|---|
| West | 2.6 to 4.0 × 10⁻¹⁰ m/s | 3.8 × 10⁻⁹ to 1.3 × 10⁻⁸ m/s | 0.08 to 0.27 % | 0.09 to 0.29 % |
| East | 2.7 to 3.0 × 10⁻⁹ m/s | 4.9 to 5.8 × 10⁻⁷ m/s | 9.4 to 11.0 % | 8.4 to 8.8 % |

- **The estimates with the reflection broadly agree with the observed ratios.** The theory column is the periodic solution for a thin wall with
  K = 2.2 × 10⁻⁴ m/s (the calculation of ENCflow agrees with it within 0.3 %). However, this K was calculated backwards so that the 8 pairs of values in
  Table 1 of the source fit together. This is therefore a check of consistency, not an independent validation.
- **With the estimates without the reflection, the ratio is far too small.** A wall of 2.7 to 3.0 × 10⁻⁹ m/s in the east gives a ratio of only 0.06 %.
- **For the east pair, the ratio read off the figure is about 20 % smaller (for the same periods).** The rounding of the peaks and troughs in reading the
  figure (a few per cent) does not explain all of it. The rest of the reason is not known.

## Reading a leak of the wall from the tides

- **Look at both the ratio and the lag.** The ratio tells how large the leak is, and the lag gives a clue to its form. Just behind the wall, a lag close to
  1/8 of the period (1.55 hours for the M2 constituent) points to a leak that is equal everywhere, and a much shorter one to a leak at one place.
- **Find the K of the aquifer separately.** If the conductivity of the wall is found from the ratio alone, the uncertainty of the K of the aquifer remains in
  it (about 3 times for 10 times).
- **First check the smallest ratio that can be read.** In these observations, a ratio below 0.3 % cannot be read. All that can be said is that the
  conductivity of the wall is below about 1 to 3 × 10⁻⁸ m/s, not that "the wall does not leak".
- **A leak that cannot be seen in the tide may still not be small as an amount of water.** For example, if a wall 2,320 m long and 40 m high has a
  conductivity of 1 × 10⁻⁸ m/s everywhere and the level difference is 2.8 m, about 400 m³/day leaks through (rough estimate). This is a fifth of the
  discharge through the borehole.
- **Only the surroundings of the pair of wells can be judged.** As the map above shows, the effect of a leak at one place falls below 1 % at about 200 m
  from the borehole.

## What this model cannot represent, and the limits of accuracy

- **The position, the height and the discharge of the borehole have not been published.** The calculations for the east pair say "if it were like this, this
  would happen". They are not a basis for designing the wall or diagnosing damage.
- **Flow in the vertical direction is not represented.** The matched distances (24 to 34 m) are smaller than the thickness of the aquifer (about 41 m). In
  reality, water still spreads upwards and downwards from the height of the borehole there. The calculation takes the flow as the same at every depth, so
  the distances are only a guide.
- **Caves in the limestone are not represented.** The aquifer is uniform. In reality, water can flow quickly through caves.
- **The wall is straight.** The real wall bends near the wells in the east (Fig. 1 of the source). The water has less room to spread, so less of it passes at
  the same level difference than in the calculation.
- **The level on the seaward side of the wall is taken to be that in the well.** The distance between the wells Wd and Ed and the wall is not considered.
- **The base of the aquifer (−40 m) is an assumption.** If the base is changed by 10 m, the conductivity of the wall that gives the same ratio changes by 10 to
  15 %.
- **Rain, pumps and groundwater from further inland are not included.** The long-term changes of the level are not reproduced.
- **Flow over the crest cannot be checked with these observations.** The water level does not reach the crest (+4 m). The flow over the crest is compared
  only with theory, in the [verification case test/gwwall](../../../test/gwwall/en/README.md).
- **This is about one month of observations at one subsurface dam.**

## Source and terms of use of the data

The CSV files in `obs/` are values that the author of this example read off Fig. 2 and Table 1 of Shirahata, Fukumoto and Yoshimoto (2024). They do not contain
the figures or the text of the source.

Table 8. Data files.

| File | Content | Source |
|---|---|---|
| `wells_2023.csv` | groundwater levels in the four wells (11 September to 21 October 2023) | the four curves of Fig. 2 |
| `table1.csv` | estimated conductivity of the wall | Table 1 |

- **How the values were read**: for each column of pixels of the image of the figure, the middle of the thickness of the curve was converted to
  coordinates. Values that cannot be read because curves overlap are left blank.
- **Resolution of the reading**: one pixel is 35 minutes in time, and in the water level 14 mm for Wd and Ed and 7 mm for Wu and Eu. The observations of the
  source were made every 30 minutes with a resolution of 1 mm. The amplitude of the M2 constituent is found from many points, so it is determined more finely
  than one pixel. However, the peaks and troughs become rounded, and the amplitude comes out a few per cent too small.

## References

- Shirahata, K., Fukumoto, Y. and Yoshimoto, S. (2024): An attempt to develop of a method for estimating the hydraulic conductivity of subsurface barrier wall
  considering the reflection of groundwater tidal response (in Japanese). *Abstracts of the 2024 (73rd) Annual Meeting of the Japanese Society of Irrigation,
  Drainage and Rural Engineering*, [8-38]. https://soil.en.a.u-tokyo.ac.jp/jsidre/search/PDFs/24/[8-38].pdf
- Yoshimoto, S. (2013): Dynamics of groundwater nitrates in limestone aquifer of the southern Okinawa Island. *Bulletin of the National Institute for Rural
  Engineering* (Japan), 52, 59–110. https://doi.org/10.24514/00002251 (its values of the wall and the aquifer are quoted from a 2006 document of the Okinawa
  General Bureau)
- Imaizumi, M. (2024): Review of subsurface dam technology based on Japan's experience in the Ryukyu Arc. *Water*, 16, 2282.
  https://doi.org/10.3390/w16162282 (length of the Komesu subsurface dam, 2,320 m)

## Related documents

- [Groundwater: thin cutoff wall](../../../docs/en/users_guide/gwflow.md#thin-cutoff-wall-f_gwwall1-list_gwflow_wall) (settings and notes)
- [Groundwater models explained: thin cutoff wall](../../../docs/en/users_guide/gwflow_models.md#10-thin-cutoff-wall-f_gwwall--1) (theory of tides across a
  wall, and how to read observations)
- [Verification case test/gwwall](../../../test/gwwall/en/README.md) (checks the thin cutoff wall against theory)
- [Example tidal_aquifer](../../tidal_aquifer/en/README.md) (reflection of the tide, overflow and remaining salt water with a cutoff wall that lets no water
  through)
- [List of the examples](../../README.en.md)
