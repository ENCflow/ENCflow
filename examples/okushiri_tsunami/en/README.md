# okushiri_tsunami — The 1993 tsunami around Okushiri Island computed from its source to the coast and compared with the run-up surveyed in the field and with tide gauge records

English mirror of [examples/okushiri_tsunami/README.md](../README.md).

The tsunami of the Hokkaido Nansei-oki earthquake (M7.8, 12 July 1993, Japan) reached Okushiri Island within a few minutes
and ran up to 31.7 m in the valley of Monai on the western coast. Its run-up was surveyed in detail, and the U.S. National
Tsunami Hazard Mitigation Program (NTHMP) uses it as a benchmark problem that compares inundation models with field data.

This example takes a published source model and the terrain distributed for the benchmark, and computes the tsunami from the
source in the Sea of Japan to the coast of the island with nested grids (450 m → 150 m → 50 m, and down to 5.6 m in the
valley of Monai only). The result is compared with the run-up at 124 points and with the tide gauge records of Esashi and
Iwanai. The roughness is a representative value for the sea bed (Manning n = 0.025), and no value has been fitted to the
measurements.

**Summary of results**:

- **The average over the island agrees, and each coast is off.** The mean ratio K of measured to computed run-up is 1.02 and its
  scatter κ is 1.48 (the guide of the Japan Society of Civil Engineers is 0.95 to 1.05, and below 1.45). The computation is 20 %
  too high on the eastern coast, a little more than 10 % too low on the northern coast, and 1.6 to 3.6 times the measured value at
  Matsue in the south-east. The computation of Takahashi et al. (1994), who made the source model, is off in the same direction on
  each coast.
- **The measured 31.7 m in the valley of Monai is not reached.** A grid of 5.6 m gives 19.3 m. The main cause is that the wave off
  the valley is too low. On the terrain of the scale-model experiment, the wave of the experiment gives 32.7 m and the wave of
  this example 24.1 m.
- **The first wave reaches Aonae after 4 to 5 minutes, as witnesses reported.** In the computation it comes from the west at 4.4
  minutes. The second wave, which came from the south-east about 10 minutes later, appears as the wave reflected at Hatsumatsumae.
- **At the tide gauge of Esashi the arrival agrees and the highest level is 0.7 m too high.** At Iwanai the wave arrives about
  4 minutes earlier than in the record. Compared with the times from witnesses and clocks, it arrives 2 to 5 minutes too late at
  every place on the coast of Hokkaido, Iwanai included.
- **The places that are off stay off whatever is changed.** In seven computations with other grids, roughness, ground motion, slope
  correction and time step, K of all points is 0.98 to 1.08. The east stays too high, the north too low, and Matsue far off.

**Contents**

