# delaware_tide — The tide travelling up the Delaware River, compared with the harmonic constants of NOAA stations

> English mirror of examples/delaware_tide/README.md. The Japanese file is the master copy.

[日本語](../README.md)

When the ocean tide enters a narrow river from a wide bay, it changes shape as it travels upstream. Where the river narrows, the range grows;
friction at the bed reduces it; and the tide arrives later the farther upstream one goes. In shallow water the wave also deforms, and out of
the tide of about 12 hours grow parts with half (6 hours) and a third (4 hours) of its period. They give the tide in a river its typical
shape, with a quick rise and a long fall.

On the Delaware River in the eastern United States the tide travels up to Trenton, 214 km from the mouth of the bay[^drbc], and the range at
the upper end is larger than in the bay. Stations of the National Oceanic and Atmospheric Administration (NOAA) line the river, and the tide
separated into parts of fixed period (tidal constituents) is published for each of them.

This example gives only the tide of a station in the upper bay, computes the tide over the 150 km of river above it, and compares the
constituents with the stations upstream. The question is **how well the amplification, the lag and the parts that grow in shallow water are
reproduced without tuning the roughness, and what causes the differences**. The roughness is a single value chosen beforehand from the
literature (0.025); it was not changed after seeing the results. Runs with 0.020 and 0.030 show how much the roughness matters.

**Summary of the results**:

- **The amplitude of M2, which makes up most of the tide in this river, is 0.94 times the observed one with the setting that matches the edge
  depths** (mean of nine stations; 0.87 to 0.97 times). It arrives 4 minutes early on average. The growth of the tide in the narrowing river is
  reproduced as well. With the default setting the mean is 0.86 times, and the ratio falls to 0.78 at the upper end.
- **The mean water level** rises by 0.23 m from Reedy Point to Trenton (0.20 m observed, 0.30 m with the default setting).
- **What does not agree** (means of the nine stations): M4, with a period of 6 hours, is too small (0.80 times) and 25 minutes early. M6, with a
  period of 4 hours, is too large (1.47 times) and 18 minutes early. The diurnal constituents K1 and O1 are 1.01 and 1.10 times in size, but 41 and
  56 minutes late. Matching the edge depths reduces the error of M2 and four other constituents, but it increases the error of M4 and M6.
- **Causes that were found**: the extra resistance that the default rule for the edge depth adds in a narrow river with sloping banks, and the muddy
  bed downstream, which is smoother than 0.025.
- **A probable cause**: M6 is probably too large because the friction at the bed is taken as the square of the depth-averaged velocity. It is not too
  large in three-dimensional models.
- **Causes that are not known**: those of the small M4 and of the late K1 and O1. Both change strongly with the amount of water stored on the flats
  and marshes. But when the marshes are reduced until the tide fits, the flow through the river falls short of the flow measured in 1957.

**Contents**

