# detention_infiltration — storage shifts time, infiltration reduces volume (detention ponds and infiltration facilities of development sites)

English mirror of [examples/detention_infiltration/README.md](../README.md)

When forest is turned into housing land, rain no longer soaks into the ground, flows out quickly, and the peak of the
stream grows. This is offset by detention ponds of each development site (they store storm water and release it,
throttled so as not to exceed the pre-development peak) and by stormwater infiltration facilities (they let storm water
soak into the ground). In a small catchment (6 km × 2 km), four sites (72 ha each) on the slopes near the outlet are
developed, and this example

1. compares how the discharge from the sites and at the catchment outlet changes with detention ponds of each site
   (sized by the criterion and the storage calculation used in practice), infiltration facilities of the same volume,
   and one regional pond at the outlet, for storms of different size, and
2. compares how the infiltration facilities work in ground with a deep and a shallow water table, under long storms
   (with the burst in the middle and at the end).

The values are schematic, chosen to make the phenomena easy to see; this is not a reproduction of a particular
catchment. The infiltration facilities are represented by raising the cell-averaged infiltration capacity; the shape
of the facilities and the storage in their voids are not represented (see "What this model cannot represent" below).

**Key results** (numbers in "Results" below)

- In the design storm they are sized for, the detention ponds of each site keep the peak of the sites at 1.02 times and
  the peak at the catchment outlet at 1.01 times that before development (38.1 → 38.6 m³/s; 60.8 without measures).
  They do not reduce the volume of runoff.
- In the small storm, the same ponds do not throttle the flow (the peak of the sites is 20 times and that at the outlet
  2.5 times that before development), and in the extreme storm they fill up and overflow their crests, so around the
  peak the water flowing in flows out as it is. The single regional pond at the outlet also passes 4 times the
  pre-development peak in the small storm. A criterion with sizes set by one storm is not met in storms of other
  sizes.
- In the supplement with fields before development, the delayed releases overlap the flow from upstream even though
  the ponds meet the criterion of the sites, and the outlet peak exceeds that before development by 7 % (the timing
  problem of McCuen (1979)).
- Infiltration facilities of the same volume reduce the volume of runoff in every storm (in the design storm from 0.451
  to 0.313 million m³; 0.268 million m³ before development). They bring the outlet peak close to that before
  development in the small storm and below it in the extreme storm, but in the design storm, whose intensity exceeds
  the infiltration capacity, the peak of the sites is 2.5 times that before development and the criterion is not met.
- With a shallow water table, the soil fills up partway through a long storm (from around 16 hours in the long storm
  with the burst in the middle), and the infiltration facilities can no longer take in water. If the burst comes
  before that, the facilities reduce the peak (46.3 → 31.0 m³/s), but if it comes after the soil has filled up, they
  do not (87.9 without measures, 89.4 m³/s with the facilities).
- Development increases the outlet peak more for smaller storms (5.9 times in the small storm, 1.6 in the design storm
  and 1.02 in the extreme storm). That it hardly increases in the extreme storm is due to the schematic setting with a
  constant infiltration capacity of the forest.

**Contents**