- [Tsunami and measurements](#tsunami-and-measurements)
- [Model setup](#model-setup)
- [How to run](#how-to-run)
- [Results](#results)
- [Where the differences come from](#where-the-differences-come-from)
- [Limitations](#limitations)
- [Data sources and terms of use](#data-sources-and-terms-of-use)
- [Related documents](#related-documents)

## Tsunami and measurements

![Initial water level of the tsunami, terrain of the island and extent of the grids](figs/setup.webp)

- **Source**: model DCRC-17a of Tohoku University (Takahashi et al. 1995). The vertical displacement of the ground caused by
  the slip of three faults is distributed as a table for each grid. The largest uplift is 4.9 m, and Okushiri Island sinks by
  0.3 to 1.1 m.
- **The source was chosen to agree with the run-up of this tsunami.** Among 24 sets of faults it is the one that agrees best
  with the distribution of the run-up on Okushiri Island, the arrival times and the subsidence of the island (Takahashi
  et al. 1994). An average run-up that agrees with the measurement is therefore no evidence that a model can predict a tsunami.
  What is worth looking at is how the agreement changes from place to place, and the difference from other models with the same
  source.
- **Run-up**: 124 points surveyed by Tohoku University, corrected for the tide. They range from 1.4 to 31.7 m. The
  distributed table marks them with a class from 1 to 3 (102, 15 and 7 points) without saying what it means. No point is
  therefore left out because of its class; the values for each class are listed as well.
- **Tide gauges**: Esashi and Iwanai. The benchmark distributes 23 and 13 points read from a printed figure of the records. The
  points of Iwanai are few, and the shape between the crests and troughs is lost.
- **Arrival times**: the times when the waves reached Aonae and six places in Hokkaido are known from the accounts of witnesses and
  from submerged clocks (Takahashi et al. 1994). At Aonae it was 4 to 5 minutes after the earthquake. The description of the
  benchmark says that the first wave came from the west and the next one, about 10 minutes later, from the east.

**Positions of the points**: with their longitudes and latitudes placed on the grid as they are, the median distance of the
points from the coastline is 121 m. A shift of 0.14 km to the east and 0.08 km to the south reduces it to 80 m, and the points
are compared at the shifted positions. The shift was found from the distance to the coastline alone, not from the run-up
(`python3 compare.py align`). The NTHMP report (2012) also says that the distributed grids still have a lateral shift, due to
errors in the conversion between the old Tokyo datum and WGS84.

## Model setup

### Grids

| Grid | Spacing (m) | Cells | Time step (s) | Area | Region in the distributed data |
|---|---|---|---|---|---|
| a | 450 | 379 × 687 | 0.9 | From the source to the western coast of Hokkaido | A |
| b | 150 | 153 × 207 | 0.3 | The whole of Okushiri Island | B1, B2, B3 |
| c1 | 50 | 111 × 93 | 0.3 | Aonae and Hatsumatsumae | C1 |
| c23 | 50 | 39 × 201 | 0.3 | Western coast of the island | C23 |
| d1 | 16.7 | 90 × 108 | 0.1 | Around the valley of Monai (case valley) | D1 |
| e1 | 5.6 | 51 × 48 | 0.025 | Valley of Monai (case valley) | E1 |

`make_init.py` turns the distributed tables into nested grids as follows.

- **Dropping the edge rows and columns**: the tables have one extra row and column on the south and west sides. Without them the
  corners of the parent and child cells coincide, and the ratio of the spacings is exactly 3.
- **Checking the positions of the grids**: at the position given in the distributed description, the elevations of d1 differ from
  those of its parent by 14 m (rms). A shift of 417 m to the south and 67 m to the east reduces the difference to 1.7 m, and the
  grid is placed there.
- **Replacing the parent elevations with the average of the child**: at the same place the sea bed of the 450 m and 150 m grids
  differs by 126 m (rms; the mean depths are 303 and 374 m), apparently because they were made from different charts (description of
  the benchmark). Overlapped as they are, the boundary would have a step, so the elevation of a parent cell under a finer grid is
  the average of the 3 × 3 child cells.
- **Filling the gap**: none of the three tables covers the north-western corner of b. The values of a are interpolated bilinearly
  there.

### How the tsunami starts

The distributed displacement is meant as the initial water level of a sudden movement. The terrain is the elevation plus the
displacement (`z_*.txt`), the initial water level equals the displacement (`f_htype = 3`, `fn_hinit = 'e_*.txt'`), and the
computation starts when the ground has finished moving. The depth of the sea is the same as before the earthquake, and only the
surface takes the shape of the displacement. The land sinks by the same table, so the tsunami reaches a coast that has subsided.
To move the ground over a period of time, use the [prescribed bed motion](../../../docs/en/users_guide/bedmotion.md)
(example [tsunami_fault](../../tsunami_fault/en/README.md)).

### Other settings

| Item | Value |
|---|---|
| Computed time | 60 minutes from the earthquake (9 minutes for the cases of the valley of Monai, 30 minutes for the sensitivity cases) |
| Boundaries | Long-wave radiation on the four sides of a (`f_bc_* = 2`). A child grid takes its boundary values from the parent (two-way, default `&list_nest`) |
| Roughness | n = 0.025 (uniform) |
| `f_gravity_correction` | 0 (default 2). In deep water over a steep coast the correction slows the waves ([gravity correction on steep slopes](../../../docs/en/users_guide/steep_slope.md)) |
| `fn_enc = '-'` | Makes the program read `&list_enc`. Without it the values in that list are not used |

The parameter file names in the list of nested grids (`set_<case>/nest.txt`) contain `/` and are therefore in quotes. Without
them the reading of the line ends at the `/`.

| Case | What differs from base |
|---|---|
| base | (reference; a, b, c1 and c23) |
| valley, valley17 | The valley of Monai refined down to 5.6 m and 16.7 m (the first 9 minutes only) |
| valley_n015 | valley with a roughness of 0.015 |
| fine | A single 50 m grid over the whole island (outside c1 and c23 the terrain is interpolated bilinearly from the 150 m values) |
| b150 | Without the 50 m grids |
| n015, n035 | Roughness 0.015 and 0.035 |
| fixbed | The ground does not move; only the water surface takes the shape of the displacement |
| grav2 | With the correction on steep slopes (the default) |
| dthalf | Half the time step |
| lab | The terrain of the scale model in the example [monai_valley](../../monai_valley/en/README.md) with the offshore wave of base (`make lab`; isolates the cause in the valley of Monai) |

### How the results are compared

- **Computed run-up**: the elevation plus the largest depth (the height of the water surface) of the land cells where the depth
  reached 5 cm or more. A sea cell next to land that stays dry counts too, with its highest level, because beaches and cliffs
  can be narrower than a cell.
- **Pairs with the points**: each point is compared with the nearest cell reached by the water. Four points farther than 0.5 km
  are left out, and 120 points are compared.
- **K and κ** (Aida 1977): the geometric mean and the geometric standard deviation of the ratio $`K_i = R_i / H_i`$ of the
  measured value $`R_i`$ to the computed value $`H_i`$. K above 1 means that the computation is too low, and κ close to 1 means
  little scatter.

```math
\log K = \frac{1}{n}\sum_{i=1}^{n}\log K_i , \qquad
\log \kappa = \left[\frac{1}{n}\left(\sum_{i=1}^{n}(\log K_i)^2 - n(\log K)^2\right)\right]^{1/2}
```

The tsunami assessment method of the Japan Society of Civil Engineers (2016) takes 0.95 < K < 1.05 and κ < 1.45 as a guide
for the reproduction over a wide area.

**ERR** (NTHMP 2012) is the relative error between the minimum, mean and maximum of the measured and computed run-up in each of
19 regions of the island. It is 0 when the computed mean lies between the measured minimum and maximum, and otherwise the error
of the minimum, mean or maximum, whichever differs least. The guide is 20 % on average over the regions.

## How to run

```bash
cd examples/okushiri_tsunami
make              # link the executable, download the data (about 4.5 MB), make the inputs and settings
make run          # base (the whole island for 1 hour) and valley (the valley of Monai with a 5.6 m grid for 9 minutes)
make sens         # the other cases (except lab, which isolates the cause in the valley)
make lab          # give the offshore wave of base to the terrain of the example monai_valley (also downloads its data)
make figs         # figures (Japanese and English) and the table of comparison (English)
```

The data are not part of the example. The first `make` downloads them from their sources with `fetch_data.py`, checks them with
SHA-256 and writes them to `data_okushiri/` (a network connection is needed).

On a computer with four cores, base takes about 18 minutes with four threads, valley 10 to 16 minutes with one thread and lab about 18
minutes with one thread. The other cases take about 1 hour 45 minutes when four of them run side by side with one thread each
(`OMP_NUM_THREADS=1 make -j4 sens`).

The results are written to `result_<case>/<grid>/` and the screen output to `Screen_<case>.log`. `python3 compare.py` prints
only the table of comparison. The wave of the scale-model experiment in the figure of the valley of Monai is drawn only when the data
of monai_valley are there (after `make lab`, for example).

## Results

### Run-up around the island

![Run-up along the coast (measured and computed) and the division of the coast](figs/runup.svg)

| | All | West | South | East | North |
|---|---|---|---|---|---|
| Number of points compared | 120 | 20 | 44 | 17 | 39 |
| K | 1.02 | 1.10 | 0.96 | 0.84 | 1.15 |
| κ | 1.48 | 1.42 | 1.56 | 1.34 | 1.39 |
| K (Takahashi et al. 1994) | 1.05 | 1.16 | 0.98 | 0.83 | 1.24 |
| κ (Takahashi et al. 1994) | 1.47 | 1.43 | 1.30 | 1.55 | 1.35 |

- **The average over the island agrees.** K is within the guide of 0.95 to 1.05, and κ is slightly above the guide of 1.45.
- **Large differences remain at single points.** At 86 of the 120 points the measured value is 0.67 to 1.5 times the computed
  one.
- **Coast by coast, the computation is off.** It is 20 % too high on the eastern coast and a little more than 10 % too low on
  the northern coast. The computation by Takahashi et al. (1994), who made the source model (same source, grids of the same
  spacing, model TUNAMI-N2), gives K in the same order of the coasts.
- **The largest cluster of errors is at Matsue, east of Hatsumatsumae.** The computed run-up is 12 to 18 m against a measured
  3.8 to 8.4 m. In the computation, the stretch of high run-up at Hatsumatsumae reaches about 1 km farther east than in the
  measurements. Without these five points κ of all points is 1.39.
- **The class of the points matters as well.** With the points of class 1 only, K = 1.10 and κ = 1.38.

### The 19 regions and other models

![Run-up in the 19 regions of the NTHMP (measured, this example, ALASKA model)](figs/regions.svg)

- The mean ERR is 7.6 % against the points of Tohoku University and 10.8 % against the values of Kato and Tsuji (1994). Both are
  within the guide of 20 %. The seven models in the report have 9 to 19 %.
- ERR is 0 when the computed mean falls within the measured range, so it is more lenient than K and κ, which compare point by
  point. It is 0 % even in the region of Matsue (14). With only the cells nearest to the measured points, the mean becomes 13.5 %.
- ERR is largest in region 6 (the valley of Monai), 68 %. Even with the 5.6 m grid in the valley (case valley) it is 42 %, larger
  than that of the seven models in the report (0 to 30 %).

### Waves at Aonae

![Water level around the cape of Aonae 5 to 14 minutes after the earthquake, and the largest flooding](figs/aonae.webp)

- **The first wave comes from the west at 4.4 minutes.** The level off the western side of the cape rises to 9.1 m at 5.9
  minutes. The arrival agrees with the 4 to 5 minutes from the witnesses and clocks.
- **The wave passes around the tip of the cape to the east and gathers on the coast of Hatsumatsumae at about 10 minutes.** The
  highest run-up there is 20.7 m, and the highest measured one is 19.2 m.
- **The wave reflected at Hatsumatsumae hits the tip of the cape from the south-east at 14 minutes.** The level at the tip is
  5.9 m. This is about 10 minutes after the first wave, as the description of the benchmark says of the second wave. In the
  computation by ALASKA in the report, too, the wave reflected at Hatsumatsumae comes from the south-east at about that time
  (NTHMP 2012).
- The highest run-up at Aonae is 17.9 m, above the highest measured one of 15.4 m.

### Arrival times

| Arrival (min) | Aonae, west | Aonae, east | Sukki | Setana | Taisei | Shimamaki | Esashi | Iwanai |
|---|---|---|---|---|---|---|---|---|
| Witnesses and clocks (Takahashi et al. 1994) | 4–5 | 4–5 | 3 | 5 | 5 | 5 | 11 | 15 |
| Computed | 4.4 | 5.1 | 5.1 | 8.4 | 9.1 | 10.1 | 12.9 | 17.2 |
| Shortest time from the edge of the source | – | – | 5.7 | 8.9 | 9.0 | 10.4 | 12.8 | 17.0 |

The computed value is the time when the level has changed by 0.5 m. For Aonae it is that of one point offshore on each side of the
cape. For the six places in Hokkaido (see map (a) in [Tsunami and measurements](#tsunami-and-measurements)) it is the earliest on
the coast within 3 km of the place. The shortest time is that of the fastest path from the edge of the source (the sea where the
initial level is ±0.5 m or more) at the speed of long waves, $`\sqrt{gh}`$ (`python3 compare.py travel`).

- **Aonae agrees, and everywhere on the coast of Hokkaido the wave arrives 2 to 5 minutes later than reported.** Even with a change
  of 0.1 m, all places but Esashi (8.7 minutes) are later.
- **The delay is not an error in how the waves travel in the computation.** The computed arrival agrees with the shortest time
  within 0.6 minutes. With this source and this terrain, a change of 0.5 m cannot arrive by the reported times. In the computation
  of Takahashi et al. (1994) with the same source, too, the wave takes about 6 minutes to a point about 20 km off Taisei (Figure 14
  of the paper).
- **Whether the source, the terrain or the reports are the cause was not separated.** The difference would shrink if the real edge
  of the source were closer to the coast, the sea deeper, or the reported times too early. The places may differ too, because the
  paper gives only their names.

### Tide gauges

![Tide gauge records of Esashi and Iwanai and the computed levels, and the levels on both sides of the cape of Aonae](figs/gauges.svg)

| | Esashi | Iwanai |
|---|---|---|
| Time when the level first exceeds 0.1 m, record / computed (min) | 16.3 / 16.6 | 21.8 / 17.7 |
| Time when the level first falls below −0.1 m, record / computed (min) | 9.9 / 9.0 | 32.4 / 32.5 |
| Highest level until 40 min, record / computed (m) | 0.93 / 1.65 | 0.97 / 1.02 |
| Lowest level until 40 min, record / computed (m) | −1.75 / −2.38 | −1.00 / −1.90 |
| Highest level until 60 min, record / computed (m) | (record ends at 39 min) / 2.08 | 1.40 / 1.09 |

- **At Esashi the arrival agrees.** The start of the drawdown and the rise that follows agree within a minute. The crests at about
  21 and 27 to 29 minutes are close too: 1.02 and 1.14 m against 0.90 and 0.93 m in the record.
- **The height at Esashi is off at the first crest and in the drawdowns.** The highest computed level is 1.65 m, at 18 minutes.
  At that time the record is at about 0.4 m, on a smooth rise to its crest at 21 minutes (figure of the original record, Figure
  5-54 of NTHMP 2012). The drawdown between the crests is 0.7 m too low, and that at about 35 minutes 0.6 m.
- **At Iwanai the wave arrives about 4 minutes too early.** The distributed points are only at 20 and 26 minutes, so the 21.8
  minutes of the record were read from the same figure of the original record.
- **The error in the highest level until 40 minutes is 27 % at Esashi and 2 % at Iwanai.** It is the difference divided by the
  range between the highest and lowest levels of the record. For the seven models in the report it is 8 to 99 % (43 % on average)
  at Esashi and 6 to 59 % (36 %) at Iwanai (Table 1-11 of NTHMP 2012).
- **Divided by the highest level of the record, the error at Esashi is 79 %.** The formula in the report divides in this way.
  The values in the table, however, match the highest levels of the models read from Figure 1-13 when the difference is divided by
  the range of the record, so the comparison above uses the range.
- **The highest wave at Esashi seems to have come after the end of the distributed record.** The Japan Meteorological Agency
  gives a tsunami height of 1.75 m or more at Esashi, beyond the measuring range (Hakodate Meteorological Office). The number is
  the same as that of the deepest drawdown in the record (−1.75 m), however, and may refer to it. The highest computed level is
  2.1 m, at 50 minutes, and the seven models in the report range from 1.4 m to more than 4 m.
- **The heights are only indicative.** The positions of the gauges are known only to one minute of arc (1.4 to 1.9 km), and the
  450 m grid has no harbour. Within two cells the highest level computed in 60 minutes varies from 1.4 to 3.1 m at Esashi
  and from 0.9 to 1.7 m at Iwanai.

### The valley of Monai

![Largest flooding in the valley of Monai with grids of 50, 16.7 and 5.6 m, and the offshore water level](figs/valley.webp)

- **The measured 31.7 m is not reached.** The highest run-up in the valley is 15.4, 15.7 and 19.3 m with grids of 50, 16.7 and
  5.6 m. In the figure, ☆ is the point where 31.7 m was measured and ○ the place of the highest computed run-up.
- **The wave off the valley is lower than the wave given in the scale-model experiment.** Its crest is 5.0 m above the initial
  surface, 78 % of the 6.5 m in the experiment (converted to full scale).
- **Most other models are too low as well.** For the same benchmark, ALASKA gives 17.2 and 21.5 m (5 m grids; two versions of the
  terrain with slightly different elevations at the shore) and MOST 17.1 m (6 m grid). SELFE differs from the measured value by
  20 % (grid of about 5 m), and GeoClaw reaches about 32 m (NTHMP 2012).

## Where the differences come from

### Computations with changed settings

![K by coast and the highest run-up when the settings are changed](figs/sens.svg)

| Case | K | κ | Valley of Monai (m) | Aonae (m) | Hatsumatsumae (m) |
|---|---|---|---|---|---|
| Measured | | | 31.7 | 15.4 | 19.2 |
| base | 1.02 | 1.48 | 15.4 | 17.9 | 20.7 |
| 50 m on the whole island (fine) | 0.99 | 1.47 | 15.3 | 18.0 | 20.6 |
| 150 m on the whole island (b150) | 1.08 | 1.48 | – | 16.6 | 15.1 |
| Roughness 0.015 (n015) | 0.98 | 1.48 | 15.8 | 19.2 | 21.3 |
| Roughness 0.035 (n035) | 1.06 | 1.47 | 14.9 | 16.2 | 19.8 |
| The ground does not move (fixbed) | 1.03 | 1.47 | 15.2 | 16.8 | 20.7 |
| Correction on steep slopes (grav2) | 1.02 | 1.48 | 15.2 | 17.8 | 20.7 |
| Half the time step (dthalf) | 1.02 | 1.47 | 15.3 | 17.8 | 20.6 |

The vertical lines in the five panels on the left are K = 1, and those in the three panels on the right the highest measured
values. The grey marks are the computation of Takahashi et al. (1994).

- **The average over the island stays close to the measurement whatever the roughness.** Between 0.015 and 0.035 the run-up
  changes by 4 % on average in each direction, and K is 0.98 to 1.06. The measurements do not determine the roughness.
- **With a single 50 m grid over the whole island, K of all points is 0.99.** On the northern and eastern coasts, which had 150 m
  cells, the run-up is 5 to 6 % higher on average. The northern coast gets closer to the measurement (K = 1.10) and the eastern
  one farther from it (K = 0.79). The terrain there is interpolated from the 150 m values, so the effect of finer terrain remains
  unknown.
- **The interfaces of the nested grids matter only near the edges of the child grids.** Compared with fine, the highest level on
  land inside c1 and c23 differs by 0.1 m (rms) farther than 10 cells from the edge, and by 0.9 m closer to it. The largest
  difference, 6.9 m, is at the south-western corner of the island, between c1 and c23.
- **With 150 m cells on the whole coast of the island the run-up is 5 % lower on average.** The highest run-up at Hatsumatsumae
  drops from 20.7 to 15.1 m.
- **Leaving out the subsidence of the ground changes the run-up by only 1 % on average.** At single points the difference is 0.5 m
  (rms) and at most 3.0 m. The highest run-up at Aonae drops from 17.9 to 16.8 m.
- **The correction on steep slopes (the default) hardly changes the result.** At single points the difference is 0.08 m (rms) and at
  most 0.3 m. The wave reaches Esashi 0.1 minutes later.
- **Halving the time step hardly changes the result.** The difference is within 0.2 m at all points but one. That one (0.9 m) is at
  the south-western corner of the island, where the difference at the interfaces is largest.

### The differences between the coasts, and Matsue

- **The differences gather on parts of the coast.** Of the 39 points in the north, the 15 around Inaho at the northern tip are off
  (K = 1.44), and the other 24 agree (K = 1.00). Of the 17 points in the east, the 5 in the south (13 to 14.5 km to the north on
  the map) are off most (K = 0.67), and K of the rest is 0.92.
- **Too high in the east and too low in the north: this remains whatever is changed.** In every case K
  is 0.79 to 0.89 in the east and 1.10 to 1.18 in the north.
- **Other models with the same source are off in the same places.** SELFE has large errors on the eastern coast, and NEOWAVE is too
  low on the south-western coast from Monai to Aonae (NTHMP 2012).
- **Takahashi et al. (1994) say that the source has to be adjusted.** Their computation is too high near Esashi in Hokkaido, so
  the initial tsunami height in the southern part of the south fault has to be smaller, and the adjustment may affect the eastern
  coast of Okushiri Island too.
- **Matsue is too high because the waves that pass around the cape gather over a stretch that reaches too far east.** Takahashi
  et al. (1994) see the high run-up at Hatsumatsumae as a concentration by refraction over the wide shallows south of the cape,
  which depends on the details of the sea bed and on the direction of the waves. Other grids or roughness values do not remove the
  difference: the computed run-up is 1.6 to 3.6 times the measured value with 50 m on the whole island, and 1.6 to 3.3 times with a
  roughness of 0.035.
- **The seven other models are off most at Matsue, too.** Their ERR in this region is 16 to 161 % (74 % on average; NTHMP 2012).
- **In the computation of Takahashi et al. (1994) Matsue is not off.** In Figure 15 of the paper the computed run-up at the three
  points of Matsue is about 5, 7.5 and 10 m, close to the measured 5.0, 6.9 and 8.4 m. Hatsumatsumae is too low instead: 9 to
  13 m against the measured 19.2 m. The height of the gathered waves differs between models: the highest run-up at Hatsumatsumae
  is 10.5 m in MOST and 15 m in ALASKA (NTHMP 2012). What makes the difference is not known.

### Why the run-up in the valley of Monai is low

The terrain of the scale-model example [monai_valley](../../monai_valley/en/README.md) is that of the valley in this example,
apart from small differences in elevation at the shore. Giving two offshore waves to it isolates the effect of the wave.

| Terrain (cells of 5.6 m at full scale) | Offshore wave | Highest run-up above the initial surface |
|---|---|---|
| Scale model | Wave of the experiment (crest 6.5 m) | 32.7 m |
| Scale model | Wave of this example (crest 5.0 m; case lab) | 24.1 m |
| This example | Wave of this example (case valley) | 20.2 m |

- **The main cause of the low run-up in the valley is the low offshore wave.** Changing the wave alone, with the terrain and the
  model unchanged, changes the run-up by about 9 m. The valley is not the only low place either: at four of the five other points
  within 1 km of it (measured 13.7 to 17.7 m) the measured value is 1.3 to 1.6 times the computed one. The fifth nearly agrees.
- **The small differences in the terrain matter too.** With the same wave the two terrains differ by about 4 m. This includes the
  difference in the computed area, because the scale model is a tank equivalent to a width of 1.4 km. ALASKA also gives two
  values, 17.2 and 21.5 m, for the same two terrains.
- **Roughness and grids do not make up the difference.** With a roughness of 0.015 the run-up is 20.0 m. In the scale-model
  example a grid four times finer raises it by 14 %.
- **The 31.7 m in the valley was not considered when the source was chosen.** Takahashi et al. (1994) expect a computation
  with very fine grids to explain it. In this example a 5.6 m grid does not reach it.
- **The difference from other models is not explained.** It is not known what separates GeoClaw (about 32 m) and SELFE (20 % off),
  which are close to the measured value, from ALASKA, MOST and this example, with 17 to 22 m.

### The differences at the tide gauges

- **There are three possible causes of the high wave at Esashi.** The southern part of the source may give too high a wave (as
  Takahashi et al. 1994 point out, above), the breakwaters of the harbour are not in the grid, and the tide gauge may respond
  slowly. The GeoClaw chapter of the report suspects a fault or a damped response of the gauge from the strange shape of the
  record (NTHMP 2012). How much each contributes was not separated.
- **Of the three models with an error below 20 % at Esashi, two used another grid or another way to choose the point.** NEOWAVE has
  a 150 m grid at Esashi, and ATFM took the best of the 9 points around it. The report does not give the conditions of FUNWAVE
  (NTHMP 2012). This example takes one point of the 450 m grid and does not choose among points.
- **The early arrival at Iwanai is common to other models.** NEOWAVE is about 5 minutes earlier than the record, and SELFE is early
  too. The report considers the record of Iwanai unsuitable for validation: the models resemble each other and differ largely from
  the record, and the gauge stands inside a harbour of complex shape (NTHMP 2012).
- **The measured times of arrival have a range of their own.** At Iwanai, the 15 minutes from witnesses and clocks are about 7
  minutes earlier than the tide gauge. At Esashi, witnesses and clocks give 11 minutes and the Japan Meteorological Agency about 7
  (Hakodate Meteorological Office). The record has a small rise of 0.07 m at 7.3 minutes, which the computation does not have.

## Limitations

- **The source was chosen to agree with the run-up of this tsunami.** An average that agrees says nothing about the accuracy of
  a tsunami forecast. No other source was compared.
- **The island sinks 0.2 to 0.3 m more than measured in the south and the east.** The measured subsidence at 8 sites is 0.30 to
  0.80 m, and that of the distributed table 0.4 to 1.0 m. The table agrees within 0.1 m with the subsidence computed by
  Takahashi et al. (1994). The computed values in Figures 6 and 13 of the paper are taken to be interchanged, so the comparison is
  with Figure 6.
- **The points and the grids could not be aligned completely.** Even after the shift, the median distance of the points from the
  coastline is 80 m. Changing the shift by 0.1 km moves K of all points between 1.00 and 1.06.
- **The eastern and northern coasts of the island have 150 m cells.** No finer terrain is distributed.
- **There are no coastal structures or buildings.** The resistance of seawalls, breakwaters and houses and the movement of
  debris and sediment are not computed. The harbours are not in the grids either.
- **The tide is constant at mean sea level.** The tidal variation in this area is 30 to 40 cm (description of the benchmark).
- **The certainty of the measured values is partly unknown.** The meaning of the classes 1 to 3 of the run-up points is not given.
  The tide gauge records are values read from printed figures.
- **The elevation is cut off.** In the distributed tables land higher than 500 m in a, 100 m in b and 50 m in c1 and c23 has a
  constant value. The run-up is below these heights everywhere, so the results are not affected.

## Data sources and terms of use

- **Terrain and displacement**: the 14 files on the benchmark page of the NOAA Center for Tsunami Research (Pacific Marine
  Environmental Laboratory of the U.S. National Oceanic and Atmospheric Administration)
  <https://nctr.pmel.noaa.gov/benchmark/Field/Field_Okushiri/>. They were made from nautical charts and topographic maps for the
  run-up model workshop of 1995 (Takahashi 1996). Only the fine grids of the valley of Monai (d1 and e1) come from the data of a
  surveying company, laid over the coarser grid by matching the shorelines (description of the benchmark).
- **Measurements**: `FieldData.xlsx` of benchmark problem 9 in the repository of the NTHMP benchmark problems
  <https://github.com/rjleveque/nthmp-benchmark-problems>. The run-up is from the report of Tohoku University (DCRC 1994), and
  the tide gauge records were read from a figure. The "description of the benchmark" in the text is `Description.pdf` in the same
  place.
- Both were downloaded in December 2026. Neither source states whether the files may be redistributed, so the example does not
  contain the data, only the script `fetch_data.py` that downloads them. The licence of ENCflow does not apply to these data.
- The positions, measurements and results of other models in the 19 regions are values from Table 1-11 and Figure 2-24 of the
  NTHMP report (2012), and K and κ by coast are those in Figure 16 of Takahashi et al. (1994). They are given in `compare.py` with
  their sources.

**References**

- Takahashi, T., Takahashi, T., Shuto, N., Imamura, F. and Ortiz, M. (1995): Source models for the 1993 Hokkaido Nansei-Oki
  earthquake tsunami. *Pure and Applied Geophysics*, 144, 747–767 (source model DCRC-17a)
- Takahashi, T., Shuto, N., Imamura, F. and Matsutomi, H. (1994): The measured and computed Hokkaido Nansei-Oki earthquake
  tsunami of 1993. *Coastal Engineering 1994*, 886–900 (computation with the same source, and K and κ by coast; "Takahashi et al.
  1994" in the text)
- Takahashi, T. (1996): Benchmark problem 4. The 1993 Okushiri tsunami — Data, conditions and phenomena. *Long-Wave Runup
  Models*, World Scientific, 384–403 (source of the distributed terrain and displacement; the original could not be obtained and is
  cited through the description of the NTHMP benchmark)
- National Tsunami Hazard Mitigation Program (2012): *Proceedings and Results of the 2011 NTHMP Model Benchmarking Workshop*.
  NOAA Special Report (the 19 regions, the definition of ERR, results of other models)
- Disaster Control Research Center (1994): *Tsunami Engineering Technical Report* No. 11, Tohoku University (run-up survey; cited
  through the description of the NTHMP benchmark)
- Kato, K. and Tsuji, Y. (1994): Estimation of fault parameters of the 1993 Hokkaido-Nansei-Oki earthquake and tsunami
  characteristics. *Bull. Earthq. Res. Inst.*, 69, 39–66 (another run-up survey; cited through the NTHMP report)
- Aida, I. (1977): Simulations of large tsunamis occurring in the past off the coast of the Sanriku district. *Bull. Earthq.
  Res. Inst.*, 52, 71–101 (in Japanese; K and κ; cited through JSCE 2016)
- Japan Society of Civil Engineers, Nuclear Civil Engineering Committee, Tsunami Evaluation Subcommittee (2016): Tsunami
  Assessment Method for Nuclear Power Plants in Japan 2016 (in Japanese; guide values of K and κ)
- Hakodate Meteorological Office: The 1993 Hokkaido Nansei-oki earthquake
  <https://www.data.jma.go.jp/hakodate-c/knowledge/nanseioki.html> (in Japanese; magnitude, heights at Esashi and Iwanai)

## Related documents

- [Nesting](../../../docs/en/users_guide/nest.md) (settings of nested grids)
- [Initial conditions](../../../docs/en/users_guide/initial.md) (map of the initial water level)
- [Prescribed bed motion](../../../docs/en/users_guide/bedmotion.md) (making the ground motion from fault parameters)
- [Gravity correction on steep slopes](../../../docs/en/users_guide/steep_slope.md) (why the correction is switched off for
  tsunamis on steep coasts)
- [Example monai_valley](../../monai_valley/en/README.md) (the scale-model experiment of the valley of Monai)
- [Example tsunami_fault](../../tsunami_fault/en/README.md) and [example tsunami_coast](../../tsunami_coast/en/README.md)
  (tsunamis generated from faults, coastal subsidence and uplift)
- [List of examples](../../README.en.md)