- [The river and the stations](#the-river-and-the-stations)
- [How the input is made](#how-the-input-is-made)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Causes of the differences](#causes-of-the-differences)
- [Comparison with other models](#comparison-with-other-models)
- [Points to note when computing the tide in a river](#points-to-note-when-computing-the-tide-in-a-river)
- [What the model does not represent, and limits of accuracy](#what-the-model-does-not-represent-and-limits-of-accuracy)
- [Sources and terms of use of the data](#sources-and-terms-of-use-of-the-data)
- [Related documents](#related-documents)

## The river and the stations

![The computed area and the stations, and the width and depth along the river](figs/setup.webp)

In the figure, (a) is the computed area, and (b) and (c) are the width and the depth along the distance from the downstream boundary. The
width shrinks from 11 km at the boundary to 0.8 km at Philadelphia, 100 km upstream, and to 0.4 km at the upper end (two cells of the 200 m
grid). The depth changes little, because a navigation channel is dredged.

**Tidal constituents** are the single waves of fixed period whose sum is the tide. Each is given by two numbers (harmonic constants): its
amplitude and its lag behind a fixed time. This example uses the following seven.

| Constituent | Period (h) | Origin |
|---|---:|---|
| M2 | 12.42 | Semidiurnal tide of the Moon; most of the tide in this river |
| S2, N2 | 12.00, 12.66 | Semidiurnal tides of the Sun and of the changing distance of the Moon |
| K1, O1 | 23.93, 25.82 | Diurnal tides |
| M4 | 6.21 | Grows out of M2 in shallow water, mainly because the depth and the width change with the tide[^dong] |
| M6 | 4.14 | Grows out of M2 in shallow water, mainly because friction is proportional to the square of the velocity[^dong] |

Nine stations are compared. The constants of the stations come from different periods.

| Station | Distance from the boundary (km) | Period of the constants | M2 amplitude (m) | M2 lag (h) | M4 (m) | M6 (m) | Mean sea level (m) |
|---|---:|---|---:|---:|---:|---:|---:|
| Ship John Shoal (boundary) | 0 | 2016–2020 | 0.813 | 0 | 0.034 | 0.020 | — |
| Reedy Point | 35 | 2016–2020 | 0.761 | 1.3 | 0.052 | 0.031 | −0.015 |
| Delaware City | 37 | 2016–2020 | 0.767 | 1.4 | 0.063 | 0.033 | — |
| Marcus Hook | 67 | 2010–2014 | 0.778 | 2.6 | 0.091 | 0.036 | 0.050 |
| Philadelphia | 97 | 2016–2020 | 0.826 | 3.9 | 0.083 | 0.050 | 0.118 |
| Bridesburg | 105 | 2016–2020 | 0.860 | 4.2 | 0.074 | 0.050 | — |
| Tacony-Palmyra | 110 | 2002–2003 (12 months) | 0.887 | 4.4 | 0.078 | 0.049 | — |
| Burlington | 127 | 2016–2020 | 0.999 | 4.9 | 0.117 | 0.030 | — |
| Newbold | 140 | 2016–2020 | 1.078 | 5.1 | 0.149 | 0.065 | — |
| Trenton | 149 | 1987–1991 | 1.120 | 5.1 | 0.175 | 0.090 | 0.188 |

The lag is measured from the station at the boundary. The mean sea level is that of 1983–2001, above the vertical datum NAVD88 (— where it is
not published). The figures also show, with a different mark, three stations whose constants are old or come from records of 29 days
(Paulsboro 1978, Pier 11 1955, Fieldsboro 1984). They are left out of the averages of the ratios.

## How the input is made

`fetch_noaa.py` fetches the public data into `data_noaa/`, and `make_init.py` makes the input of every case from them. `data_noaa/` comes with
the example, so `fetch_noaa.py` need not be run.

| Item | How it is given |
|---|---|
| Grid | 200 m, 396 × 518 cells (UTM 18N) |
| Elevation | NOAA terrain and bathymetry at 1/9 arc-second (CUDEM), averaged to 200 m; vertical datum NAVD88 |
| Computed cells | 22,711 cells below +2 m that are connected with the downstream boundary by water. Of these, 12,465 cells (499 km²) are tidal flats, marshes and low land between 0 and 2 m, more than the river below 0 m (410 km²) |
| Downstream boundary | The two rows with Ship John Shoal are sea cells, with the sum of the seven constituents given uniformly; the mean is 0 m |
| River discharge | 373 m³/s at the upper end and 104 m³/s from the tributary Schuylkill River, both the 2016–2020 means of the USGS gauges, constant |
| Roughness | 0.025, the same for the river bed, the flats and the marshes |
| Canal | The canal between Delaware Bay and Chesapeake Bay is closed at the western edge of the area |

- **Why a roughness of 0.025.** For large rivers wider than 30 m the range is 0.025 to 0.060 (Chow 1959)[^chow]. The bed of mud and sand of a
  tidal river is smoother than that of a river with stones and weeds, so the value at the lower end was chosen. The bed roughness calibrated in
  the three-dimensional model of the Delaware River Basin Commission (DRBC), z₀ = 1.2 to 12 mm[^drbc], corresponds to a Manning coefficient
  of 0.023 to 0.033 at a depth of 8 m (an estimate made for this example from the logarithmic velocity profile).
- **Matching the time.** The origin of the time is an imaginary moment at which the astronomical arguments of all the constituents are 0. The
  lags of the computed constituents can then be compared directly with the published lags of the stations.
- **Recording points.** The cell nearest to the station whose bed is below −2 m.

`bridge_1957.csv` (flow measured in 1957) and `tide_1957.csv` (predicted tide of that day) in `data_noaa/` are not input to the computation. They
are used to look for the [causes of the differences](#causes-of-the-differences).

## Settings of the computation

`param.txt` is the annotated template for the case base. The `param_<case>.txt` of the other cases are written by `make_init.py`, which replaces
lines of it.

| Setting | Value |
|---|---|
| Governing equations | Shallow water equations (with the advection term) |
| Advection and edge depth | Defaults (`f_advection_donor = 4`, `f_opening_dynamic = 3`, `f_dry_head_cap = 4`, `f_hcap_upwind = 1`) |
| Time step | 10 s (5 s on the 100 m grid) |
| Length of the run | 32 days: the first 3 days are spin-up, and the other 29 days are separated into constituents |
| Apparent depth of the sea cells | 8 m (`hsea0`) |

The cases form two groups.

| Case | Constituents given, and length | What is changed |
|---|---|---|
| base | Seven constituents, 32 days | Nothing (reference) |
| n020, n030 | Seven constituents, 32 days | Roughness 0.020 and 0.030 |
| hcap | Seven constituents, 32 days | Setting that matches the edge depths (`f_hcap_upwind = 3`, `f_dry_head_cap = 5`) |
| hcap_noflat | Seven constituents, 32 days | hcap without the flats and marshes above −0.5 m |
| m2 | M2, M4 and M6 only, 6 days | Nothing (reference of the sensitivity cases) |
| m2_hcap | Same | Setting that matches the edge depths |
| m2_reach | Same | m2_hcap with the [roughness that fits the observed tide](#roughness-that-fits-the-observed-tide) (one value for each reach) |
| m2_noflat | Same | Without the flats and marshes above −0.5 m |
| m2_marsh | Same | Roughness 0.10 on marshes and flats above 0 m |
| m2_dx100 | Same | 100 m grid |
| m2_canal | Same | The canal is extended to the station at its western end (Chesapeake City), and the M2 of that station is given there |
| m2_qhalf, m2_qdouble | Same | River discharge halved and doubled |

The setting that matches the edge depths is what the guide recommends for a river with sloping banks that is only a few cells wide ([The cap on the
edge depth, §4.2](../../../docs/en/users_guide/dry_head_cap.md#42-5-the-same-edge-depth-in-both-directions-on-a-deeply-submerged-slope)).

**Separation into constituents.** Sine waves of the constituents and a mean are fitted by least squares to the water level at the recording
points (every 10 minutes), which gives the amplitudes and the lags. For the runs with seven constituents, the compound constituents that arise
in the river (MS4, 2MS6 and others) are fitted together. For the runs of 6 days, M2, M4, M6 and M8 are fitted to the last 2 days.

## How to run

```bash
cd examples/delaware_tide
make              # link to the executable, and the input and settings of all cases (make_init.py)
make run          # the five cases with seven constituents (base, n020, n030, hcap, hcap_noflat)
make sens         # the sensitivity cases with M2, M4 and M6 only (200 m grid)
make fine         # the sensitivity cases on the 100 m grid (optional)
make figs         # figures (Japanese and English) and tables (English)
make scan         # tables of the one-dimensional model, and the bridge flow and roughness found from the observed tide (no ENCflow results used)
```

A run uses one thread. A run with seven constituents takes about 6 hours (hcap_noflat about 2.5 hours), a sensitivity run about 1 hour (m2_noflat about
20 minutes), and the run on the grid of 100 m about 7 hours (a guide, from four runs side by side on a virtual machine with 4 cores). The runs do not
depend on each other, so running them side by side, for example with `OMP_NUM_THREADS=1 make -j4 run`, finishes sooner.

## Results

### M2, M4 and M6 along the river

![Amplitude and lag of M2, and amplitudes of M4 and M6, along the river](figs/along.svg)

The lines are runs with a roughness of 0.025: blue for the default setting, orange for the setting that matches the edge depths. The band is the
range of the default setting for roughness 0.020 to 0.030. The table gives the ratio of the amplitudes (computed ÷ observed) and the difference in
the lag of M2 (computed − observed; positive means that the computation is late).

| Station | M2 default | M2 matched | M2 lag default (min) | M2 lag matched (min) | M4 default | M4 matched | M6 default | M6 matched |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Reedy Point | 0.98 | 0.96 | +1 | +1 | 1.09 | 1.14 | 1.49 | 1.55 |
| Delaware City | 0.94 | 0.93 | +1 | 0 | 1.02 | 1.03 | 1.43 | 1.49 |
| Marcus Hook | 0.84 | 0.87 | +9 | +11 | 0.77 | 0.80 | 1.64 | 1.65 |
| Philadelphia | 0.86 | 0.95 | +7 | +2 | 0.59 | 0.60 | 1.25 | 1.33 |
| Bridesburg | 0.86 | 0.97 | +4 | −4 | 0.62 | 0.68 | 1.28 | 1.30 |
| Tacony-Palmyra | 0.86 | 0.97 | 0 | −10 | 0.62 | 0.70 | 1.28 | 1.27 |
| Burlington | 0.84 | 0.96 | +2 | −15 | 0.67 | 0.78 | 1.71 | 1.96 |
| Newbold | 0.82 | 0.94 | +9 | −13 | 0.69 | 0.77 | 1.19 | 1.48 |
| Trenton | 0.78 | 0.90 | +13 | −11 | 0.58 | 0.67 | 1.01 | 1.24 |
| Mean | 0.86 | 0.94 | +5 | −4 | 0.74 | 0.80 | 1.37 | 1.47 |

- **M2.** With matched edge depths it is 0.87 to 0.97 times the observed value, and smallest at Marcus Hook. With the default setting it
  falls to 0.78 times at Trenton, the upper end. The lag differs by no more than 15 minutes with either setting.
- **M4.** It is larger than observed at Reedy Point and Delaware City, and smaller from Marcus Hook upstream. It arrives earlier than observed with
  both settings, by 14 minutes (default) and 25 minutes (matched edge depths) on average.
- **M6.** It is too large at every station, 1.24 to 1.96 times with matched edge depths. Like M4 it arrives early, by 10 and 18 minutes on average.
- **Effect of the roughness.** With the default setting, M2 is 1.03 times at a roughness of 0.020 and 0.74 times at 0.030. M4 and M6 are also larger
  for a smaller roughness.

### Other constituents

![Amplitude and lag of S2, N2, K1 and O1](figs/others.svg)

With matched edge depths the amplitudes of S2 and N2 are 0.86 and 0.82 times on average, less than the 0.94 times of M2 (0.79 and 0.75 times,
against 0.86 times, with the default setting). The cause is probably the same as that of the large M6 ([M6, and S2 and N2](#m6-and-s2-and-n2)). With
matched edge depths the amplitudes of K1 and O1 are 1.01 and 1.10 times on average. The difference in their lag is largest at Marcus Hook (58 and
72 minutes) and 41 and 56 minutes on average. With the default setting it grows upstream and is 60 and 76 minutes on average.

### Error of amplitude and lag together

Each constituent is taken as an arrow whose length is the amplitude and whose direction is the lag. The error is the length of the difference between
the computed and the observed arrow. The table gives the root mean square over the nine stations (cm).

| Case | M2 | S2 | N2 | K1 | O1 | M4 | M6 |
|---|---:|---:|---:|---:|---:|---:|---:|
| base (default setting, roughness 0.025) | 15.2 | 3.1 | 4.7 | 2.9 | 2.7 | 4.1 | 2.1 |
| n020 (default setting, roughness 0.020) | 6.3 | 1.4 | 2.2 | 1.9 | 2.2 | 4.8 | 3.3 |
| n030 (default setting, roughness 0.030) | 28.6 | 4.6 | 6.7 | 4.0 | 3.4 | 5.0 | 1.5 |
| hcap (matched edge depths, roughness 0.025) | 9.8 | 1.9 | 3.1 | 2.0 | 2.1 | 5.4 | 3.7 |
| hcap_noflat (hcap without the flats and marshes) | 28.2 | 2.7 | 3.4 | 1.6 | 1.5 | 6.1 | 5.0 |

- **Matching the edge depths increases the error of M4 and M6.** The error of the other five constituents decreases. All parts with periods of half a
  day or less arrive about 10 minutes earlier, so the difference grows for M4 and M6, which were early already. The amplitude of M6 also grows.
- **No setting fits every constituent.** The error is smallest in n020 for M2, S2 and N2, in hcap_noflat for K1 and O1, in base for M4 and in n030
  for M6.
- **For M2 alone, lowering the roughness to 0.020 reduces the error more than matching the edge depths.** But in the one-dimensional model, which has
  no extra resistance, M2 is too large at a roughness of 0.020 (1.16 times). That M2 fits in n020 is probably because the extra resistance and the
  small roughness cancel each other.

### Shape of the tide and mean level

![Shape of the tide at three stations](figs/shape.svg)

The lines are the sum of M2, M4 and M6. Because of the parts that grow in shallow water, the tide rises faster than it falls. At Trenton the observed
tide rises in 5.3 hours and falls in 7.1 hours. The computed one takes about 5.8 and 6.6 hours with either setting, so the rise and the fall differ
less than observed. About 60 % of the difference in the time of rise comes from the error of M4 and about 40 % from that of M6 (estimated by
replacing them with the observed values one at a time).

![Rise of the mean level from Reedy Point](figs/level.svg)

The mean level is higher the farther upstream, because the river needs a slope of the surface to flow against the friction at the bed. The rise up to
Trenton is 0.30 m with the default setting and 0.23 m with matched edge depths, against 0.20 m observed. The published mean levels of the two
stations at Philadelphia, only 2 km apart, also differ by 4 cm, so a difference of a few centimetres is within the spread of the observations.

## Causes of the differences

The causes were separated with runs that change one condition at a time and with a one-dimensional model written separately from ENCflow.

| Difference | Cause | Evidence |
|---|---|---|
| M2 is too small upstream and the mean level rises too much (default setting) | Extra resistance that the default rule for the edge depth adds in a river with sloping banks that is only a few cells wide | Matching the edge depths brings both closer to the observations. M2 then also agrees with the one-dimensional model |
| M2 at Marcus Hook is more than a tenth too small even with matched edge depths | One value of the roughness for the whole river | The roughness that fits the observed tide is 0.021 in the muddy reach up to Marcus Hook and 0.024 to 0.032 above it. With these values the shortfall disappears |
| K1 and O1 arrive late, and M4 is too small | Not known. Both are sensitive to the amount of water that enters and leaves the flats and marshes | In the one-dimensional model without water stored in the marshes, and with the roughness fitted again, K1 and O1 fit, but M4 is too large and the flow through the river drops to 60 to 70 % of the measured flow |
| M6 is too large, and S2 and N2 are too small compared with M2 | Probably the friction at the bed, taken as the square of the depth-averaged velocity | The one-dimensional model does the same, and both differences shrink when half of its friction is made proportional to the velocity itself. They do not appear in three-dimensional models, which resolve the flow over the depth |

![Effect of the method of computation, and of the flats and marshes](figs/cause.svg)

The upper row of the figure shows the method of computation (runs of 6 days), and the lower row the runs with and without the flats and marshes (runs
of 32 days).

### Comparison with a one-dimensional model

To tell whether a difference comes from the method of ENCflow or from the terrain, the roughness and the tide that were given, a one-dimensional
model averaged across the river (`model_1d.py`) was written separately from ENCflow. It uses the same elevation, roughness, tide and discharge.
For every reach of 1 km, the surface area with the flats and marshes, and the area and the conveyance of the cross sections, are used as tables
of the water level. Neither the steps of the banks on the grid nor the rules of the ENC grid enter it.

- **The shortfall of M2 comes from the extra resistance of the default edge depth.** In the runs of 6 days, the mean ratio of M2 over the nine
  stations is 0.88 with the default setting, 0.96 with matched edge depths and 0.96 in the one-dimensional model. In the runs of 32 days the three
  values are 0.86, 0.94 and 0.94. A grid of 100 m with the default setting also comes close, with 0.93 (m2_dx100). That a river with sloping banks
  only a few cells wide carries less water than the Manning formula gives is also confirmed in
  [test/rivsect](../../../test/rivsect/en/README.md).
- **The one-dimensional model shows the other differences as well: M2 at Marcus Hook more than a tenth too small, a small M4, a large M6, and late K1
  and O1.** Their cause is not the method of ENCflow but the conditions given, or the equations that both computations share. This cannot be said with
  the same confidence for M4. In the one-dimensional model its size varies differently along the river (panel b of the figure above), and it arrives
  as much as 56 minutes early on average (16 to 28 minutes in ENCflow), so M4 also depends on the method of computation.

### Roughness that fits the observed tide

The roughness of a reach can be found without running a model if the levels at its two ends and the volume of water stored above it are known. The
change of the stored volume with time is the flow through the reach (continuity). What is left of the difference in level between the ends after
the part that accelerates the water is the friction at the bed (momentum). The roughness found in this way, from nothing but the harmonic constants
of the stations and the elevation data, is as follows (`model_1d.py`).

| Distance from the boundary (km) | 0–35 | 35–68 | 68–99 | 99–112 | 112–129 | 129–141 |
|---|---:|---:|---:|---:|---:|---:|
| Roughness that fits the observed M2 tide | 0.021 | 0.021 | 0.028 | 0.032 | 0.027 | 0.024 |

![Flow through the Memorial Bridge, and the roughness that fits the observed tide](figs/balance.svg)

- **The lower 68 km are smoother than 0.025.** Within this reach, the bed from 23 to 55 km is mud rich in clay and silt[^drbc]. Published values for
  a mud bed (z₀ = 0.2 mm, and 0.7 mm where sand is mixed in)[^whitehouse] correspond to a roughness of 0.019 to 0.022 at a depth of 8 m, which agrees
  with the values found here.
- **With this roughness the shortfall at Marcus Hook disappears.** In the one-dimensional model M2 goes from 0.83 to 1.03 times there, and it is 1.00 to
  1.04 times at the eight stations other than Trenton. In ENCflow (m2_reach), M2 at Marcus Hook goes from 0.88 to 1.06 times, slightly too large
  (0.94–1.07 times over the nine stations).
- The size of M4 and M6 and the lag of K1 and O1 change little (see the table in the next section). Roughness alone does not remove the remaining
  differences.
- **Over the lower 112 km the values are in the same order as the roughness that was adjusted in the DRBC model.** There, too, the muddy reach is the
  smoothest (z₀ = 1.2 to 1.6 mm), and the bed becomes rougher upstream, to 2 mm and then 5 mm[^drbc]. Above 112 km they do not agree. The roughness of the
  DRBC rises to 8 to 12 mm, while the one found here drops to 0.024.

These values were found to look for causes. In ENCflow they are used only in the check m2_reach, not in the runs with seven constituents. The error
of the method is about 5 % (when the results of a one-dimensional run with a roughness of 0.025 take the place of the observations, it returns 0.025
to 0.026).

### Flats and marshes

Of the computed area, 499 km² are flats, marshes and low land between 0 and 2 m. Water enters them on the rising tide and leaves them on the falling
tide. When the flats and marshes are taken out of the computation (hcap_noflat), M4 goes from 0.80 to 1.37 times and M6 from 1.47 to 1.14 times. The
difference in the lag of K1 and O1 goes from +41 and +56 minutes to −17 and −15 minutes (lower row of the figure above). For M4 as well as for K1
and O1, the observations lie between the runs with and without them. Without them, however, M2 is 1.07 times and 25 minutes early, and its error
grows from 9.8 to 28.2 cm.

When the volume stored above −0.5 m is changed in the one-dimensional model, the results change as follows (seven constituents, 32 days; ratios of
the amplitudes, and differences in the lag from the observations).

| Condition in the one-dimensional model | M2 | M4 | M6 | M2 lag (min) | K1 lag (min) | O1 lag (min) |
|---|---:|---:|---:|---:|---:|---:|
| Reference (all of it stored, roughness 0.025) | 0.94 | 0.70 | 1.83 | +8 | +75 | +92 |
| Reference with the roughness that fits the observed tide | 1.00 | 0.78 | 1.86 | +6 | +71 | +87 |
| Half of it stored | 1.02 | 0.77 | 1.83 | −9 | +32 | +44 |
| None stored | 1.10 | 1.48 | 1.33 | −28 | −23 | −21 |
| None stored, with the roughness that fits the observed tide | 0.96 | 1.24 | 1.17 | −20 | +1 | +6 |

With no water stored in the marshes and the roughness fitted again, the lag of K1 and O1 almost disappears and M6 also comes closer to the
observations. This cannot be the answer, however.

- **The flow through the river then falls short of the measured flow.** On 21 August 1957 the U.S. Geological Survey (USGS) measured depth
  and velocity again and again at 34 points across the river from the Delaware Memorial Bridge, 51 km from the boundary, and obtained the flow over
  one tide[^miller]. The flow through the bridge is the change with time of the volume stored above it, so it follows from the predicted tide of that
  day and the elevation data, whatever the roughness (panel (a) of the figure above). The water that passed the bridge on the ebb and on the flood is
  0.91 and 0.83 times the measured amount if water is stored in the marshes, and 0.72 and 0.61 times if it is not. Above the bridge, the marshes do
  not store too much water; if anything, they store too little.
- **M4 is too large, and M2 arrives 20 minutes too early.**

The cells to compute were chosen only by their elevation and their connection to the river, so they include land that the tide does not reach. Of
the 116 km² of low land between 0 and 0.5 m, 31 % is marked as not tidal in the wetlands inventory[^nwi] or as protected in the levee
database[^nld]. When no water is stored there, the lag of K1 shrinks from 75 to 49 minutes and that of O1 from 92 to 61 minutes (a trial with the
one-dimensional model). M4, however, is not corrected (0.65 times), and the water that passes the bridge drops to 0.85 and 0.75 times the measured
amount, which is a larger shortfall.

The missing drag of the marsh grass was another suspect. With a roughness of 0.10 above 0 m, however, the results hardly change (m2_marsh: M2 stays
at 0.88 times, and M4 goes from 0.79 to 0.82 times). This value is the normal one for brush on flood plains[^chow] and is larger than the 0.035 to
0.07 used in computations of tidal marshes[^alizad].

The cause of the remaining lag of K1 and O1 and of the small M4 is not known. No flow was measured below the bridge, so the amount of water stored
in the marshes there could not be checked. The marshes were not made smaller to fit the observations, because there is no ground for it.

### M6, and S2 and N2

M6 grows out of M2 because the friction at the bed is proportional to the square of the velocity. The same friction acts up to 50 % more strongly on a
weak constituent that rides on the flow of the main one (M2) than on M2 itself[^cai]. In this example, with matched edge depths, M6 is 1.47 times the
observed value, while S2 and N2 are 0.86 and 0.82 times, less than the 0.94 times of M2. Both differences have the sign that results when the quadratic
friction acts more strongly than in the real river.

- **The one-dimensional model does the same.** M6 is 1.83 times, and S2 and N2 are 0.84 and 0.80 times (M2 is 0.94 times). The method of ENCflow is
  therefore not the only reason. In a published computation of the same river with cross-sectional averages[^dong], M6 is also about twice the observed
  value (a trial calculation of this example, from the average over the river given in the paper and the values at the stations).
- **The differences do not appear in three-dimensional models**, which resolve the flow over the depth. M6 is 0.6 to 1.5 times
  (see [the next section](#comparison-with-other-models)). In the DRBC model[^drbc], S2 and N2 are 0.97 to 1.11 times, which agrees as well as M2 does
  (1.00 to 1.09 times).
- **They shrink together when the law of friction is weakened.** When half of the friction in the one-dimensional model is made proportional to the
  velocity itself, M6 drops to 1.26 times, and S2 and N2 are 0.90 and 0.86 times, close to the 0.90 times of M2. The lag of K1 and O1 also shrinks, from 75
  and 92 minutes to 57 and 68 minutes. M4, however, moves away from the observations, from 0.70 to 0.59 times (a trial).

Friction taken as the square of the depth-averaged velocity seems to vary more steeply with the velocity than the friction of the real river. The
reason may be a layer of salt water that weakens the turbulence near the bed, or a velocity profile that changes during the tide, but a depth-averaged
computation cannot confirm it. In computations with the same law of friction, allow for an M6 that is too large and for S2 and N2 that are too small.

### Sensitivity runs

One condition at a time was changed in runs of 6 days that were given only M2, M4 and M6. The ratios of the amplitudes are means over the nine stations
(with the range for M2 in parentheses), and the level is the rise from Reedy Point to Trenton (0.20 m observed).

| Case | Change | M2 | M4 | M6 | Level (m) | What it shows |
|---|---|---:|---:|---:|---:|---|
| m2 | None (default setting) | 0.88 (0.80–0.99) | 0.79 | 1.59 | 0.30 | Reference for the other cases |
| m2_hcap | Matched edge depths | 0.96 (0.88–0.99) | 0.85 | 1.72 | 0.23 | The extra resistance is reduced, and M2 and the level come closer to the observations |
| m2_reach | m2_hcap with a roughness for each reach | 1.03 (0.94–1.07) | 0.90 | 1.72 | 0.27 | M2 at Marcus Hook is no longer too small. M4 and M6 change little |
| m2_marsh | Marsh roughness 0.10 | 0.88 (0.80–0.99) | 0.82 | 1.59 | 0.30 | The drag of the grass has almost no effect |
| m2_dx100 | Grid of 100 m (default setting) | 0.93 (0.87–0.98) | 0.85 | 1.70 | 0.25 | Twice as many cells across the river reduce the extra resistance |
| m2_noflat | Without the flats and marshes | 0.99 (0.92–1.04) | 1.35 | 1.22 | 0.25 | The stored water makes M2 and M4 smaller and M6 larger |
| m2_canal | Tide given at the western end of the canal | 0.87 (0.79–0.95) | 0.77 | 1.53 | 0.30 | M2 at Reedy Point, near the canal, drops by 4 %. The rest hardly changes |
| m2_qhalf | Half the river discharge | 0.90 (0.85–0.99) | 0.73 | 1.64 | 0.16 | The rise of the mean level is about halved, and M4 drops upstream |
| m2_qdouble | Twice the river discharge | 0.85 (0.67–0.98) | 0.90 | 1.49 | 0.59 | The rise of the mean level is about doubled, and M2 drops at the upper end |

![Ratios of the amplitudes of M2, M4 and M6 in all cases](figs/sens.svg)

In the figure, the dots are the means of the nine stations, the horizontal lines their range, and the dashed line (1.0) the observed amplitude.

## Comparison with other models

The tide of this river has also been computed with two three-dimensional models, one for operational forecasts and one for studies of the water
quality. Both cover the river from the ocean to its upper end, and both adjust the bed roughness reach by reach to the observations. The DRBC
model leaves the marshes out of the computed area. How the NOAA model treats the marshes was not checked.

| Ratio (computed ÷ observed) | Model | Reedy Point | Marcus Hook | Philadelphia | Burlington | Newbold | Trenton |
|---|---|---:|---:|---:|---:|---:|---:|
| M2 | NOAA operational model (DBOFS)[^dbofs] | 0.90 | — | 0.95 | 0.97 | — | 0.98 |
| | DRBC three-dimensional model[^drbc] | 1.09 | 1.01 | 1.00 | 1.03 | 1.01 | — |
| | This example (matched) | 0.96 | 0.87 | 0.95 | 0.96 | 0.94 | 0.90 |
| M4 | DBOFS | 0.91 | — | 0.63 | 1.07 | — | 1.03 |
| | DRBC | 1.60 | 1.31 | 0.99 | 1.37 | 1.37 | — |
| | This example (matched) | 1.14 | 0.80 | 0.60 | 0.78 | 0.77 | 0.67 |
| M6 | DBOFS | 1.00 | — | 0.86 | 1.52 | — | 0.64 |
| | DRBC | 0.97 | 0.91 | 0.78 | 0.89 | 0.60 | — |
| | This example (matched) | 1.55 | 1.65 | 1.33 | 1.96 | 1.48 | 1.24 |

The ratios were computed from the amplitudes in the tables of the reports. The periods of the observations differ between the reports.

- **M2** agrees about as well as in the two models whose bed roughness was adjusted.
- **M4** deviates in a different direction in each model. In the DRBC model, which leaves out the marshes, it is 1.0 to 1.6 times the observed value,
  close to this example without the flats and marshes (1.66, 1.15, 0.89, 1.59 and 1.57 times at the same five stations). This shows again
  that the treatment of the marshes decides the size of M4. In all three models the ratio is
  smallest at Philadelphia, near the place where the observed M4 dips along the river.
- **M6** is too large at every station only in this example, which averages over the depth.
- In the two models with an adjusted roughness, M4 still deviates. Adjusting the roughness alone does not correct the parts that grow in shallow water.

## Points to note when computing the tide in a river

- **If the river is only a few cells wide, use the setting that matches the edge depths** (`f_hcap_upwind = 3`, `f_dry_head_cap = 5`). With the
  default setting a smaller roughness can also give the right amplitude of M2 (in this example 1.03 times on average with a roughness of 0.020), but
  such a roughness stands in for the extra resistance and will not fit wide reaches or other grids. The setting improves the constituents with
  periods of half a day or longer and the mean level. In this example it increased the error of M4 and M6.
- **Decide whether to include the flats and marshes before the roughness.** M4 changes from 0.80 to 1.37 times. Both choices deviate from the
  observations, so run both and look at the range of the results.
- **Do not choose the area that the tide reaches by elevation alone.** Low land behind dikes and tide gates then gets in. Check it with maps of the
  wetlands and the levees. In this example, 31 % of the low land between 0 and 0.5 m is land that the tide does not reach (a trial).
- **Where stations line a river, the roughness can be estimated before any run.** The harmonic constants, together with tables of the cross sections and
  of the stored volume, give the roughness of each reach ([see above](#roughness-that-fits-the-observed-tide)). They show where the river is smooth and
  where it is rough.
- **Do not judge the agreement by the amplitude of M2 alone.** The lag, M4, M6, the diurnal constituents and the mean level deviate differently for
  each cause, so they help to separate the causes.
- **Give the main constituents together.** Friction at the bed is proportional to the square of the velocity, so the constituents affect each other.
  With only M2, M4 and M6 given, M2 came out 2 % and M6 16 % larger than in the run with seven constituents (matched edge depths).
- **Read M6, S2 and N2 with allowance.** In depth-averaged computations M6 comes out too large, and S2 and N2 too small compared with M2. Changing the
  roughness does not remove this combination.
- **Compute more than one month.** M2 and N2 have similar periods, and separating them takes a record longer than 27.6 days. When a record of 15 days
  was separated, the amplitude of M2 came out up to 5 % too small, depending on the period chosen (a trial with the one-dimensional model).

## What the model does not represent, and limits of accuracy

**Not included in the computation**

- **Wind, air pressure and the density of salt water.** The comparison is with tidal constituents, so the effect of wind and air pressure is
  small, but not zero. Salt water is heavier than fresh water, so the mean level rises by about 4 cm while the salinity falls by 10 (an estimate
  for a depth of 10 m). This part is missing from the computed mean level.
- **Rotation of the Earth.** A travelling tide is higher on the right bank as seen in its direction (the New Jersey side). The difference between
  the banks is about 3 % where the river is 3 km wide, and about 10 % where the bay is 10 km wide (estimates).
- **Flow through the canal to Chesapeake Bay.** The western end is closed, so no water is exchanged between the bays.

**Assumptions in what is given**

- **Level at the boundary.** The tide of one station is given uniformly over the whole width.
- **Seven constituents.** The other constituents with amplitudes of 2 to 6 cm at the boundary station (L2, NU2, K2, P1 and MU2) and the seasonal
  variation are left out.
- **Mean level at the boundary.** It is not published and was assumed to be 0 m. The mean levels are compared by their rise from Reedy Point.
- **Constant river discharge.** The variation between floods and droughts is not included. With half and twice the discharge, M4 changes to 0.73 and
  0.90 times the observed value and the rise of the mean level to 0.16 and 0.59 m (sensitivity runs with the default setting).
- **One roughness for the whole river.** The real bed changes from mud downstream to sand and gravel upstream.

**Limits of the observations**

- **Period of the observations.** The main channel was deepened from 40 to 45 feet; the work ended in 2016 (from the DRBC report). The constants
  of Trenton, Tacony-Palmyra and Marcus Hook come from observations before that. In the elevation data the channel is at −14 to −15 m, close to
  the depth after the work, but the year of the survey could not be confirmed.
- **Accuracy of the constants.** Harmonic constants are the average state of several months to 5 years. M4 and M6 change with the river discharge
  and the season, so they differ from year to year. K1 and O1 are small, with amplitudes of about 0.1 m. Even between Reedy Point and Delaware City, only
  2.5 km apart, the amplitude of O1 differs by 18 % and its lag by 27 minutes.

**What cannot be concluded**

- The run uses a single roughness, so it does not show that "the right roughness of this river is 0.025".
- The speed of the tidal currents and the pattern of high and low water over the area were not compared with observations.
- Other tidal rivers will not necessarily be reproduced with the same accuracy. It depends on the extent of the marshes and on the number of
  cells across the river.

## Sources and terms of use of the data

| Data | Source | Terms of use |
|---|---|---|
| Amplitude and lag of the constituents, mean sea level | Stations of the NOAA Center for Operational Oceanographic Products and Services (CO-OPS), fetched from the [Metadata API](https://api.tidesandcurrents.noaa.gov/mdapi/prod/) (`stations.csv`, `harmonics.csv`) | Public domain ([Disclaimers](https://tidesandcurrents.noaa.gov/disclaimers.html): may be used freely by the public unless noted otherwise) |
| Elevation and bathymetry | Continuously Updated Digital Elevation Model (CUDEM) at 1/9 arc-second, NOAA National Centers for Environmental Information (NCEI); averaged from 11 tiles to 100 m (`dem_100m.txt.gz`) | Not subject to copyright protection within the United States |
| Flow measured in 1957 | USGS Water-Supply Paper 1586-C, Table 1 (`bridge_1957.csv`)[^miller] | Public domain |
| Predicted tide of that day | NOAA CO-OPS [Data API](https://api.tidesandcurrents.noaa.gov/api/prod/) (`tide_1957.csv`) | Public domain (as above) |
| River discharge | U.S. Geological Survey (USGS), National Water Information System: annual means of the gauges 01463500 (Delaware River at Trenton) and 01474500 (Schuylkill River at Philadelphia) (`discharge.csv`) | Public domain |

- Citation of the elevation data: CIRES at the University of Colorado, Boulder. 2014: *Continuously Updated Digital Elevation Model (CUDEM) – 1/9
  Arc-Second Resolution Bathymetric-Topographic Tiles*. NOAA National Centers for Environmental Information.
  <https://doi.org/10.25921/ds9v-ky35> (accessed 2026-12-25)
- The values in `data_noaa/` were cut out, averaged and converted in units. They are not official products of NOAA or USGS, and must not be used
  for navigation.

## Related documents

- [Tide and sea surface](../../../docs/en/users_guide/tide.md) — how the tide is given, and how sea cells are treated
- [The cap on the edge depth](../../../docs/en/users_guide/dry_head_cap.md) — why a river with sloping banks gets extra resistance, and the setting
  that matches the edge depths (§4.2)
- [test/rivsect](../../../test/rivsect/en/README.md) — verification case that compares the discharge of a river with sloping banks with the Manning
  formula
- [Geographic input](../../../docs/en/users_guide/geoinfo.md) — roughness maps (`fn_rn`) and the sea mask (`fn_sw`)
- [estuary_barrage](../../estuary_barrage/en/README.md) — the salt wedge that travels up a tidal river, and an estuary barrage
- [List of verification and validation](../../../docs/en/validation.md)

## References

[^chow]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill. (Tables of the roughness coefficient. The original was not consulted.)
[^alizad]: Alizad, K., Hagen, S. C., Medeiros, S. C., Bilskie, M. V., Morris, J. T., Balthis, L. and Buckel, C. A. (2018): Dynamic responses and implications to coastal wetlands and the surrounding regions under sea level rise. *PLoS ONE*, 13(10), e0205176. <https://doi.org/10.1371/journal.pone.0205176> (roughness coefficients by the amount of marsh grass)
[^dong]: Dong, H., Schuttelaars, H. and De Mulder, T. (2025): A new methodology for explaining nonlinear tidal processes: case study of the Delaware Estuary. *Proceedings of the 41st IAHR World Congress*, 1646–1654. <https://doi.org/10.64697/978-90-835589-7-4_41WC-P1666-cd>
[^cai]: Cai, H., Toffolon, M., Savenije, H. H. G., Yang, Q. and Garel, E. (2018): Frictional interactions between tidal constituents in tide-dominated estuaries. *Ocean Science*, 14, 769–782. <https://doi.org/10.5194/os-14-769-2018> (the strength of the friction on weak constituents is cited there from Jeffreys (1970) and others)
[^drbc]: Chen, F., Zheng, L., Amidon, T., Suk, N. and Kavanagh, K. B. (2024): *Modeling Eutrophication Processes in the Delaware River Estuary: Three-Dimensional Hydrodynamic Model*. DRBC Report No. 2024-4, Delaware River Basin Commission.
[^whitehouse]: Whitehouse, R. J. S. and Chesher, T. J. (1994): *Seabed Roughness in Tidal Flows: A Review of Existing Measurements*. Report SR 360, HR Wallingford. <https://eprints.hrwallingford.com/id/eprint/348/> (Table 1; values of Soulsby (1990))
[^miller]: Miller, E. G. (1962): *Observations of Tidal Flow in the Delaware River*. U.S. Geological Survey Water-Supply Paper 1586-C. <https://doi.org/10.3133/wsp1586C>
[^nwi]: U.S. Fish and Wildlife Service: *National Wetlands Inventory*. <https://www.fws.gov/program/national-wetlands-inventory> (retrieved 2026-12-25)
[^nld]: U.S. Army Corps of Engineers: *National Levee Database*. <https://levees.sec.usace.army.mil/> (retrieved 2026-12-25)
[^dbofs]: Schmalz, R. A., Jr. (2011): *Skill Assessment of the Delaware River and Bay Operational Forecast System (DBOFS)*. NOAA Technical Memorandum NOS CS 24.
