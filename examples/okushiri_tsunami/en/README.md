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

@@SUMMARY@@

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
- **Tide gauges**: Esashi and Iwanai. The benchmark distributes 23 and 13 points read from a printed figure of the records, so
  the variations of short period are lost.
- **Arrival time**: from the accounts of witnesses and from clocks stopped by the water, the first wave is taken to have reached
  Aonae 4 to 5 minutes after the earthquake (Takahashi et al. 1994). The description of the benchmark says that the first wave
  came from the west and the next one, about 10 minutes later, from the east.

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
- **Replacing the parent elevations with the average of the child**: the 450 m and 150 m grids were made from different charts,
  and the sea bed differs by 126 m (rms) at the same place, where the mean depth is 374 m. Overlapped as they are, the boundary
  would have a step, so the elevation of a parent cell under a finer grid is the average of the 3 × 3 child cells.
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

@@TIME@@

The results are written to `result_<case>/<grid>/` and the screen output to `Screen_<case>.log`. `python3 compare.py` prints
only the table of comparison.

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
  point. It is 0 % even in the region of Matsue (14).
- ERR is largest in region 6 (the valley of Monai), 68 %.

### Waves at Aonae

![Water level around the cape of Aonae 5 to 19 minutes after the earthquake, and the largest flooding](figs/aonae.webp)

- **The first wave comes from the west at 4.4 minutes.** The level off the western side of the cape rises to 9.1 m at 5.9
  minutes. The arrival agrees with the 4 to 5 minutes from the witnesses and clocks.
- **The wave passes around the tip of the cape to the east and gathers on the coast of Hatsumatsumae at about 10 minutes.** The
  highest run-up there is 20.7 m, and the highest measured one is 19.2 m.
- **Off the eastern side of the cape, waves of 3.8 m and 4.0 m come at 9.2 and 18.4 minutes**, 5 and 14 minutes after the first
  wave. The material used here does not tell which of them is the wave that "came from the east about 10 minutes later" in the
  description of the benchmark.
- The highest run-up at Aonae is 17.9 m, above the highest measured one of 15.4 m.

### Tide gauges

![Tide gauge records of Esashi and Iwanai and the computed levels, and the levels on both sides of the cape of Aonae](figs/gauges.svg)

| | Esashi | Iwanai |
|---|---|---|
| Time when the level first exceeds 0.1 m, record / computed (min) | 16.3 / 16.6 | 20.8 / 17.7 |
| Highest level, record / computed (m) | 0.93 / 1.65 | 1.40 / 1.09 |
| Lowest level, record / computed (m) | −1.75 / −2.38 | −1.00 / −1.90 |
| Time compared (min) | 0–39 | 0–60 |

- **At Esashi the arrival agrees and the height does not.** The first crest is 0.7 m too high and the drawdown at about 35
  minutes 0.6 m too low.
- **At Iwanai the wave arrives too early.** The record has points only at 20 and 26 minutes, so the rise is known only to lie
  between them. Even so, the computed wave arrives at least 2 minutes too early.
- **The heights are only indicative.** The positions of the gauges are known only to one minute of arc (1.4 to 1.9 km), and the
  450 m grid has no harbour. Within two cells the highest computed level varies from 1.4 to 3.1 m at Esashi and from 0.9 to
  1.7 m at Iwanai.

### The valley of Monai

![Largest flooding in the valley of Monai with grids of 50, 16.7 and 5.6 m, and the offshore water level](figs/valley.webp)

- **The measured 31.7 m is not reached.** The highest run-up in the valley is 15.4, 15.7 and 19.3 m with grids of 50, 16.7 and
  5.6 m. In the figure, ☆ is the point where 31.7 m was measured and ○ the place of the highest computed run-up.
- **The wave off the valley is lower than the wave given in the scale-model experiment.** Its crest is 5.0 m above the initial
  surface, 78 % of the 6.5 m in the experiment (converted to full scale).
- **Most other models are too low as well.** For the same benchmark, ALASKA gives 17.2 and 21.5 m (5 m grids; two versions of the
  terrain with slightly different elevations at the shore) and MOST 17.1 m (6 m grid). GeoClaw reaches about 32 m (NTHMP 2012).

## Where the differences come from

@@SENS@@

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
- **The measured values have a range of their own.** The tide gauge at Esashi went beyond the upper limit of its range
  (Hakodate Meteorological Office). The meaning of the classes 1 to 3 of the run-up points is not given.
- **The elevation is cut off.** In the distributed tables land higher than 500 m in a, 100 m in b and 50 m in c1 and c23 has a
  constant value. The run-up is below these heights everywhere, so the results are not affected.

## Data sources and terms of use

- **Terrain and displacement**: the 14 files on the benchmark page of the NOAA Center for Tsunami Research (Pacific Marine
  Environmental Laboratory of the U.S. National Oceanic and Atmospheric Administration)
  <https://nctr.pmel.noaa.gov/benchmark/Field/Field_Okushiri/>. They were read from nautical charts and topographic maps for the
  run-up model workshop of 1995 (Takahashi 1996).
- **Measurements**: `FieldData.xlsx` of benchmark problem 9 in the repository of the NTHMP benchmark problems
  <https://github.com/rjleveque/nthmp-benchmark-problems>. The run-up is from the report of Tohoku University (DCRC 1994), and
  the tide gauge records were read from a figure.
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
