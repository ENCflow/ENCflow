# teton_dam — flood from a dam failure, compared with field records

English mirror of [examples/teton_dam/README.md](../README.md).

At 11:57 on 5 June 1976 the Teton Dam in Idaho, USA, a 93 m high earthfill dam that was being filled for the first time, failed. About
300 million m³ of water ran through the canyon and spread over the plain, and 11 people died. The water then went down the Snake River, and the
discharge at the gauging station 115 km downstream was largest at 23:00 on the next day.

The US Geological Survey (USGS) surveyed the arrival times of the leading edge, the peak discharges, the high-water marks and the flooded area,
and published them in a report and on flood maps. This example computes the flood with the two-dimensional shallow water model of ENCflow and
compares it with these records. The valley and the plain down to 115 km below the dam are computed on a 200 m grid.

The outflow from the dam, the terrain and the roughness are taken from the reports and from public data. No value was tuned to match the records.

**Summary of results**:

- **The leading edge reaches the towns on the plain later than recorded; farther downstream it agrees, except at Roberts.** Rexburg, about 25 km below
  the dam, is reached 39 minutes later than recorded by the Bureau of Reclamation. At 4 of the 5 places 36 to 115 km downstream the difference is at
  most 46 minutes. The remaining one, Roberts (69 km), is reached 2 hours late.
- **The arrival in the towns depends strongly on the outflow assumed for the first hour.** There is no record of the reservoir level for the first two
  hours after the breach, and the base case uses a curve estimated by the Corps of Engineers. When the recorded volume is released at a constant rate
  over these two hours, the delay at Rexburg shrinks to 11 minutes. Neither curve contradicts the records.
- **The maximum water levels are about 0.6 m too high on the upper plain.** From the dam to the Menan Buttes, 80 % of the marks are within 1 m.
- **The flooded area agrees well upstream and is too large downstream.** The computation covers 98 % of the mapped area, and floods another 142 km²
  that the maps do not show.
- **The peak discharge downstream is 1.5 to 2.0 times the record and comes 10 to 11 hours early.** The maximum levels at Idaho Falls and below are
  also about 2 m too high. In the computation the water leaves the plain too fast. The peak at Shelley stays 1.7 to 2.5 times the record when the
  outflow curve, the roughness or the infiltration into the soil is changed.
- **Water that stayed on the plain could explain the disagreement downstream.** According to the report, shallow water collected over wide areas
  behind small dikes on the farmland, and this made the flood downstream smaller. If 0.3 m of water is assumed to stay on the land, the peak discharge
  at Shelley falls to 1.2 times the record and the level difference downstream to 0.7 m. No record supports the 0.3 m, however, and with this
  assumption the leading edge reaches Idaho Falls and Shelley about 1 hour 45 minutes late.
- **A finer grid does not improve the leading edge downstream.** On a grid of 100 m the results upstream hardly change, but the leading edge reaches
  Idaho Falls and Shelley about one and a half hours late. The river is then wider than a cell, and where channel cells lie side by side ENCflow
  counts the water surface of the river wider than it is.

**Contents**