- [What happens at real development sites and catchments](#what-happens-at-real-development-sites-and-catchments)
- [Mechanisms needed](#mechanisms-needed)
- [Geometry and settings](#geometry-and-settings)
- [How to run](#how-to-run)
- [Results](#results)
- [What this model cannot represent (differences from the real phenomena)](#what-this-model-cannot-represent-differences-from-the-real-phenomena)
- [Related documents](#related-documents)

## What happens at real development sites and catchments

- **Criterion of detention for each development site**: under the Specified Urban River Inundation Countermeasures Act,
  works that impede the infiltration of storm water on 1,000 m² or more (down to 500 m² by ordinance) of land other than
  housing land need permission, and countermeasure works are required that keep the maximum storm runoff after the works
  at or below the maximum before them, by storage or infiltration (MLIT). The criterion is judged for each site, by the
  peak at that site.
- **The timing problem of detention ponds**: McCuen (1979) pointed out that detention ponds match the volume (capacity)
  of runoff but do not restore its timing, so they can have adverse effects on the flows downstream. Emerson et al.
  (2005) evaluated the system of detention basins in the Valley Creek watershed, Pennsylvania, with observed rainfall and
  HEC-HMS, and showed that the reduction of the watershed-wide peak was only about 0.3 %, and that the basins can even
  increase the peak.
- **Infiltration facilities and the water table**: infiltration facilities return storm water to the ground and reduce
  the volume of runoff. On the other hand, the infiltrated water raises the water table locally (a groundwater mound),
  so less water can infiltrate where the water table is high. For example, the guide of Saitama Prefecture (2025) places the
  bottom of an infiltration facility at least 50 cm above the water table (a standard based on the technical guideline
  of stormwater infiltration facilities). The MLIT guide (2010) lists, as a problem for their spread, that the
  infiltration capacity changes with clogging and the geological conditions and that the effect is hard to evaluate
  quantitatively.
- **Effect of development and the size of the storm**: Hollis (1975) synthesized published observations and showed that
  the relative increase of flood flows by urbanization is largest for small floods and smaller for large floods of long
  recurrence intervals (floods with a recurrence interval of a year or more are hardly affected by paving 5 % of the
  catchment, while the 100-year flood may be doubled by paving 30 %).

## Mechanisms needed

| Real phenomenon | Representation in ENCflow | Settings |
|---|---|---|
| Rain and infiltration into the ground | Rain uniform over the catchment. Constant Green-Ampt infiltration capacity (ψ_f = 0) given by a map by land use (forest 20 mm/h, fields 10 mm/h, urban 2 mm/h) | `fn_precip`, `fn_gw_ksv` |
| Flow on the slopes and in the stream | Shallow water flow (rain placed directly on the grid). The stream is a channel with a subgrid width (3–10 m) | `fn_rw`, `fn_width` |
| Movement of water in the soil | Lateral groundwater flow (one unconfined layer). When the water table reaches the ground surface, infiltration stops and the excess seeps out | `f_gwlateral = 1`, `sd0`, `gw_sat0` |
| Detention ponds of each development site | A bucket of dams and lakes (mode 3 with an orifice) whose capture row is the lowest row of the site. It releases beside the stream, and the excess over the crest passes as it is | `&list_struct_dam` (`dam_in_cell`, `dam_ori_*`, `dam_hv`) |
| Infiltration facilities | Raising the infiltration capacity of urban cells (cell average; the shape of the facilities and the storage in their voids are not represented) | `fn_gw_ksv` |
| Regional pond at the outlet | A bucket whose capture row is a whole column of the outlet reach | `&list_struct_dam` |

## Geometry and settings

![Land use and rain](figs/setup.png)

The settings drawn only from the inputs written by make_inputs.py (not results). (a) Land use before development
(green = forest, yellow = fields, blue = stream). (b) After development. The four gray areas are the development sites
(northwest NW, northeast NE, southwest SW, southeast SE); the orange lines are the capture rows of the detention ponds,
and the yellow line is the capture row of the regional pond at the outlet. (c) Rain.

| Item | Value | Source / basis |
|---|---|---|
| Grid | Δx = 50 m, 120 columns × 41 rows (6 km × 2 km) | Assumed |
| Terrain | A valley falling east (valley-floor slope 1/200) with 4 % slopes on both sides. The stream is the center row of the valley (incised 1.5 m). The east edge is a free outflow | Assumed |
| Land use | Upstream (x < 4 km) forest. The development sites are four areas on both slopes at x = 4.0–5.8 km (18 × 16 cells = 72 ha each). At x ≥ 4 km, the 100 m along the stream and the outlet reach (x ≥ 5.8 km) are fields, and the 100 m at the edges of the valley is forest. Dividers 1 m high between the sites | Assumed |
| Roughness and infiltration capacity | Forest 0.3 and 20 mm/h, fields 0.1 and 10 mm/h, urban 0.03 and 2 mm/h (80 % impervious), stream 0.035 | Assumed |
| Ground | Specific yield 0.2, lateral hydraulic conductivity 360 mm/h (default). Deep water table: soil 5 m, initial water table 4 m below the surface. Shallow: soil 2 m, 0.8 m | Assumed |
| Rain | From 0.5 hours. The small, design and extreme storms are 3-hour triangles (peaks of 30, 60 and 120 mm/h). The long storm is 8 mm/h for 24 hours with a 3-hour triangle of 40 mm/h peak added (252 mm). The triangle is at 11–14 hours (`long`) or at 20–23 hours (`late`; the burst comes at the end) | Assumed |
| Detention ponds | For each site, an orifice (0.5 m high) that passes the site's pre-development peak discharge of the design storm at a depth of 2.0 m. The area is the size at which following the site's post-development runoff of the design storm gives a maximum depth of exactly 2.0 m (the storage calculation used in practice). Crest at 2.5 m | The idea of the criterion used in practice (no higher than the pre-development peak). The sizes are set by make_inputs.py |
| Infiltration facilities | The infiltration capacity of urban land is raised by the amount that infiltrates the capacity of the pond up to 2.0 m in the 3 hours of the design storm (the same volume) | Assumed (for comparing the same volume of measures) |
| Regional pond at the outlet | Captures the whole column at x = 5.8–5.85 km. Sized in the same way with the pre-development peak of the design storm just upstream of the pond (x = 5.8 km) | Assumed |
| Time step | 2 s. 12 hours are computed for the 3-hour storms and 36 hours for the long storms (two kinds) | Stability of the shallow water flow |

There are 29 cases. They are named `<ground>_<storm>_<measure>` (ground `d` = deep water table, `s` = shallow; storm
`small`, `design`, `extreme`, `long` and `late`; measure `pre` = before development, `dev` = after development (no
measure), `pond` = detention ponds of each site, `infil` = infiltration facilities, `regional` = regional pond at the
outlet). The two supplementary cases `d_design_prefarm` and `d_design_pondfarm` are the pre-development state with
fields (roughness 0.1, infiltration capacity 10 mm/h; runoff faster than from forest) on the development sites, and
detention ponds sized with it (to check the condition under which the releases of the ponds overlap at the catchment
outlet).

| File | Contents |
|---|---|
| `make_inputs.py` | Writes the terrain, roughness and infiltration capacity by land use, the channel and the rain (`data/`), and the settings (`runs/param_<case>.txt`). With the argument `size`, it sets the size of the detention ponds and the infiltration capacity of the facilities from the pre- and post-development runs of the design storm (`data/sizing.txt`) |
| `run_cases.sh` | Runs the 15 pre- and post-development cases, sets the sizes, and runs the remaining 14 cases (called by make run) |
| `plot_results.py` | Figures and tables (with the argument `en`, the English versions into `en/figs/`) |

## How to run

```bash
cd examples/detention_infiltration
make                # links to the executables in bin/, inputs and the settings that do not need the sizes
make run            # the 29 runs (4 at a time, one thread each; 2–3 minutes for a 3-hour storm and 7–12 minutes for a long storm; finished cases are skipped)
make figs           # figures and tables
```

## Results

### Detention ponds of each site

![Outflow of a site and depth of its pond](figs/sites.png)

(a) Discharge from the NW site to the stream (design storm, deep water table). For the detention-pond case, the release
of the pond (including the excess over the crest); for the others, the discharge across a line along the center of the
lowest row of the site. (b) Depth of the NW pond.

Table 1 Sizes of the detention ponds and the infiltration facilities (from the pre- and post-development runs of the
design storm with the deep water table)

| Site | Pre-development peak m³/s | Post-development peak m³/s | Pond capacity m³ (m³/ha) | Orifice width m | Infiltration capacity added by the facilities mm/h |
|---|---:|---:|---:|---:|---:|
| NW | 2.79 | 10.41 | 39,691 (551) | 1.09 | 18.4 |
| NE | 2.77 | 11.10 | 43,255 (601) | 1.09 | 20.0 |
| SW | 2.79 | 10.41 | 39,691 (551) | 1.09 | 18.4 |
| SE | 2.77 | 11.10 | 43,255 (601) | 1.09 | 20.0 |
| Regional pond at the outlet | 37.03 | 58.67 | 154,106 | 14.49 | — |

The terrain is symmetric about the stream, so SW has the same sizes as NW, and SE as NE. The peaks for the regional
pond are those just upstream of the pond (x = 5.8 km).

Table 2 Peak discharge from the sites to the stream m³/s (mean of the four sites; in parentheses, the ratio to the
pre-development peak)

| Storm | Before development (forest) | Developed (no measure) | On-site detention ponds | Infiltration (same volume) |
|---|---:|---:|---:|---:|
| Small storm (peak 30 mm/h) | 0.09 (1.00) | 4.84 (56) | 1.73 (20) | 0.58 (6.69) |
| Design storm (peak 60 mm/h) | 2.78 (1.00) | 10.76 (3.87) | 2.82 (1.02) | 6.91 (2.48) |
| Extreme storm (peak 120 mm/h) | 14.00 (1.00) | 23.50 (1.68) | 24.06 (1.72) | 19.78 (1.41) |

Table 3 Maximum depth of the ponds m and the volume that passed over the crest 10³ m³ (mean of the four sites for the
on-site ponds)

| Storm | On-site detention ponds | Regional pond at the outlet |
|---|---:|---:|
| Small storm (peak 30 mm/h) | 0.77, 0.0 | 0.41, 0.0 |
| Design storm (peak 60 mm/h) | 2.06, 0.0 | 2.03, 0.0 |
| Extreme storm (peak 120 mm/h) | 2.50, 57.7 | 2.50, 762.2 |

- The ponds, with a capacity of 551–601 m³ per hectare of the site, throttle the post-development peak
  (10.4–11.1 m³/s) to the pre-development peak (2.8 m³/s). In the design storm, the peak release is 1.02 times the
  pre-development peak and the maximum depth is 2.05–2.07 m, nearly as designed.
- The design is slightly exceeded because the post-development runoff used for the sizing (the line along the center of
  the lowest row of the site) does not include the rain on the lower half of that row (1/32 of the site), and is 2–3 %
  less than the water the pond actually receives. A small error in the estimate of the runoff used for the sizing turns
  directly into an exceedance of the criterion.
- In the small storm (peak 30 mm/h), hardly any water flows out of the forest before development (0.09 m³/s). The
  orifice is sized to pass the pre-development peak of the design storm, so even at a depth of 0.77 m it passes
  1.73 m³/s, and the peak release is 20 times the pre-development peak.
- In the extreme storm (peak 120 mm/h), the ponds reach the crest at 2.2 hours, and 58,000 m³ per site passes over the
  crest. Around the peak, the water flowing in flows out as it is, so the peak release is the same as without measures
  (1.72 and 1.68 times; the pond side is slightly larger because the pond receives all the water of the lowest row,
  while the case without measures is measured by the line along the center of the row).
- Infiltration facilities of the same volume reduce the site's peak of the design storm from 10.76 to 6.91 m³/s, but
  this is 2.5 times the pre-development peak and does not meet the criterion. While the rain intensity (peak 60 mm/h)
  exceeds the infiltration capacity (20–22 mm/h on urban land), the water flows on the surface, and urban surfaces let
  water flow more easily than forest (roughness 0.03 against 0.3), so it flows out quickly.

### Catchment outlet

![Discharge at the catchment outlet](figs/outlet.png)

Discharge at the catchment outlet (x = 5.925 km) with the deep water table.

Table 4 Peak discharge at the catchment outlet m³/s (in parentheses, time h) and runoff volume 10³ m³ (deep water
table)

| Storm | Before development (forest) | Developed (no measure) | On-site detention ponds | Infiltration (same volume) | Regional pond at the outlet |
|---|---:|---:|---:|---:|---:|
| Small storm (peak 30 mm/h) | 4.0 (2.67), 23 | 23.7 (2.42), 126 | 10.1 (2.75), 129 | 5.4 (2.75), 27 | 17.0 (3.00), 127 |
| Design storm (peak 60 mm/h) | 38.1 (3.17), 268 | 60.8 (2.50), 451 | 38.6 (3.25), 451 | 45.9 (2.58), 313 | 37.5 (3.50), 453 |
| Extreme storm (peak 120 mm/h) | 182.0 (3.17), 1244 | 186.2 (2.92), 1456 | 182.2 (3.00), 1450 | 174.1 (2.92), 1298 | 185.4 (2.92), 1457 |

- Development increases the outlet peak by a factor of 5.9 in the small storm, 1.6 in the design storm and 1.02 in the
  extreme storm. That the effect of development is larger for smaller floods is the same tendency as in the synthesis
  of Hollis (1975). However, the peak hardly increases in the extreme storm because of the schematic setting with a
  constant infiltration capacity of the forest (20 mm/h): in the extreme storm, more than half of the rain flows out of
  the forest as well (the runoff volume up to 12 hours is 58 % of the rain on the catchment even before development).
  The effect is underestimated compared with the synthesis of Hollis (the 100-year flood roughly doubled by 30 %
  paving).
- The on-site detention ponds bring the outlet peak of the design storm back to that before development
  (60.8 → 38.6 m³/s; 38.1 before development). In the small storm, the peak is 2.5 times that before development
  (10.1 m³/s). In the extreme storm, the effect of the development itself is small (+2 %), and the case with the ponds
  is also about the same as before development (182.2 m³/s; the ponds of the sites are full and overflowing their
  crests). In no storm do they reduce the volume of runoff, and the release continues for a long time.
- Infiltration facilities reduce the volume of runoff in every storm (in the design storm from 0.451 to 0.313 million
  m³; 0.268 million m³ before development). In the small storm, they bring the outlet peak close to that before
  development (5.4 m³/s; 10.1 with the ponds), but the peak of the design storm is 45.9 m³/s, higher than with the
  ponds (38.6). In the extreme storm, the peak is lower than before development (174.1 against 182.0 m³/s). The water of
  the sites drains early, and by the time the peak from the upstream forest (127 m³/s at x = 3.95 km at 3.1 hours)
  reaches the outlet, the discharge from the sites to the stream is less than before development (38 against 45 m³/s
  for the four sites in total).
- The regional pond at the outlet lowers the peak of the design storm slightly below that before development
  (37.5 m³/s), but its orifice (14.5 m wide) is large, so in the small storm it passes 4 times the pre-development peak
  (17.0 m³/s). In the extreme storm, 0.76 million m³ passes over the crest, and the peak hardly falls
  (186.2 → 185.4 m³/s).

### Fields before development (supplement)

Table 5 Supplement: fields before development (design storm, deep water table). Peak at the catchment outlet m³/s
(time h) / peak of the sites m³/s (time h, mean of the four sites)

| Before development | Before development | Developed (no measure) | On-site detention ponds | Pond capacity (mean of the four sites) |
|---|---:|---:|---:|---:|
| Forest (main) | 38.1 (3.17) / 2.78 (3.00) | 60.8 (2.50) / 10.76 (2.17) | 38.6 (3.25) / 2.82 (3.42) | 41,473 m³ |
| Fields (supplement) | 55.1 (2.83) / 7.95 (2.42) | 60.8 (2.50) / 10.76 (2.17) | 59.0 (3.00) / 8.11 (2.71) | 14,289 m³ |

- With fields before development (runoff faster than from forest), the pre-development peak of the sites is
  7.95 m³/s (2.78 with forest), and the ponds sized with it are 14,289 m³ per site on average (198 m³ per hectare).
  The ponds nearly meet the criterion of the sites (8.11 m³/s, 1.02 times), but the outlet peak is 7 % higher than
  before development (55.1 → 59.0 m³/s).
- The ponds delay the peak of the sites from 2.42 to 2.71 hours, closer to the peak of the flow from the upstream forest
  (3.17 hours at x = 3.95 km). At the time of the outlet peak, the total discharge from the four sites increases from
  26.2 to 31.2 m³/s, and the discharge from upstream from 22.2 to 24.1 m³/s. This is the phenomenon pointed out by
  McCuen (1979): meeting the criterion at each site does not mean meeting it at the catchment outlet.
- In the main case with forest before development, the peak release of the ponds (3.42 hours) also comes near the
  outlet peak (3.17–3.25 hours), but the release is strongly throttled to the pre-development peak (2.8 m³/s), so the
  outlet peak stays only 1 % above that before development.

### Infiltration facilities in ground with a shallow water table

![Depth of the water table and infiltration facilities](figs/ground.png)

Discharge at the catchment outlet. (Left) long storm, deep water table; (middle) long storm, shallow water table;
(right) long storm with the burst at the end, shallow water table.

Table 6 Depth of the water table and infiltration facilities: peak discharge at the catchment outlet m³/s (in
parentheses, time h) and runoff volume 10³ m³

| Ground, storm | Before development (forest) | Developed (no measure) | Infiltration (same volume) | Infiltration − developed (peak, volume) |
|---|---:|---:|---:|---:|
| Deep water table, design storm (peak 60 mm/h) | 38.1 (3.17), 268 | 60.8 (2.50), 451 | 45.9 (2.58), 313 | −14.9, −138 |
| Deep water table, long storm (24 h, 252 mm) | 24.0 (13.75), 238 | 46.3 (13.00), 764 | 31.0 (13.17), 269 | −15.3, −495 |
| Shallow water table, design storm (peak 60 mm/h) | 38.1 (3.17), 268 | 60.8 (2.50), 451 | 45.9 (2.58), 313 | −14.9, −138 |
| Shallow water table, long storm (24 h, 252 mm) | 26.7 (24.50), 1128 | 46.3 (13.00), 1444 | 31.0 (13.17), 1132 | −15.3, −312 |
| Shallow water table, long storm with the burst at the end | 93.0 (22.83), 1129 | 87.9 (22.67), 1445 | 89.4 (22.67), 1132 | +1.5, −312 |

- In the design storm (3 hours), the results with the shallow and the deep water table are the same. The infiltrated
  water (several tens of millimeters) raises the water table, but it does not reach the ground surface even with the
  shallow water table.
- In the long storm, the soil with the shallow water table starts to fill up at around 16 hours (the water table
  reaches the ground surface), and even the forest before development lets the rain flow off as it is (the runoff
  volume at the outlet is 1.13 million m³, 4.7 times that with the deep water table). The burst (11–14 hours) comes
  before the soil fills up, so the infiltration facilities reduce the peak as much as with the deep water table
  (46.3 → 31.0 m³/s). Their reduction of the runoff volume is two thirds of that with the deep water table
  (−0.50 million → −0.31 million m³).
- After the soil fills up (18–25 hours in the figure), the infiltration facilities cannot take in water either; the
  discharge with the facilities is the same as before development and higher than after development without them
  (26.7 against 25.1 m³/s; the sites without the facilities have taken in less water by then, and their soil still has
  room).
- In the long storm with the burst at the end (20–23 hours), the forest and the sites with the infiltration facilities,
  which have taken in the rain of 8 mm/h until then (156 mm in 20 hours), fill up at the beginning of the burst and let
  the rain flow off as it is. The sites without the facilities have taken in less water by then because of the small
  infiltration capacity of urban land (2 mm/h), and their soil still has room. The outlet peak is therefore 93.0 before
  development, 89.4 with the infiltration facilities and 87.9 m³/s after development without measures: the
  facilities do not reduce the peak and are 1.5 m³/s higher than without measures. Whether infiltration facilities
  work where the water table is shallow depends on when the burst comes (whether the soil has filled up by then). That
  the peak after development is lower than before development is due to this schematic setting, in which the soil of
  urban land keeps room, and is not a result that can be generalized.

## What this model cannot represent (differences from the real phenomena)

- **Shape of the infiltration facilities and storage in their voids**: infiltration inlets, trenches and permeable
  pavement are represented as a cell-averaged infiltration capacity (constant capacity). The storage of water in the
  crushed stone of the facilities before it infiltrates, the path that collects roof water into the facilities, and
  the loss of capacity by clogging are not represented. Ponds (`fn_rscap`) absorb surface water until they are full,
  but they do not let it infiltrate.
- **Local mound beneath a facility**: the groundwater mound is represented by the cell-averaged (50 m) water table. The
  mound right beneath a small facility (on a scale smaller than a cell) is not represented (the mound is verified in
  [test/gwmound](../../../test/gwmound/en/README.md)).
- **Sewers**: rain on urban land flows on the ground surface (sewer pipes are not represented;
  [sewer_hybrid](../../sewer_hybrid/en/README.md)).
- **Shape of the ponds and their outlet works**: the ponds are buckets outside the grid; the flow on their water
  surface, clogging of the orifices and sedimentation are not represented.
- **Unsaturated zone**: infiltrated water enters the groundwater at that time (the time to move down through the soil
  is not represented).

## Related documents

- [docs/en/users_guide/structure.md](../../../docs/en/users_guide/structure.md) — dams and lakes (mode 3 with an orifice)
- [docs/en/users_guide/gwflow.md](../../../docs/en/users_guide/gwflow.md) — maps of the Green-Ampt infiltration capacity and the lateral flow
- [docs/en/users_guide/usecases.md](../../../docs/en/users_guide/usecases.md) — use cases (storage and infiltration facilities, green infrastructure)
- [docs/en/users_guide/runoff_guide.md](../../../docs/en/users_guide/runoff_guide.md) — primer on rainfall-runoff (land use and the paths of rain)
- [test/gwmound](../../../test/gwmound/en/README.md) — verification of the groundwater mound
- [examples/paddy_basin](../../paddy_basin/en/README.md) — peak cut of a catchment by paddy-field dams (storage in paddies)
- [examples/runoff_contrast](../../runoff_contrast/en/README.md) — the same catchment and the same rain with only the soil and the land use changed
- developer.md §162 (record of this example, in Japanese)

## References

- Hollis, G. E. (1975): The effect of urbanization on floods of different recurrence interval. *Water Resources Research*, 11(3), 431–435. doi:10.1029/WR011i003p00431 (bibliographic data and abstract checked)
- McCuen, R. H. (1979): Downstream effects of stormwater management basins. *Journal of the Hydraulics Division*, ASCE, 105(HY11), 1343–1356. doi:10.1061/JYCEAJ.0005300 (bibliographic data and abstract checked)
- Emerson, C. H., Welty, C. and Traver, R. G. (2005): Watershed-scale evaluation of a system of storm water detention basins. *Journal of Hydrologic Engineering*, 10(3), 237–242. doi:10.1061/(ASCE)1084-0699(2005)10:3(237) (bibliographic data and abstract checked)
- MLIT: Reference material on the permission for works that impede storm-water infiltration (Specified Urban River Inundation Countermeasures Act; in Japanese). https://www.mlit.go.jp/river/kasen/tokuteitoshikasen/amamizu_sankou.html (the area for permission and the idea of keeping the maximum runoff after the works at or below that before them checked)
- MLIT City and Regional Development Bureau, Sewerage Department and River Bureau, Flood Control Division (2010): Guide for promoting stormwater infiltration facilities (draft; in Japanese). https://www.mlit.go.jp/common/000113727.pdf (the purpose and that the variation of the infiltration capacity is a problem for their spread checked)
- Saitama Prefecture (2025): Guide to applications and notifications under the prefectural ordinance on installing facilities to control stormwater runoff (July 2025; in Japanese). https://www.pref.saitama.lg.jp/documents/119594/tebiki2.pdf (the standard of placing the bottom of an infiltration facility at least 50 cm above the water table checked)
