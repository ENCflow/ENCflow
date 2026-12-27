# subsurface_dam — tides across the cutoff wall of a subsurface dam, compared with field observations

English mirror of [examples/subsurface_dam/README.md](../README.md).

A subsurface dam stores groundwater behind a wall built underground that lets little water through (a cutoff wall). Near the sea it also keeps
seawater out of the aquifer. The wall is underground, so damage and leaks cannot be seen. For this reason, methods are being studied that find
leaks from the rise and fall of the water level with the tide in wells on the seaward and landward sides of the wall. If the wall is sound,
hardly any tide reaches the landward side.

This example calculates the observations at the Komesu subsurface dam in the south of Okinawa Island (Shirahata et al. 2025, 2024) with ENCflow.
The shoreline, the cutoff wall and the wells are put in their real positions, and the level of the sea is given. The calculation follows the tide
as it travels through the aquifer, reaches the wall, and enters the landward side where the wall leaks. The wall is a thin cutoff wall
(`f_gwwall = 1`) with a permeability (hydraulic conductivity of the wall ÷ its thickness).

There are three pairs of wells, one well on each side of the wall.

- **West pair (seaward Wd, landward Wu) and central pair (seaward Cd, landward Cu)**: on the two sides of an ordinary cutoff wall.
- **East pair (seaward Ed, landward Eu)**: here a horizontal perforated pipe, made to keep a spring on the beach flowing, passes through the wall.
  The papers use this pair as a stand-in for a damaged wall.

**Summary of the results**:

- **The size of the tide that travels from the sea to the wall agrees.** With a hydraulic conductivity K of the aquifer of 1.1 × 10⁻³ m/s, the
  amplitudes in the three seaward wells are 30, 32 and 56 % of that of the sea. The observed values are 34, 31 and 55 %.
- **The lag from the sea to the wall does not agree.** In all three wells the calculated lag is about 2 hours longer than the observed one.
- **For the ordinary wall, the design value does not disagree with the observations.** The calculated ratio of the amplitudes (landward ÷ seaward)
  is 0.10 to 0.11 %, and the observed one 0.07 to 0.44 %. The observed values are as small as the noise, however. All that can be said for certain
  is "about 0.4 % or less".
- **For the wall with the perforated pipe, the ratio agrees once the conductance of the pipe is fitted.** The fitted value, however, differs 2 to
  5 times between January–April and September–October. Over the same time the amplitude in the seaward well Ed also becomes 30 % smaller, and the
  calculation cannot reproduce this.
- **The flow through the pipe estimated from the ratio is only 5 to 22 % of the published discharge.** The ratio of the tides alone does not tell
  how much water leaks.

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

![Groundwater levels in the six wells, and the sea level at Naha](figs/obs.svg)

These are the groundwater levels in the six wells for one week from 14 February 2023 (read off Fig. 4 of Shirahata et al. 2025), and the sea level
at Naha.

- **Seaward wells (Wd, Cd, Ed)**: the level rises and falls with the tide about twice a day. Ed, the closest to the shore, moves most.
- **Landward side of the ordinary wall (Wu, Cu)**: no tide can be seen. The level falls from about 10 o'clock in the evening; this is thought to
  come from the pumping of wells in the reservoir (paper).
- **Landward side of the pierced wall (Eu)**: a tide of a few centimetres can be seen.

The comparison uses the amplitude and the lag of the M2 constituent, the largest part of the tide (caused by the moon, with a period of 12.42
hours). There are also observations of the west and east pairs in September and October of the same year (Shirahata et al. 2024).

Table 1. The observed M2 constituent. The lags are the time by which the seaward well is later than the sea, and the time by which the landward
well is later than the seaward well.

| Pair of wells | Period | Amplitude, seaward | % of the sea | Lag behind the sea | Landward ÷ seaward | Lag of the landward well |
|---|---|---|---|---|---|---|
| West | Jan–Apr | 0.186 m | 34 % | 1.5 h | 0.07–0.27 % | – |
| West | Sep–Oct | 0.186–0.190 m | 34 % | 1.9 h | 0.09–0.29 % | – |
| Central | Jan–Apr | 0.175 m | 31 % | 1.5 h | 0.11–0.44 % | – |
| East | Jan–Apr | 0.305 m | 55 % | 0.1 h | 2.0–4.3 % | 1.1 h |
| East | Sep–Oct | 0.210–0.222 m | 39 % | 0.4 h | 8.4–8.8 % | 1.0–1.1 h |