- [Records of the flood](#records-of-the-flood)
- [Set-up of the computation](#set-up-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Effect of the settings](#effect-of-the-settings)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Source of the data and terms of use](#source-of-the-data-and-terms-of-use)
- [Related documents](#related-documents)

## Records of the flood

![Terrain, mapped flood, computed area, towns and gauging stations](figs/setup.webp)

**Figure 1:** Computed area and positions of the records. Light blue: flooded area on the flood maps. Dark blue: channel cells (rivers and canyon
floor). Black dots: high-water marks. The arrival of the leading edge is compared at the white circles, and the discharge is recorded at the red
lines 1 to 6.

Below the dam a deep canyon runs for 8 km and then opens onto a plain. The water crossed the plain to the south-west, spreading to a width of about
10 km near Rexburg, passed the confluence of the Henrys Fork and the Snake River, and went south along the Snake River.

Table 1 Records used in the comparison.

| Record | Number | How it was obtained, and cautions |
|---|---|---|
| Arrival of the leading edge | 10 places | Eyewitnesses and gauging stations. The report marks the canyon, Teton, Sugar City and Rexburg as estimates |
| Peak discharge | 4 places | The upper three were computed after the flood from the marks and the cross-sections (indirect measurements). Shelley is a gauging station |
| High-water marks | 179 | Elevations printed on the flood maps. The positions were read from the maps for this example |
| Flooded area | 356 km² | Read from the 12 flood maps for this example, on a 100 m grid |
| Discharge over time | 30 times | Gauging station at Shelley, 115 km downstream (5 to 10 June) |

**The records do not agree with each other either.** Two points should be known before the computation is compared with them.

- **Arrival in the towns**: for Sugar City the USGS report gives about 13:00, and a later report of the Bureau of Reclamation (the owner of the dam)
  about 13:30. For Rexburg they give about 13:40 and 14:30, 50 minutes apart. The radio station in Rexburg went off the air at 14:40, when the
  power failed.
- **Time of the largest outflow**: by the recorded reservoir levels, the water fell fastest between 14:00 and 14:20. The peak discharge in the canyon
  2.5 miles (4 km) downstream, 65,100 m³/s, on the other hand, is estimated to have passed between 12:30 and 13:30.

## Set-up of the computation

Table 2 Settings and where they come from.

| Item | Setting | Source |
|---|---|---|
| Grid | 200 m (25,000 cells in the computed area). A 100 m grid (101,000 cells) is also computed to see the difference | The Snake River (70–195 m wide) can be represented by one row of cells |
| Time | From 11:00 on 5 June to 0:00 on 8 June (61 hours; for most cases with changed settings, to 0:00 on 7 June). Time step 4 s for the first 11 hours, 8 s afterwards (half of these on the 100 m grid) | |
| Elevation | 10 m elevation data averaged over each cell | USGS 3DEP, surveyed after the flood |
| Embankments and levees | Crests lost by the averaging are kept as high ground one cell wide, with `f_overfall = 1` | From the same elevation data |
| Rivers | Channel cells with the width of the river. The bed is 1.4 m below the water surface in the elevation data; downstream of Roberts it joins the surveyed cross-sections and keeps the weirs | River network: NHD of the USGS. 1.4 m is the mean of 9 cross-sections surveyed in 1976. Positions of the weirs: flood maps of 1976 |
| Roughness | Manning's roughness 0.028–0.047 | Estimated in the report at 25 surveyed cross-sections, interpolated with distance weights |
| Outflow from the dam | Curve in Figure 2. Largest value 51,600 m³/s, volume 310 million m³ | Computed by the US Army Corps of Engineers (HEC) from the recorded reservoir levels |
| River flow before the flood | Teton River 27, Henrys Fork 71, Snake River 233 m³/s | Gauging stations. The Snake River is the 331 m³/s at Shelley minus the other two |

### Outflow from the dam

![Outflow from the dam](figs/outflow.svg)

**Figure 2:** Outflow from the dam. Blue: base case. Green and orange: the two other curves used for comparison. Black dot: recorded peak discharge in
the canyon (the bar is the range of its time).

The failure of the dam is not computed. The water enters at the site of the dam. Its discharge was not measured directly: the record consists of six
readings of the reservoir level. The Corps of Engineers gave these levels to a one-dimensional computation and obtained the curve of the discharge.
The details of its shape between the readings are the Corps' estimate.

The curve stays low for an hour after the breach and then rises steeply. Neither its time nor its size agrees with the recorded peak discharge in the
canyon. Two other curves are therefore computed as well, to see the difference (`qstep` and `qpeak` in Table 4).

Table 3 Water leaving the dam, without the river flow. The volumes are totals from the breach until the time given.

| Curve | Largest discharge (m³/s) | Time | Volume until 13:00 (million m³) | Until 14:00 | Total |
|---|---|---|---|---|---|
| `base` (computed by the Corps of Engineers) | 51,600 | 13:55 | 29 | 155 | 311 |
| `qstep` (reservoir record as it is) | 43,500 | 14:00–14:20 | 83 | 162 | 297 |
| `qpeak` (recorded peak in the canyon) | 65,100 | 13:00 | 123 | 279 | 297 |
| Reservoir record | – | – | – | 162 | 297 |

`base` and `qstep` both agree with the reservoir record. They differ in the first two hours, for which there is no reading. `qpeak` is an extreme case, in
which 1.7 times the recorded volume leaves by 14:00.

### Terrain and rivers

- **Crests of embankments and levees**: in the average over a 200 m cell, embankments and levees a few tens of metres wide disappear and the water
  passes through them. The height that has to be crossed to reach the neighbouring cell is therefore found on the 10 m data. Where it is at least
  0.3 m above the mean elevation, the cell on the crest is raised to it (3,600 cells).
- **Flow over an embankment one cell wide**: `f_overfall = 1` keeps the flow from exceeding critical flow
  ([Overflow and drops](../../../docs/en/users_guide/overflow.md)).
- **Road built after the flood**: the embankment of US Highway 20 west of Rexburg is farmland on the flood map of 1976. It is replaced by a plane that
  joins the ground on both sides.
- **Canyon**: the valley floor is 160–440 m wide. In the average over a 200 m cell the slopes are mixed in and the valley becomes too shallow. The floor
  up to 10 m above the river surface is therefore given as channel cells with their width.
- **In the rivers**: in the elevation data the river is a flattened water surface, and the bed is not visible. The bed is set 1.4 m below that surface.
  Downstream of Roberts, where weirs and dams raise the water, straight lines join the beds of the cross-sections surveyed in 1976. Only at the five
  weirs and dams on the topographic base of the 1976 flood maps is the bed kept 1.4 m below the water surface. The river flow before the flood then
  passes the weirs at a level close to the water surface in the elevation data.
- **Falls at Idaho Falls**: a weir runs obliquely along the river for about 650 m, with a pool on its east side and a lower channel on its west side.
  The two are taken as one river, and its bed is the mean of the two weighted by their areas.
- **Width of the rivers**: taken from the water areas of the river network. A reach of 4.7 km downstream of Idaho Falls is now the lake of a dam;
  there the width of the cross-section surveyed in 1976 (150 m) is used.
- **Channel cells**: one row of cells follows the centre line and is given the width of the river
  ([how to make them](../../../docs/en/users_guide/channel.md#making-the-channel-mask-and-width-coarse-grids)). On the 100 m grid the Snake River is
  wider than a cell in many places; there the width in each cell follows from the share of the cell covered by water.

### Stages of a computation

Each case is computed in three stages. The state at the end of a stage is saved and read by the next (`f_state_save`, `f_state_restore = 2`).

1. `warm`: only the rivers flow for 72 hours, which gives the water surface before the flood. The time step is 10 s, and the initial depth is the
   steady depth for the discharge of the river. It takes about two days until the water given upstream has reached the downstream end and the
   level has settled.
2. `flood`: from 11:00 to 22:00. Time step 4 s; points are recorded every minute.
3. `after`: the rest, until 0:00 on 8 June (`base`, `fine`, `infil`, `hold`) or 0:00 on 7 June (the other cases; the maximum levels have been
   reached by then). The flow is slower, and the time step is 8 s.

Table 4 Cases. Each changes one thing in `base`.

| Case | Changed from `base` |
|---|---|
| `base` | – (200 m grid) |
| `fine` | 100 m grid |
| `mean` | Mean elevation of each cell only, without the crests of embankments and levees |
| `n075`, `n125` | Roughness multiplied by 0.75 and 1.25 |
| `qstep` | The reservoir record (volume that left between two readings) given as constant discharges |
| `qpeak` | A triangle with the recorded peak discharge of the canyon at 13:00. The volume is that of the reservoir record |
| `infil` | Water infiltrates into the soil of the land cells at 10 mm/h, up to 0.2 m in total |
| `hold` | Up to 0.3 m of water is removed from each land cell at once and does not return to the rivers (an assumption for the water held behind small dikes on the farmland) |
| `front` | `f_front_velocity = 1` for the speed of the tip advancing over dry ground |

The 10 mm/h of `infil` was checked with the soil map of the US Department of Agriculture (SSURGO). Of 79 points taken every 2 km inside the mapped flood,
the surface soil is silty clay loam at 33, silt loam at 18, and of other kinds (such as sandy loam) at 28. The saturated hydraulic conductivity of the least permeable
layer in the top 0.5 m is 11 mm/h or less at 42 of the points. 0.2 m is the default soil layer of ENCflow (1 m thick × specific yield 0.2).

The 0.3 m of `hold` is an assumption. The report says that shallow water collected over wide areas, but it does not give the depth. In the records, the water
that had not yet passed Shelley at 0:00 on 7 June (217 million m³) is 0.6 m on average over the mapped area. This case uses the infiltration
function, with a rate of 1000 mm/h and at most 0.3 m.

## How to run

```bash
cd examples/teton_dam
make            # link the executable and write the inputs and settings
make run        # base case
make sens       # 8 cases with changed settings
make fine       # case on the 100 m grid
make figs       # figures (Japanese and English) and tables
```

On a machine with four cores, `OMP_NUM_THREADS=1 make -j4 run sens`, which computes four cases side by side, took 26 to 36 minutes per case and about
1 hour 20 minutes for the nine cases. `make fine` takes about 1.4 hours on four threads.

- The terrain tables `terrain/` are included. `fetch_terrain.py` is the script that fetches the elevations and the river network and writes these tables
  again (needs network access).
- `param.txt` is the annotated setting of the second stage of `base`. `make_init.py` writes the other settings by editing it.

## Results

Results of the base case `base`.

### Arrival of the leading edge

![Arrival of the leading edge](figs/arrival.svg)

**Figure 3:** Arrival of the leading edge. Black and white symbols: records. Lines: this computation (dotted blue: `fine`, on the 100 m grid).
Grey band: range of a one-dimensional computation by the Corps of Engineers with the same outflow curve as `base`.

Table 5 Arrival of the leading edge. In the computation it is the time when the depth passes 0.1 m at a place on land, or when the level has risen by
0.3 m at a place in a river (for a town, the earliest of 5 points). With 0.2 m or 0.5 m instead of 0.3 m, the times in the rivers change by at most 24
minutes. An asterisk (\*) marks the records that the report gives as estimates. A difference is computed minus recorded; plus means that the
computation is late. The difference of the one-dimensional computation is the range of five runs with a roughness of 0.03 to 0.07.

| Place | Distance from the dam (miles) | Record (USGS) | Record (Bureau of Reclamation) | Computed | Difference from USGS (min) | Difference from the Bureau (min) | Difference of the 1-D computation (min) |
|---|---|---|---|---|---|---|---|
| Teton Canyon | 2.5 | 12:05* | – | 12:17 | +12 | – | +1 to +5 |
| Canyon mouth | 5.0 | – | 12:20 | 12:30 | – | +10 | – |
| Teton | 8.8 | 12:30* | – | 13:13 | +43 | – | 0 to +10 |
| Sugar City | 12.3 | 13:00* | 13:30 | 14:15 | +75 | +45 | +40 to +100 |
| Rexburg | 15.3 | 13:40* | 14:30 | 15:09 | +89 | +39 | +60 to +120 |
| Henrys Fork gauge | 22.6 | 15:30 | – | 16:16 | +46 | – | +10 to +130 |
| Menan bridge | 30.6 | 18:00 | – | 17:53 | −7 | – | −30 to +150 |
| Roberts | 43.1 | 21:00 | – | 22:56 | +116 | – | – |
| Idaho Falls | 63.0 | 6 June 1:00 | – | 6 June 0:40 | −20 | – | – |
| Shelley gauge | 71.2 | 6 June 2:00 | – | 6 June 1:44 | −16 | – | – |

- **The leading edge reaches the towns on the plain later than recorded.** At Rexburg it is 39 minutes later than the record of the Bureau of
  Reclamation and 89 minutes later than the estimate of the USGS.
- **The main reason is the outflow assumed for the first hour.** The one-dimensional computation with the same curve is also late, by 40 to 100
  minutes at Sugar City and by 60 to 120 minutes at Rexburg (compared with the USGS estimates). In `qstep`, which uses the reservoir record as it is,
  the difference from the record of the Bureau shrinks to 8 to 11 minutes.
- **Below the Henrys Fork the arrival agrees within 46 minutes, except at Roberts.** This is small compared with the 14 hours that the flood took from
  the dam to Shelley. After the arrival, however, the discharge rises too fast: at Shelley it is 500 m³/s above its value at midnight at 6:22 in the
  record and at 2:57 in the computation.
- **The flood reaches the town of Roberts 2 hours late.** In the computation the river, 2 km away from the town, begins to rise shortly after 21:00,
  and the water reaches the town at 22:56. The report does not say whether its time refers to the town or to the river.

### Maximum water level

![Difference of the maximum level](figs/marks.svg)

**Figure 4:** Difference of the maximum level (computed minus mark). Each blue dot is one mark. An orange × is a mark that the water did not reach in the
computation. The grey band is ±0.5 m.

Table 6 Difference of the maximum level (computed minus mark). Marks that the water did not reach are left out of the differences but counted in the
total of the percentages.

| Reach | Marks | Not reached | Median difference (m) | Mean absolute difference (m) | Within 0.5 m | Within 1 m |
|---|---|---|---|---|---|---|
| Dam to Menan Buttes | 75 | 1 | +0.58 | 0.68 | 44 % | 80 % |
| Menan Buttes to county line | 43 | 0 | +0.51 | 0.58 | 49 % | 88 % |
| County line to Shelley | 61 | 0 | +2.15 | 1.97 | 3 % | 15 % |
| All | 179 | 1 | +0.77 | 1.10 | 31 % | 60 % |

- **Upstream of the Menan Buttes the median difference is +0.6 m, and 80 % of the marks are within 1 m.** The difference is small around Rexburg
  (median 0.1 m) and large around Sugar City and near the gauging station on the Henrys Fork (0.8 to 0.9 m).
- **Below the county line the computed level is 2.2 m too high (median).** The main reason is that too much water arrives there. When the levels are
  compared at the times when the computed discharge equals the recorded peak, the difference shrinks from 1.5 to 0.7 m upstream of Idaho Falls, from
  2.4 to 1.0 m in the city and below it, and from 1.6 to −0.2 m near Shelley. The rest probably comes from the way the river is represented, such as
  the length of the weirs ([limits](#what-this-model-cannot-represent-and-the-limits-of-accuracy)).
- **The depth in the towns is smaller than the report says.** The computed maximum depth (mean of 5 points) is 2.0 m at Sugar City (the report speaks
  of a wall of water about 4.6 m high), 1.4 m at Rexburg (1.8–2.4 m) and 1.2 m at Roberts (1.5–1.8 m). Along the road north of Teton (mean of 3
  points) it is 4.0 m, close to the "as much as 4.6 m" of the report. The report does not say where and how these depths were measured.

### Flooded area and depth

![Depth](figs/depth.webp)

**Figure 5:** Computed depth over time. The black line is the flooded area on the flood maps.

![Flooded area](figs/extent.webp)

**Figure 6:** Flooded area. Left: `base`. Right: `mean`, without the crests of embankments and levees.

Table 7 Flooded area (km²), without the channel cells. "Covered" is the part of the mapped area that is also flooded in the computation. "Agreement" is the
area flooded in both divided by the area flooded in either (1 is a perfect match).

| Reach | Mapped | Computed | Both | Computed only | Mapped only | Covered | Agreement |
|---|---|---|---|---|---|---|---|
| Dam to Menan Buttes | 212 | 253 | 210 | 43 | 2 | 0.99 | 0.82 |
| Menan Buttes to county line | 105 | 173 | 102 | 71 | 3 | 0.97 | 0.58 |
| County line to Shelley | 8 | 36 | 7 | 29 | 0 | 0.97 | 0.20 |
| All | 325 | 462 | 320 | 142 | 5 | 0.98 | 0.68 |

- **Upstream of the Menan Buttes the area agrees well.** 99 % of the mapped area is covered, and the agreement is 0.82.
- **Farther downstream the water spreads too far.** Of the 142 km² flooded only in the computation, 39 km² are low ground north-west of Roberts. The
  ground at its entrance is at 1456.8 m, almost the same as the marks around it (1456.1–1456.8 m). A computed level only 0.3–0.7 m higher is enough
  for the water to enter and to collect over a wide area. 29 km² below the county line are places where the river spills over because its level is too
  high.
- **Area over time**: according to the report, more than 92 square miles (238 km²) were flooded about 6 hours after the breach (about 18:00), and
  about 128 square miles (332 km²) by about 18:00 on the next day. In the computation these areas are 248 km² and 460 km².

### Discharge

Table 8 Peak discharge.

| Place | Record (m³/s) | Time | Computed (m³/s) | Time | Computed ÷ record |
|---|---|---|---|---|---|
| Teton Canyon | 65,100 | 12:30 to 13:30 | 50,800 | 13:57 | 0.78 |
| Teton | 30,000 | 13:00 to 14:00 | 44,800 | 14:36 | 1.49 |
| Menan Buttes | – | – | 8,700 | 20:31 | – |
| Snake River above Idaho Falls | 2,560 | 6 June 18:00 | 3,920 | 6 June 7:56 | 1.53 |
| Idaho Falls | – | – | 3,830 | 6 June 10:24 | – |
| Shelley gauge | 1,910 | 6 June 23:00 | 3,790 | 6 June 11:52 | 1.99 |

![Discharge at Shelley](figs/shelley.svg)

**Figure 7:** Discharge at the Shelley gauging station. Black dots: record. Blue: `base`. Green: `infil`, with infiltration into the soil.
Orange: `hold`, with an assumed 0.3 m of water kept on the land.

- **The peak discharge at Teton is 1.5 times the record.** The one-dimensional computation of the Corps of Engineers with the same curve gave 1.7 to
  1.8 times. In `qstep`, with the reservoir record as it is, it is 1.08 times. The mean velocity at the peak is 2.98 m/s, against 2.96 m/s in the
  report.
- **At the two places downstream the peak discharge is 1.5 and 2.0 times the record and comes 10 to 11 hours early.** The water that collected on the
  plain returns to the river faster in the computation than it did. From the early morning of 7 June, on the other hand, the computed discharge is the
  smaller one (at Shelley 575 m³/s at 0:00 on 8 June, against 917 m³/s in the record). At 0:00 on 7 June the flood water that had not yet passed
  Shelley was 217 million m³ according to the records, 70 % of the water from the dam. In the computation only 128 million m³ (40 %) are left. Both
  values assume that the rivers kept their flow of 331 m³/s from before the flood.
- **The report names the reasons why water stayed on the plain.** Much of the farmland was bordered by irrigation ditches and small dikes, and shallow
  water collected over wide areas, which reduced the peak discharge and the volume downstream. Part of this water drained slowly back to the rivers,
  and part was lost to infiltration and evapotranspiration. The base case contains none of these. [Effect of the settings](#effect-of-the-settings)
  estimates how large they are.

### Computations with other models

This flood has also been computed with other models. How well they agree with the records differs greatly between models and settings.

- **Four one-dimensional models (Land 1980)**: the USGS computed the first 15 km below the dam. The peak discharge at Teton was 0.42 to 1.3 times the
  record.
- **Two two-dimensional models (Spero et al. 2022)**: GeoClaw and HEC-RAS were run to 54 km below the dam with a uniform roughness of 0.06. The flood
  reached Rexburg at 14:30 and 16:25, and the flooded areas were 313 km² and 451 km² (records: 14:30 and 337 km²).

## Effect of the settings

Results with one setting changed at a time.

Table 9 Difference of the arrival times (computed minus recorded, minutes). Sugar City and Rexburg are compared with the record of the Bureau of
Reclamation, the other places with that of the USGS.

| Case | Teton | Sugar City | Rexburg | Henrys Fork | Menan bridge | Roberts | Idaho Falls | Shelley |
|---|---|---|---|---|---|---|---|---|
| `base` | +43 | +45 | +39 | +46 | −7 | +116 | −20 | −16 |
| `fine` | +41 | +48 | +44 | +56 | +10 | +140 | +88 | +100 |
| `mean` | +43 | +45 | +33 | +42 | −9 | +108 | −20 | −12 |
| `n075` | +35 | +30 | +21 | +14 | −56 | +7 | −156 | −160 |
| `n125` | +51 | +57 | +56 | +79 | +44 | +224 | +116 | +124 |
| `qstep` | +17 | +8 | +11 | +28 | −13 | +124 | −16 | −12 |
| `qpeak` | +26 | +7 | −8 | −3 | −63 | +46 | −88 | −84 |
| `infil` | +43 | +45 | +39 | +47 | −5 | +128 | −12 | −8 |
| `hold` | +45 | +53 | +51 | +68 | +34 | +276 | +108 | +104 |
| `front` | +43 | +45 | +39 | +46 | −7 | +116 | −20 | −16 |

Table 10 Discharge, maximum level and flooded area. The level differences are medians of computed minus mark. Upstream is the reach from the dam to the
Menan Buttes, downstream the reach from the county line to Shelley.

| Case | Peak discharge at Teton (m³/s) | Level difference upstream (m) | Level difference downstream (m) | Marks within 1 m | Flooded area (km²) | Agreement of the area | Peak discharge at Shelley (m³/s) | Its time |
|---|---|---|---|---|---|---|---|---|
| `base` | 44,800 | +0.58 | +2.15 | 60 % | 462 | 0.68 | 3,790 | 6 June 11:52 |
| `fine` | 45,400 | +0.47 | +1.99 | 65 % | 446 | 0.72 | 3,820 | 6 June 12:32 |
| `mean` | 45,100 | +0.48 | +1.79 | 65 % | 467 | 0.68 | 3,320 | 6 June 12:04 |
| `n075` | 46,200 | +0.30 | +2.25 | 62 % | 454 | 0.69 | 4,730 | 6 June 7:20 |
| `n125` | 43,500 | +0.78 | +2.26 | 56 % | 468 | 0.68 | 3,180 | 6 June 16:16 |
| `qstep` | 32,300 | +0.19 | +2.08 | 63 % | 444 | 0.71 | 3,670 | 6 June 12:00 |
| `qpeak` | 53,000 | +0.79 | +2.10 | 54 % | 468 | 0.68 | 3,700 | 6 June 10:44 |
| `infil` | 44,800 | +0.52 | +1.79 | 64 % | 443 | 0.71 | 3,250 | 6 June 12:20 |
| `hold` | 43,200 | +0.32 | +0.73 | 78 % | 383 | 0.79 | 2,310 | 6 June 17:24 |
| `front` | 44,800 | +0.58 | +2.15 | 60 % | 462 | 0.68 | 3,800 | 6 June 12:00 |
| Record | 30,000 | – | – | – | 325 | – | 1,910 | 6 June 23:00 |

- **Grid**: on the 100 m grid (`fine`) the results upstream hardly change, and the leading edge downstream becomes slower.
  - The arrival times down to the Menan bridge change by at most 17 minutes and the peak discharges at the six sections by at most 3.4 %. The
    maximum levels upstream are 0.1 m lower and the flooded area is 4 % smaller, both slightly closer to the records.
  - In the river below, the leading edge reaches Idaho Falls 108 minutes and Shelley 116 minutes later. This comes from the arrangement of the
    channel cells. On the 100 m grid the river is wider than a cell, and two channel cells lie side by side. In ENCflow such cells count more water
    surface than the river has: 199 m for a river 140 m wide on average between Roberts and Shelley (138 m on the 200 m grid). A wider surface needs
    more water to rise, and the leading edge becomes slower.
  - In a trial with a straight river, too, the leading edge ran at 0.7 to 0.8 times the correct speed when the cells lay side by side ([river
    channels](../../../docs/en/users_guide/channel.md#limits-on-coarse-grids)). The base case therefore uses the 200 m grid, on which one row of
    cells represents the river.
- **Crests of embankments and levees**: without them (`mean`) the arrival times change by at most 8 minutes and the levels upstream by 0.1 m. The peak
  discharge at Shelley is closer to the record without the crests, 1.7 times. This is, however, the result of another error. In `mean`, about three
  times as much water (64 million m³ at 0:00 on 7 June) collects on the low ground north-west of Roberts, and that much less arrives downstream. On
  the flood maps this ground is not flooded.
- **Roughness**: with 0.75 times the roughness the flood reaches the towns down to Rexburg 8 to 18 minutes earlier, and Idaho Falls and Shelley about
  2 hours 20 minutes earlier. The peak discharge at Shelley rises to 2.5 times the record. With 1.25 times, the towns down to Rexburg are reached 8 to
  17 minutes later, and Idaho Falls and Shelley about 2 hours 20 minutes later; the peak at Shelley falls to 1.7 times the record. The maximum levels
  upstream are 0.3 m lower with 0.75 times and 0.2 m higher with 1.25 times. Neither factor brings the arrival times, the peak discharge and the
  levels all closer to the records.
- **Outflow from the dam**: in `qstep`, with the reservoir record as it is, the difference from the record of the Bureau of Reclamation shrinks to 8
  minutes at Sugar City and 11 minutes at Rexburg, and the peak discharge at Teton is 1.08 times the record. In `qpeak`, made to match the recorded
  peak in the canyon, the two towns are also reached within 8 minutes of the record, but the peak discharge at Teton rises to 1.8 times the record and
  the Menan bridge is reached 63 minutes early. None of the three curves agrees with both the peak in the canyon and the peak at Teton. The peak
  discharge at Shelley is 1.9 to 2.0 times the record with every curve.
- **Infiltration**: 64 million m³ infiltrate into the soil by the morning of 7 June. This is about the volume lost on the way, 62 million m³,
  according to the figures of the report (of the 240,000 acre-feet from the dam, 190,000 had passed Shelley by 10 June). Even so, the peak discharge
  at Shelley is 1.7 times the record and about 11 hours early.
- **Water held on the plain**: in `hold`, with an assumed 0.3 m of water kept on the land, most of the disagreement downstream disappears. No record
  supports the 0.3 m, however, so it is not part of the base case.
  - The peak discharge at Shelley falls from 2.0 to 1.2 times the record (still 5.6 hours early), the level difference below the county line from 2.2
    to 0.7 m, and the area flooded only in the computation from 142 to 70 km². The water that had not yet passed Shelley at 0:00 on 7 June is 214
    million m³, almost the same as in the records (217 million m³). The reason named in the report is thus large enough to explain the disagreement.
  - The assumption stands for everything that keeps water on the plain. Besides the small dikes, this could be water behind levees that did not fail,
    or the resistance to shallow flow; the computation cannot tell them apart.
  - The leading edge becomes too slow, because water is removed wherever it advances (later than recorded by 4 hours 36 minutes at Roberts, 1 hour 48
    minutes at Idaho Falls and 1 hour 44 minutes at Shelley). After the arrival the discharge rises much as in the record (at Shelley it is 500 m³/s
    above its value at midnight at 6:15; 6:22 in the record).
  - The removed water does not return to the rivers, so from the early morning of 7 June the discharge is smaller than recorded, as in `base`.
- **Setting for the front**: `f_front_velocity = 1` does not change the results. The arrival times are the same at all 10 places (records every 1 to 4
  minutes), and the peak discharges differ by at most 0.05 % (3,790 and 3,800 in Table 10 differ by rounding).

## What this model cannot represent, and the limits of accuracy

- **Outflow from the dam**: the growth of the breach is not computed. The outflow is a curve derived from six readings of the reservoir level, and its
  details between the readings are estimates. The arrival in the towns depends strongly on the shape of this curve ([Effect of the
  settings](#effect-of-the-settings)).
- **The elevations were surveyed after the flood**: airborne laser scanning of about 2018–2019. The embankment of US Highway 20 was removed, but other
  new roads, levees and water held back by later dams remain.
- **River bed**: it is not visible in the elevation data and is assumed to be 1.4 m below the water surface. Downstream of Roberts it consists of
  straight lines between surveyed cross-sections 5–11 km apart, with only the weirs on the 1976 maps kept. From the Menan bridge to below Roberts the
  computed river level before the flood is 1.3 to 2.3 m above the water surface in the elevation data (means over 5 km), and just upstream of the
  falls at Idaho Falls it is about 1.4 m above. Whether the river carried less water on the day of the survey or the assumed bed is too high is not
  known.
- **Length of the weirs**: a weir is as long as the river is wide. The dam about 2.5 km downstream of the falls at Idaho Falls crosses the river
  obliquely over about 390 m, three times the width of the river. At such places the level upstream comes out higher than in reality at the same
  discharge. At the falls the pool and the low channel beside it are merged into one river, so the levels near the falls cannot be compared.
- **How embankments are represented**: an embankment or levee some 10–30 m wide becomes as wide as a 200 m cell, which leaves less room for water at
  its foot. Raising the ground of a whole cell to the crest has also been criticized in the literature ([Overflow and
  drops](../../../docs/en/users_guide/overflow.md) §2.1). The difference from the terrain with mean elevations only is given in [Effect of the
  settings](#effect-of-the-settings).
- **Grid**: the floor of the canyon is only 1 to 2 cells wide on the 200 m grid. The 100 m grid was tried as well, but no finer one. On the 100 m grid
  the water surface of the river is counted too wide, and the leading edge downstream is late ([Effect of the settings](#effect-of-the-settings)).
- **The levees do not fail**: at the confluence they were in fact overtopped over several kilometres and broke. In the computation they keep the
  height of today's crests.
- **Water only**: erosion of the canyon, flow with sediment and debris, and the resistance and destruction of buildings are not computed.
- **Infiltration and evaporation**: not computed in the base case. The report says that part of the water ponded on the fields was lost to
  infiltration and evapotranspiration. The case `infil` estimates the effect of infiltration.
- **Small dikes**: according to the report, much of the farmland was bordered by ditches and small dikes. They ponded water over wide areas and
  reduced the peak discharge and the volume of water downstream. Cells of 200 m cannot represent dikes of this size. The case `hold` estimates the
  effect of the water that stayed.
- **City of Idaho Falls**: in 1976 the levees were raised with sandbags and protected the city. The computation has no sandbags, and the terrain of
  the city is that of today.
- **Roughness**: interpolated from one value per cross-section. Differences between towns, fields and rivers are not represented.
- **Constant river flow**: the flow before the flood is kept throughout the computation. In fact Palisades Dam upstream reduced its release from 396
  to 258 m³/s at 13:00 on 5 June.
- **Only one flood is compared**, a large and fast flood from a dam failure. The same accuracy cannot be assumed for floods caused by rain.

## Source of the data and terms of use

| File | Contents | Source |
|---|---|---|
| `data_usgs/arrival.csv` | Arrival of the leading edge | Table 1 of Ray et al. (1978). Column `hour_usbr`: Table 2 of Graham (2008) |
| `data_usgs/peak.csv`, `shelley.csv` | Peak discharges, discharge at Shelley | Tables 6 and 3 of Ray et al. (1978) |
| `data_usgs/reservoir.csv` | Reservoir level and volume of water that left | Table 7 of Ray et al. (1978) |
| `data_usgs/roughness.csv` | Roughness at 25 cross-sections | Table 9 of Ray et al. (1978). Positions of the sections read from Plate 2 |
| `data_usgs/marks.csv` | 180 high-water marks | Read from the flood maps HA-565 to HA-576 |
| `data_usgs/extent_100m.txt.gz` | Flooded area (share of each 100 m cell) | Read from the same maps |
| `data_hec/outflow.csv` | Outflow from the dam | Read from Plate 6 in Appendix A of Gundlach and Thomas (1977) |
| `data_hec/arrival.csv`, `peak.csv` | Arrival times and peak discharges of a one-dimensional computation | Tables 4 and 5 of the same report |
| `terrain/` | Elevations, crests, computed area, rivers | Written by `fetch_terrain.py` from the USGS 3D Elevation Program and National Hydrography Dataset. Positions of the weirs from the topographic base of the flood maps HA-573 to HA-575 |

- **Terms of use**: the reports, flood maps, elevations and river network were all made by agencies of the US federal government and are in the public
  domain. Only numbers, and values read from the figures and maps, are included here.
- **Reading errors**: about 30 m for the positions of the marks, and about 1 % of the largest value for the outflow curve. The flooded area read from the
  maps is about 6 % larger than the area given in the report.
- **Soil map**: consulted at 79 points inside the mapped flood to choose the value of the case `infil`. It is not included in the example.
- **Mark not used**: one mark (No. 161) is printed 20 ft (6 m) lower than a mark 174 m away. It was taken as a misprint and left out of the comparison.
- **Vertical datum**: the elevations of the report refer to NGVD29 and the elevation data to NAVD88. 1.08 m was added to the values of the report. The
  conversion is 1.06–1.10 m at five places (NCAT, the conversion tool of the US National Oceanic and Atmospheric Administration).

## References

- Graham, W. J. (2008): *The Teton Dam Failure – An Effective Warning and Evacuation*. U.S. Bureau of Reclamation, Denver.
  [PDF](https://damfailures.org/sites/default/files/wp-pdf/075_The-Teton-Dam-Failure1.pdf)
- Gundlach, D. L. and Thomas, W. A. (1977): *Guidelines for Calculating and Routing a Dam-Break Flood*. Research Document No. 5,
  Hydrologic Engineering Center, U.S. Army Corps of Engineers.
  [PDF](https://www.hec.usace.army.mil/publications/ResearchDocuments/RD-5.pdf)
- Land, L. F. (1980): *Evaluation of selected dam-break flood-wave models by using field data*. U.S. Geological Survey Water-Resources
  Investigations Report 80-44. [PDF](https://pubs.usgs.gov/wri/1980/0044/report.pdf)
- Ray, H. A., Kjelstrom, L. C., Crosthwaite, E. G. and Low, W. H. (1978): *The flood in southeastern Idaho from the Teton Dam failure of
  June 5, 1976*. U.S. Geological Survey Open-File Report 77-765.
  [doi:10.3133/ofr77765](https://doi.org/10.3133/ofr77765)
- Soil Survey Staff, Natural Resources Conservation Service, U.S. Department of Agriculture: *Soil Survey Geographic (SSURGO) Database*.
  <https://sdmdataaccess.sc.egov.usda.gov> (consulted in December 2026)
- Spero, H. R., Calhoun, D. and Schubert, M. (2022): *Simulating the 1976 Teton Dam Failure using GeoClaw and HEC-RAS and comparing with Historical
  Observations*. [arXiv:2206.00766](https://arxiv.org/abs/2206.00766)
- The 12 flood maps (1976): *Teton Dam flood of June 1976, … quadrangle, Idaho*. U.S. Geological Survey Hydrologic Investigations Atlas.
  - [HA-565](https://doi.org/10.3133/ha565) Newdale: Ray, H. A., Matthai, H. F. and Thomas, C. A.
  - [HA-566](https://doi.org/10.3133/ha566) St. Anthony: Thomas, C. A., Ray, H. A. and Matthai, H. F.
  - [HA-567](https://doi.org/10.3133/ha567) Parker: Thomas, C. A. and Ray, H. A.
  - [HA-568](https://doi.org/10.3133/ha568) Moody: Harenberg, W. A. and Bigelow, B. B.
  - [HA-569](https://doi.org/10.3133/ha569) Rexburg: Harenberg, W. A. and Bigelow, B. B.
  - [HA-570](https://doi.org/10.3133/ha570) Menan Buttes: Thomas, C. A., Ray, H. A. and Harenberg, W. A.
  - [HA-571](https://doi.org/10.3133/ha571) Deer Parks: Ray, H. A., Bennett, C. M. and Records, A. W.
  - [HA-572](https://doi.org/10.3133/ha572) Rigby: Ray, H. A. and Bigelow, B. B.
  - [HA-573](https://doi.org/10.3133/ha573) Lewisville: Ray, H. A. and Bigelow, B. B.
  - [HA-574](https://doi.org/10.3133/ha574) Idaho Falls North: Ray, H. A. and Matthai, H. F.
  - [HA-575](https://doi.org/10.3133/ha575) Idaho Falls South: Ray, H. A. and Matthai, H. F.
  - [HA-576](https://doi.org/10.3133/ha576) Woodville: Matthai, H. F. and Ray, H. A.

## Related documents

- [Overflow and free overfall](../../../docs/en/users_guide/overflow.md) (flow over embankments one cell wide, and where to use `f_overfall`)
- [Channels](../../../docs/en/users_guide/channel.md) (channel cells and the width of rivers)
- [Boundary conditions](../../../docs/en/users_guide/boundary.md) (internal sources for a given discharge, free outflow at an edge)
- [Suspend and restart](../../../docs/en/users_guide/restart.md) (saving the state after the spin-up and starting the next stage from it)
- [The lag of a flood front advancing over dry ground](../../../docs/en/users_guide/front_lag.md) (when the front lags, and `f_front_velocity`)
- [Validation](../../../docs/en/validation.md) (what the other examples and verification cases are compared with, and how well they agree)
- [Example dambreak_bend](../../dambreak_bend/en/README.md) and [example toce_urban](../../toce_urban/en/README.md) (dam-break flow and a flood in a
  town, compared with laboratory experiments)
- [Example levee_breach](../../levee_breach/en/README.md) and [example breach_flume](../../breach_flume/en/README.md) (failure of levees)
- [List of the examples](../../README.en.md)