- **Values of January–April**: the amplitudes and the ratios are the results of the Fourier analysis in the paper (Figs. 5 and 6). The range of the
  ratio is that of five periods of 29 days. The lags come from the half-day part of the week in the figure above.
- **Values of September–October**: slow changes and five tidal constituents are fitted together to the 40 days of water level read off the figure.
  The ranges are those of three 29-day periods that start at different times.
- **Amplitude of the sea**: the sea level at Naha, analysed for the same period and in the same way as the wells.
- **The ratio at the ordinary wall is as small as the noise.** The paper also says that no peak of the M2 constituent can be recognised at Wu and Cu.
  When the same fit is made at periods without a tide, the apparent amplitude at Wu in September–October is 0.2 to 0.6 mm (median and 90 % value).
  This is 0.1 to 0.3 % of the amplitude at Wd.
- **The east pair changes with time.** The ratio falls from 4.3 % to 2.0–2.3 % between January and April, and is 8.4 to 8.8 % in September–October.
  The amplitude at Ed also falls, from 55 to 39 % of the sea. At Wd it stays at 34 %. Neither paper gives the reason.
- **Other constituents**: S2 (12.00 hours) and K1 (23.93 hours) are not used, because they overlap with the effect of the pumps, which run on a
  daily cycle.

## Setup of the calculation

![Layout of the plan calculations, and section at the east pair of wells](figs/setup.svg)

There are two sets of calculations. The plan calculations (`site`) follow the tide from the sea to the landward side of the wall in the real layout.
The strip calculations (`strip`) find how the ratio of the amplitudes depends on the hydraulic conductivity of a wall that leaks equally everywhere.

Table 2. The two sets of calculations.

| Item | Plan (`site`) | Strips (`strip`) |
|---|---|---|
| Area | 1,220 m from west to east and 800 m from south to north (10 m cells) | 8 strips at right angles to the wall, reaching 400 m inland (5 m cells) |
| Level that is given | sea level at Naha, in the cells of the shoreline | levels of Wd (2 strips) and Ed (6 strips), just seaward of the wall |
| Wall | design value; one cell face at the east pair (10 m wide) also lets the flow of the pipe through | uniform; 8 values of the conductivity from 6 × 10⁻⁹ to 3 × 10⁻⁶ m/s, one for each strip |
| Conductivity of the aquifer K | 0.8, 1.1 and 1.5 × 10⁻³ m/s | 1.0 × 10⁻⁴ and 1.1 × 10⁻³ m/s |
| Period | 35 days from 17 January 2023 (three values of K), 35 days from 11 September (K = 1.1 × 10⁻³ m/s) | 35 days from 11 September |
| Time step | 20 to 36 s | 72 and 6 s |

- **Layout**: the positions of the shoreline, the wall, the wells and the springs are read off Fig. 2 of Shirahata et al. (2025). The distance from
  the shore to the wall is 144 m at the west pair, 155 m at the central pair and 94 m at the east pair. On the grid the wall and the shoreline are
  steps.
- **Sea level**: it is not measured on the coast of Komesu, so the hourly observations at Naha (Japan Meteorological Agency) are used.
- **Initial water level**: elevation 0 m in the plan, and the mean level of the seaward side in the strips. In reality the landward side is as high
  as 2.6 to 3.5 m on average, but this is not given. It has hardly any effect on the ratio and the lag of the tide.
- **Edges of the area**: boundaries without flow.
- **Time compared**: 29 days, from day 5 to day 34. The first 5 days are left out as the start-up.

Table 3. Values and their sources.

| Value | Size | Source |
|---|---|---|
| Distance between the two wells of a pair | about 4 m | Shirahata et al. (2025) |
| Elevation of the crest of the wall | +4.0 m | Shirahata et al. (2025), Yoshimoto (2013) |
| Thickness of the wall | 0.55 m | Yoshimoto (2013) |
| Conductivity of the ordinary wall | 1 × 10⁻⁸ m/s | design value; from the literature and the design, Shirahata et al. (2024) expect 6 × 10⁻⁹ to 1 × 10⁻⁸ m/s |
| Effective porosity (specific yield) | 0.09 | Yoshimoto (2013) |
| K of the aquifer | 1.1 × 10⁻³ m/s | fitted to the amplitudes in the three seaward wells (Table 4) |
| K of the aquifer (lower value of the strips) | 1.0 × 10⁻⁴ m/s | Yoshimoto (2013), approximate value for the Ryukyu Limestone |
| Elevation of the aquifer base | −40 m | assumed; the base of the groundwater basin of Komesu is at −60 m at its deepest (Research Group for Agricultural Groundwater 1986) |
| Position of the perforated pipe | the wall face at the east pair | inferred; the line from a beach spring at right angles to the wall meets the east pair |
| Conductance of the perforated pipe | 0.0015 m²/s in January–April, 0.0040 m²/s in September–October | fitted to the ratio of the amplitudes at the east pair |
| Discharge of the perforated pipe | 2,086 m³/day | Yoshimoto (2013); not used in the calculation, only compared |

### Giving the wall and the pipe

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
  fn_gwwall_zone = 'site_zone.txt'          ! 0 on the seaward side, 1 on the landward side
  fn_gwwall_leak = 'site_leak_winter.txt'   ! leakance (1/day); 1.57e-3 for 1e-8 m/s ÷ 0.55 m
  gwwall_crest = 4.0                        ! elevation of the crest (m)
/
```

The perforated pipe is given by a larger leakance in the one landward cell that touches the wall at the east pair. It is the conductance of the
pipe (discharge ÷ difference of the water levels on the two sides) divided by the width of the face and the thickness of the aquifer. For
0.0015 m²/s this is 0.0015 ÷ (10 × 40) × 86400 = 0.324 1/day.

## How to run

```bash
cd examples/subsurface_dam
make              # links to the executables, and the settings (make_init.py)
make -j4 run      # all sets (6 calculations; about 10 minutes with four side by side)
make figs         # figures (Japanese and English) and tables (English)
```

- For one set only, use `make -j4 strip` (about 1.5 minutes).
- For one calculation only, use `./encflow param_strip.txt` (about 1.5 minutes; the results go to `result_strip/`). `param_site.txt` and
  `param_strip.txt` are templates with explanations of the settings (in Japanese).
- The results are the maps of the amount of groundwater `Hg` in `runs/<set>/<calculation>/result/`. The groundwater level is the ground elevation −
  the thickness of the soil layer + `Hg` ÷ the effective porosity.
- `plot_results.py` prints the tables and draws the figures for the calculations that have finished.

## Results

The numbers are taken from the tables of `plot_results.py`, which it prints on the screen.

### From the sea to the wall

![Amplitude ratio and lag of the seaward wells relative to the sea](figs/seaward.svg)

Table 4. M2 constituent in the wells seaward of the wall: ratio of the amplitude to that of the sea, and lag behind the sea.

| Well | Observed (Jan–Apr) | K = 0.8 × 10⁻³ m/s | K = 1.1 × 10⁻³ m/s | K = 1.5 × 10⁻³ m/s |
|---|---|---|---|---|
| Wd (west) | 34 %, 1.5 h | 22 %, 4.1 h | 30 %, 3.5 h | 40 %, 3.0 h |
| Cd (central) | 31 %, 1.5 h | 23 %, 4.4 h | 32 %, 3.7 h | 43 %, 3.2 h |
| Ed (east) | 55 %, 0.1 h | 47 %, 2.4 h | 56 %, 2.0 h | 65 %, 1.6 h |

- **The amplitudes agree with K = 1.1 × 10⁻³ m/s.** They are 0.90 to 1.03 times the observed ones in all three wells. One value of K fits three wells
  at different distances from the shore.
- **A constituent that was not used for the fit also broadly agrees.** The calculated amplitudes of the O1 constituent (period 25.8 hours) are 55, 60 and 74 %
  of the sea, and the observed ones 54, 52 and 73 %.
- **This K is 11 times the approximate value for the Ryukyu Limestone (1.0 × 10⁻⁴ m/s).** With the approximate value, the tide would almost vanish
  before it reaches the wall in the west and the centre (less than 1 % of the sea, by an estimate from theory). K does lie within the values that the
  model of Yoshimoto (2013) uses at the depths with many caves (6 × 10⁻⁴ to 4 × 10⁻³ m/s when converted to the K of this example).
- **The lags do not agree.** With K = 1.1 × 10⁻³ m/s they are 1.9 to 2.2 hours longer than observed in all three wells. The difference between the wells
  almost agrees (from Ed to Wd 1.5 hours calculated, 1.4 hours observed). One possible reason is that the model does not represent vertical flow
  ([limits](#what-this-model-cannot-represent-and-the-limits-of-accuracy)).
- **The change of the east well with time cannot be reproduced.** The observed amplitude at Ed falls from 55 to 39 % of the sea. In the calculation, a
  conductance of the pipe 2.7 times larger only changes 56 % to 54 %.

![Tidal part of the water levels in one week of February](figs/series.svg)

This is the rise and fall with the tide in one week of February (the level minus its moving average over about one day). Its size and shape almost
agree with the observations. In all four wells, it is later than observed.

### The ordinary wall

![Conductivity of the wall and the ratio of the amplitudes across it](figs/ratio.svg)

- **A wall with the design value does not disagree with the observations.** The ratio in the plan calculation is 0.11 % in the west and 0.10 % in the
  centre. The observed ratios are 0.07 to 0.27 % and 0.11 to 0.44 %.
- **Only an upper limit can be stated.** The observed ratios are as small as the noise, so they do not show that the wall has its design value. A ratio
  of 0.44 % corresponds to a conductivity of the wall of 4.6 × 10⁻⁸ m/s, about 5 times the design value.

Table 5. Ratio of the amplitudes of the M2 constituent and lag on the landward side for a wall that leaks equally everywhere (strip calculations;
values in the cell next to the wall).

| Conductivity of the wall | K = 1.0 × 10⁻⁴ m/s | K = 1.1 × 10⁻³ m/s |
|---|---|---|
| 6 × 10⁻⁹ m/s | 0.18 %, 1.73 h | 0.06 %, 1.61 h |
| 1 × 10⁻⁸ m/s | 0.29 %, 1.73 h | 0.10 %, 1.61 h |
| 3 × 10⁻⁸ m/s | 0.89 %, 1.71 h | 0.29 %, 1.60 h |
| 1 × 10⁻⁷ m/s | 2.9 %, 1.68 h | 0.96 %, 1.59 h |
| 3 × 10⁻⁷ m/s | 8.2 %, 1.60 h | 2.8 %, 1.57 h |
| 5.4 × 10⁻⁷ m/s | 13.9 %, 1.51 h | 5.0 %, 1.53 h |
| 1 × 10⁻⁶ m/s | 22.9 %, 1.38 h | 8.9 %, 1.48 h |
| 3 × 10⁻⁶ m/s | 45.5 %, 1.02 h | 23.3 %, 1.27 h |

- **Comparison with theory**: in all 16 cases the ratio is 0.997 to 1.001 times that of the periodic solution for a thin wall. The lags differ by at
  most 0.02 hours.
- **The ratio alone does not give the conductivity of the wall.** When the K of the aquifer is 11 times larger, the conductivity of the wall for the same
  ratio is about 3 times larger. This uncertainty becomes smaller if K is first found from the sea level and the seaward wells, as in the section above.

### The wall with the perforated pipe

![Distance from the perforated pipe, and the ratio and the lag](figs/pipe.svg)

Table 6. M2 constituent at the east pair, and the flow through the pipe estimated from it. The conductance is the value for which the calculated ratio
equals the observed one. The flow is the conductance × the observed mean difference of the water levels.

| Period | Ratio (observed / calculated) | Lag of the landward well (observed / calculated) | Conductance of the pipe | Mean level difference | Flow through the pipe |
|---|---|---|---|---|---|
| Jan–Apr | 2.0–4.3 % / 3.6 % | 1.1 / 0.7 h | 0.0008–0.0018 m²/s | 1.53 m | 100–240 m³/day |
| Sep–Oct | 8.4–8.8 % / 8.6 % | 1.0–1.1 / 0.6 h | 0.0039–0.0041 m²/s | 1.27 m | 430–450 m³/day |

- **The ratio agrees because it was fitted.** What the calculation adds is the conductance of the pipe, the lag, and how far the effect reaches.
- **The lag is 0.4 to 0.5 hours shorter than observed.** At a place 20 m from the pipe the lag is about as long as observed. However, the lag from the
  sea does not agree in this calculation, so the lag cannot be used to find the distance between the pipe and the wells.
- **A leak at one place can only be seen in a well near it.** The ratio falls to about half at 20 m from the pipe, and to one eighth or one ninth at
  100 m. The line is jagged because the wall is made of steps.

![Map of the amplitude relative to the sea](figs/map.webp)

This is the amplitude of the M2 constituent relative to the sea in the calculation of September–October. The tide travels through the seaward side of
the wall and enters the landward side at the east pair.

**The flow through the pipe comes out small.** The flows in Table 6 are 5 to 22 % of the published discharge of 2,086 m³/day. There are two possible
reasons.

- **If the flow in the pipe is turbulent, the difference is a factor of 2.** The discharge of turbulent flow is proportional to the square root of the
  level difference. For small movements of the level, the conductance is then half of discharge ÷ level difference.
- **If the wells are 20 m from the pipe, there is another factor of 2.** The ratio at the pipe is then about twice the ratio seen in the wells.

With both, the flow in September–October becomes about 1,800 m³/day, close to the published value. In January–April it becomes 420 to 970 m³/day, still
less than half of the published value. The published material does not allow the position of the pipe, the kind of flow in it, or the change of the
discharge with time to be checked.

**The mean water levels also point to a larger flow.** In the observations the mean level at Ed is 0.8 to 0.9 m higher than at Wd. If the water that
leaves the pipe makes this difference, 2,900 to 3,500 m³/day is needed (an estimate for steady and linear flow). This is a rough value, which becomes
1,900 to 2,300 m³/day with 5 m cells. Even so, it is close to the published discharge, and more than 5 times the flow found from the tides.

### Estimates of the conductivity of the wall

Table 7. Estimates of the conductivity of the wall: the values in the papers, and the values of this example (those that give the observed ratio in the
theory of a wall that leaks equally everywhere, with K = 1.1 × 10⁻³ m/s).

| Pair of wells | Period | Papers, without reflection | Papers, with reflection | This example |
|---|---|---|---|---|
| West | Jan–Apr | 2.7–4.3 × 10⁻¹⁰ m/s | – | 2.8 × 10⁻⁸ m/s or less |
| West | Sep–Oct | 2.6–4.0 × 10⁻¹⁰ m/s | 0.4–1.3 × 10⁻⁸ m/s | 3.0 × 10⁻⁸ m/s or less |
| Central | Jan–Apr | 3.7–5.7 × 10⁻¹⁰ m/s | – | 4.6 × 10⁻⁸ m/s or less |
| East | Jan–Apr | 1.1–1.7 × 10⁻⁹ m/s | – | 2.2–4.7 × 10⁻⁷ m/s |
| East | Sep–Oct | 2.7–3.0 × 10⁻⁹ m/s | 4.9–5.8 × 10⁻⁷ m/s | 9.3–9.9 × 10⁻⁷ m/s |

- **The values without reflection are smaller by about two orders of magnitude.** They leave out that the wall reflects the tide. The paper calls them
  "apparent" values, to be compared with the usual value in order to notice a change of the wall. As the conductivity of the wall itself, they would
  make the leak look far too small.
- **At the east pair, the values with reflection differ from those of this example by a factor of about 1.6 to 2.** A different K of the aquifer would
  explain a difference of this size (for the same ratio, the conductivity of the wall is proportional to the square root of K). The paper does not give
  the K it used, so this cannot be checked.
- **The values of the east pair are equivalent values.** In reality the water passes at one place, the pipe, not through the whole wall.

## Reading a leak of the wall from the tides

- **Use the sea level too, and find the properties of the aquifer first.** The ratio of the amplitudes from the sea to the seaward wells gives the
  diffusivity of the aquifer (K × thickness ÷ effective porosity; 0.49 m²/s in this example). After that, the conductivity of the wall is found from the
  ratio across the wall ([equations](../../../docs/en/users_guide/gwflow_models.md#10-thin-cutoff-wall-f_gwwall--1)).
- **Check first the smallest ratio that can be read.** In these observations, a ratio below 0.3 to 0.4 % cannot be told from the noise. This does not
  mean "no leak", only "a conductivity of the wall of about 5 × 10⁻⁸ m/s or less".
- **The ratio can change without damage to the wall.** The ratio of the east pair changed by a factor of 2 to 4 in half a year. When the ratio becomes
  larger, look at the amplitude in the seaward well as well before deciding that the wall is damaged.
- **The lag alone does not tell how the wall leaks.** In depth-averaged theory, the lag of a wall that leaks equally everywhere is close to 1/8 of the
  period (1.55 hours), and the lag of a leak at one place is shorter. If the aquifer lets little water through vertically, however, the lag of a wall
  that leaks equally everywhere becomes shorter too. In the trial calculation on a section (next section) it is 1.0 hours when the vertical conductivity
  is 1/4 of the horizontal one, and 0.6 hours when it is 1/8.
- **Check the amount of water that leaks in another way.** The conductance found from the tides, multiplied by the mean level difference, gives only 5 to
  22 % of the published discharge in this example.
- **A leak that the tides do not show can still be large as an amount of water.** For example, if a wall 2,320 m long and 40 m high has a conductivity of
  1 × 10⁻⁸ m/s everywhere and the level difference is 2.8 m, about 400 m³/day leaks (rough estimate).

## What this model cannot represent, and the limits of accuracy

- **Vertical flow is not represented.** Depth-averaged equations are good enough for tides when effective porosity × angular frequency × thickness ÷
  conductivity is smaller than about 0.2 (Nielsen et al. 1997). Here it is 0.46, outside this range. A trial calculation with vertical flow on a section
  from the sea to the wall (linear periodic solution; the wells are taken to measure the mean level over the depth; not included in this example) gives
  these lags.
  - If the vertical conductivity is the same as the horizontal one, the lags are only 0.2 to 0.3 hours shorter than with depth-averaged equations.
  - If it is 1/8 of the horizontal one (1.2 × 10⁻³ m/s), the lags are 1.3 to 1.4 hours in the west and the centre (observed 1.5 hours) and 0.9 hours in
    the east (observed 0.1 hours). The amplitudes on the seaward side, 32, 28 and 57 % of the sea, stay close to the observed ones. However, the value
    1/8 was chosen to match the observations, and it cannot be checked.
- **The perforated pipe is only a leak in one face of the wall.** The position, the height and the length of the pipe have not been published. If the pipe
  continues to the beach spring, the tide travels ahead through the pipe. In a trial calculation with such a pipe, the lag at Ed becomes only 0.3 to 0.7
  hours shorter, and the disagreement above remains.
- **The mean water levels are not reproduced.** The high water level on the landward side, rain, pumping and groundwater from inland are not included.
- **What the observations give is the diffusivity.** The aquifer base (−40 m) and the effective porosity (0.09) are set separately, and K and the
  conductivity of the wall change with them. The conductivity of the wall found from the same observations is proportional to effective porosity ÷
  thickness of the aquifer.
- **Caves in the limestone are not represented.** The aquifer is uniform. In reality water can flow fast through caves.
- **The difference in density between seawater and fresh water is not included.** In a trial calculation with separate fresh and salt water (20 m cells),
  the amplitudes and the lags of the tide were almost the same.
- **The sea level is that of Naha.** On the east coast of the island (Okinawa and Nakagusuku) the M2 constituent is 0.45 hours earlier than at Naha, and
  its amplitude differs by less than 3 % (values of the tide tables of the Japan Meteorological Agency). Komesu, on the south coast, is probably between
  the two. If the tide is earlier there, the observed lags become longer, and the difference from the calculation becomes smaller by at most 0.45 hours.
- **Cell size**: with 5 m cells the ratio at the pipe changes by about 5 % (trial with a linear periodic solution). With 10 m cells, the same trial agrees
  with the calculation of this example within 2 % for the amplitudes and 0.1 hours for the lags. The disagreement of the lags is not an error of the
  calculation.
- **The wall is made of steps.** The oblique wall follows the boundaries of the cells, so 1 to 20 % more water passes through the ordinary wall than
  through a wall of the real length (from the direction of the wall at each place and the equation for oblique walls in
  [section 10 of the explanation](../../../docs/en/users_guide/gwflow_models.md#10-thin-cutoff-wall-f_gwwall--1)). This is one reason why the ratio of the
  ordinary wall in the plan calculation is not below that of the strips (0.10 %). The difference is too small to matter in the comparison with the
  observations.
- **These observations cannot be used to check the flow over the crest.** The water level does not reach the crest (+4 m). Flow over the crest is only
  compared with theory, in [the verification case test/gwwall](../../../test/gwwall/en/README.md).
- **These are observations of one subsurface dam in two periods only.** The paper also says that the method is for preliminary monitoring, and that it
  should not be the only basis for a final judgement.

## Source and terms of use of the data

The CSV files in `obs/` hold values that the author of this example read off the figures and tables of the papers, and the sea level of the Japan
Meteorological Agency. The figures and the text of the papers are not included.

Table 8. Data files.

| File | Contents | Source |
|---|---|---|
| `site_map.csv` | positions of the shoreline, the wall, the wells and the springs | Fig. 2 of Shirahata et al. (2025) |
| `wells_2023_02.csv` | groundwater levels in the six wells (one week from 14 February 2023) | Fig. 4 of Shirahata et al. (2025) |
| `tides_2023_01.csv` | amplitudes of the constituents, ratios of the M2 constituent, and apparent conductivities of the wall (January–April 2023) | Figs. 5 and 6 of Shirahata et al. (2025) |
| `wells_2023_09.csv` | groundwater levels in four wells (11 September to 21 October 2023) | Fig. 2 of Shirahata et al. (2024) |
| `table1.csv` | estimates of the conductivity of the wall (September–October 2023) | Table 1 of Shirahata et al. (2024) |
| `tide_naha_2023.csv` | hourly sea level at Naha (elevation) | Japan Meteorological Agency, 潮汐観測資料 (tidal observation data) |

- **Fineness of the reading**: one pixel is 1.3 m in position, 47 minutes (February) and 35 minutes (September–October) in time, and 3 to 19 mm in level.
  The amplitude of the M2 constituent comes from many points and is known more finely than one pixel. The ratios of the east pair in September–October
  come out about 10 % smaller than those calculated backwards from the conductivities in the paper.
- **Sea level**: made by processing the tidal observation data (潮汐観測資料) of the Japan Meteorological Agency
  (https://www.data.jma.go.jp/kaiyou/db/tide/genbo/genbo.php?stn=NH). The elevation of the datum of the observations, −258.0 cm, is used to convert them
  to elevations. The terms of use are the Public Data License (Version 1.0).

## References

- Shirahata, K., Yoshimoto, S. and Fukumoto, Y. (2025): Method for the function monitoring of coastal underground irrigation dams. 4th World Irrigation
  Forum, Kuala Lumpur, 7–13 September 2025, ST-1.1, W.1.1.01
- Shirahata, K., Fukumoto, Y. and Yoshimoto, S. (2024): An attempt to develop of a method for estimating the hydraulic conductivity of subsurface barrier
  wall considering the reflection of groundwater tidal response (in Japanese). *Abstracts of the 2024 (73rd) Annual Meeting of the Japanese Society of
  Irrigation, Drainage and Rural Engineering*, [8-38]. https://soil.en.a.u-tokyo.ac.jp/jsidre/search/PDFs/24/[8-38].pdf
- Yoshimoto, S. (2013): Dynamics of groundwater nitrates in limestone aquifer of the southern Okinawa Island. *Bulletin of the National Institute for
  Rural Engineering* (Japan), 52, 59–110. https://doi.org/10.24514/00002251 (its values of the wall and the aquifer are quoted from a 2006 document of
  the Okinawa General Bureau)
- Research Group for Agricultural Groundwater (1986): *Groundwater in Japan* (in Japanese). Chapter 10, Groundwater in the Nansei Islands, p. 915.
  https://jagh.jp/wp-content/uploads/2024/01/nihon_10_06.pdf (depth of the base of the groundwater basin of Komesu)
- Nielsen, P., Aseervatham, R., Fenton, J.D. and Perrochet, P. (1997): Groundwater waves in aquifers of intermediate depths. *Advances in Water
  Resources*, 20, 37–43. https://doi.org/10.1016/S0309-1708(96)00015-2
- Imaizumi, M. (2024): Review of subsurface dam technology based on Japan's experience in the Ryukyu Arc. *Water*, 16, 2282.
  https://doi.org/10.3390/w16162282 (length of the Komesu subsurface dam, 2,320 m)

## Related documents

- [Groundwater chapter: thin cutoff wall](../../../docs/en/users_guide/gwflow.md#thin-cutoff-wall-f_gwwall1-list_gwflow_wall) (settings and notes)
- [Groundwater models: thin cutoff wall](../../../docs/en/users_guide/gwflow_models.md#10-thin-cutoff-wall-f_gwwall--1) (theory of tides across the wall,
  and how to read observations)
- [Verification case test/gwwall](../../../test/gwwall/en/README.md) (thin cutoff wall compared with theory)
- [Example tidal_aquifer](../../tidal_aquifer/en/README.md) (reflection of tides, overflow, and saltwater left behind, with a cutoff wall that lets no
  water through)
- [List of examples](../../README.en.md)
