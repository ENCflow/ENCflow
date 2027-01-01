# runoff_contrast — the same rain on different land makes the river rise differently

English mirror of [examples/runoff_contrast/README.md](../README.md)

The same rain falls on the same catchment. Only the soil and the land use are changed. With five kinds of land — steep
forested mountains, mountains whose surface hardly lets water in, mountains with half of the slopes paved, mountains whose
rock also conducts water, and gentle hills — this example shows how differently the river rises.

When real rivers are compared, the rain and the size and shape of the catchments differ as well, so the effect of the land
alone cannot be singled out. A computation can change one thing only. These are the computations of section 4 of the primer
[How rain becomes runoff, and how models represent it](../../../docs/en/users_guide/runoff_guide.md). The terrain is the
mountain catchment in Chichibu (35 km²) of the example [source_area](../../source_area/en/README.md). The five lands are
schematic settings chosen for the explanation; they do not reproduce a particular catchment.

**Key results**

- **In short, heavy rain the height of the peak differs.** With 30 mm/h for 2 hours, the peak at the outlet, relative to the
  rain intensity, is 0.85 for the mountains that hardly let water in, 0.62 for the half-paved mountains, 0.55 for the
  forested mountains and 0.18 for the mountains of permeable rock.
- **In long, light rain the difference appears in the timing.** With 10 mm/h for 12 hours, the peaks of the mountains that
  hardly let water in, of the half-paved mountains and of the forested mountains all equal the rain intensity. The mountains
  with pavement reach half the peak a little over 1 hour earlier than the forested mountains.
- **The mountains of permeable rock yield almost no water until they are full.** The rock stores about 100 mm of the first
  storm before the river starts to rise. In return, two days after the start of the rain the runoff is about 10 times that of
  the other three steep mountains.
- **The gentle hills rise late and have a low peak.** With 1/10 of the slope the flow in the soil down along the slope
  (**lateral flow**) slows down to 1/10, and the flow over the ground and in the river to about 1/3. Relative to the rain
  intensity, the peak is 0.80 in the long, light rain and 0.14 in the short, heavy rain.
- **What it is compared with**: neither observations nor theory. The water balance (rain against the sum of runoff and
  remaining water) closes within 0.1 % of the rain.

**Contents**

- [Five lands and the paths of rain](#five-lands-and-the-paths-of-rain)
- [Settings](#settings)
- [How to run](#how-to-run)
- [Results: how the river rises](#results-how-the-river-rises)
- [Results: where the rainwater is](#results-where-the-rainwater-is)
- [Changing the settings](#changing-the-settings)
- [What this model does not represent, and the limits of accuracy](#what-this-model-does-not-represent-and-the-limits-of-accuracy)
- [Related documents](#related-documents)

## Five lands and the paths of rain

![Sections of the five lands](figs/lands.svg)

*The sections are sketches (heights exaggerated). Blue arrows are infiltrating rain and flow inside the soil or the rock,
orange arrows are flow over the ground, and purple lines are pavement.*

| Case | Land | Main path of the rain | Similar real land |
|---|---|---|---|
| `forest` | Steep forested mountains | All of it infiltrates and moves down through the soil to the valleys | Forested mountains of Japan |
| `bare` | Mountains whose surface hardly lets water in | The part above 5 mm/h runs over the ground | Mountains just after a fall of volcanic ash, trodden bare land |
| `town` | Mountains with the half of the slopes nearer to the river paved | All rain on the pavement runs over the ground; on the other half it infiltrates | Hills with much development |
| `aquifer` | Mountains whose rock also conducts water | It passes through the soil, collects in the rock below the soil (bedrock) and moves slowly to the river | Fissured rock of a young volcano |
| `gentle` | Gentle hills, with the heights reduced to 1/10 | Same as `forest`, but the flow is slow | Gentle hills |

## Settings

![Terrain of the catchment, paved area and rain](figs/setup.webp)

- **Terrain**: a catchment of 34.7 km² (13,896 cells) cut out of the 50 m grid of Chichibu. The median slope is 0.76 (37°)
  and the median distance to the river 361 m.
- **Rain**: the same everywhere. The first storm is 10 mm/h for 12 hours (120 mm); the second, 48 hours after the start, is
  30 mm/h for 2 hours (60 mm).
- **Flow over the ground**: solved with the shallow water equations. The roughness is 0.3 on the slopes (thin flow on a
  forest floor) and 0.05 in the channels.
- **Soil**: a soil depth of 0.5 m and an effective porosity (the fraction of the volume that is pores in which water collects
  and from which it drains) of 0.2, so it can store 100 mm of water. At the start, all the water that drains by gravity has
  gone (`gw_sat0 = 0`).
- **Lateral flow**: the lateral conductivity is 36,000 mm/h. This value includes the work of preferential pathways (root holes
  and other paths through which water drains fast) and is not a value of soil tests. It is the same as in
  [source_area](../../source_area/en/README.md).
- **Time**: 96 hours are computed with a time step of 4 s.

Only the following is changed from `forest`.

| Case | What is changed | Basis of the value |
|---|---|---|
| `bare` | Infiltration capacity `gw_ksv_mmh` from 200 to 5 mm/h | Same as the mountain after an ash fall in the example [ashfall_lahar](../../ashfall_lahar/en/README.md) |
| `town` | On the half of the slope cells nearer to the river (within 361 m of it; 47 % of the catchment), an infiltration capacity of 0 and a roughness of 0.02 | The roughness is the [guide value](../../../docs/en/users_guide/geoinfo.md#roughness-manning-coefficient) for pavement; the fraction is assumed |
| `aquifer` | A weathered bedrock layer (a layer of rock below the soil that conducts water) is added (`f_gwlayer2 = 1`): 5 m thick, effective porosity 0.02 (it can store 100 mm of water and is empty at the start), lateral conductivity 100 mm/h, upper limit of the rate of entry from the soil into the weathered bedrock layer 200 mm/h | Assumed. The water it can store was set equal to that of the soil. The rate of entry lets all the rain in and is two orders of magnitude above the [guide value](../../../docs/en/users_guide/gwflow.md#recommended-values-by-pattern) for forested mountains of Japan (0.1 to 1 mm/h) |
| `gentle` | Elevations reduced to 1/10; the median slope is 0.076 (4°) | Assumed |

`param.txt` (case `forest`) is the annotated template. `make_init.py` writes the `param_<case>.txt` of the other cases by
replacing lines.

## How to run

```bash
cd examples/runoff_contrast
make                                  # links, and the inputs and settings of the 5 cases (make_init.py)
make -j 4 run OMP_NUM_THREADS=1       # compute the 5 cases, four at a time (about 35 minutes on 4 cores)
make figs                             # draw the figures (figs/ and en/figs/) and print the tables on the screen
```

If you have checked out only part of the repository, first run `./get.sh add examples/source_area test/chichibu` at the top of
the repository as well. They hold the tool that cuts out the terrain and the original grid.

For a single case use `./encflow param.txt` (case `forest`). Cases not yet computed are left out of the figures and tables.

## Results: how the river rises

![Response of the five lands to the two storms](figs/hydrographs.svg)

*Discharge at the outlet divided by the area of the catchment, so that it can be compared with the rain intensity in the same
unit (mm/h).*

| Case | Peak, first storm | ÷ rain | Time of half the peak | Peak, second storm | ÷ rain | Time of the peak |
|---|---|---|---|---|---|---|
| `forest` steep forest | 9.99 mm/h | 1.00 | 4.5 h | 16.4 mm/h | 0.55 | 2.8 h |
| `bare` sealed surface | 9.99 mm/h | 1.00 | 3.7 h | 25.6 mm/h | 0.85 | 2.2 h |
| `town` half paved | 9.98 mm/h | 1.00 | 3.2 h | 18.5 mm/h | 0.62 | 2.2 h |
| `aquifer` permeable rock | 3.99 mm/h | 0.40 | 13.0 h | 5.5 mm/h | 0.18 | 3.0 h |
| `gentle` gentle hills | 7.96 mm/h | 0.80 | 9.8 h | 4.1 mm/h | 0.14 | 4.5 h |

*Times are measured from the start of each storm.*

- **In the long, light rain the peaks of `forest`, `bare` and `town` are equal.** When it rains for longer than the water
  needs to arrive, water arrives from the whole catchment and the discharge at the outlet equals the rain intensity. The
  water that infiltrated has also moved down through the soil and reached the river by then.
- **The mountains with pavement rise first.** They are earlier than `bare` because the pavement is smooth and the water on it
  reaches the river quickly. In `bare` only half of the rain (5 mm/h) runs over the ground.
- **In the short, heavy rain a surface that hardly lets water in shows in the peak.** In `bare`, 25 mm/h runs over the ground
  at once. In `town`, the rain on the half farther from the river infiltrates and is delayed.
- **The mountains of permeable rock respond to the rain that has fallen so far rather than to its intensity.** In the first
  storm the river starts to rise (exceeds 0.1 mm/h) after 11.7 hours, that is, after more than 100 mm of rain. The rain that
  falls until the rock is full does not reach the river.
- **On the gentle hills the water moves slowly and the peak is low.** The speed of lateral flow is proportional to the slope,
  so with 1/10 of the slope it has 1/10 of the speed. The speed of the flow over the ground and in the river is
  proportional to the square root of the slope, so it is about 1/3 (how much each of them contributed was not separated).
  Even in the long, light rain, the rain stops before water arrives from the whole catchment. Water that cannot flow away
  collects in the soil, and the **saturated area** (where the soil is filled with water) spreads to 43 % of the catchment
  (16 % in `forest`).

## Results: where the rainwater is

![Depth of surface water when the second storm stops](figs/surface_water.webp)

*Depth of the water on the ground when the second storm stops (after 50 hours). Places shallower than 1 mm are not coloured.*

| Case | Fraction of cells deeper than 1 mm (river included) | Mean depth outside the river |
|---|---|---|
| `forest` | 20 % | 7.9 mm |
| `bare` | 100 % | 18.4 mm |
| `town` | 57 % | 5.9 mm |
| `aquifer` | 12 % | 2.9 mm |
| `gentle` | 20 % | 6.8 mm |

Even in the forested mountains there is water on the ground near the valleys. These are the places where the water from the
soil of the slopes gathers and the soil is saturated.

![When the rainwater passed the outlet](figs/when_out.svg)

*Amount of water that passed the outlet within 48 hours of the start of each storm. The second storm includes what was left
of the first. The dashed line is the amount of rain of the storm.*

| Case | First storm: water out in 48 h ÷ rain | Water left after 48 h | Second storm: water out in 48 h ÷ rain | Water left after 48 h | Runoff just before the second storm (after 47.5 h) |
|---|---|---|---|---|---|
| `forest` | 0.96 | 5 mm | 1.01 | 5 mm | 0.09 mm/h |
| `bare` | 0.96 | 5 mm | 1.01 | 4 mm | 0.08 mm/h |
| `town` | 0.96 | 5 mm | 1.01 | 4 mm | 0.08 mm/h |
| `aquifer` | 0.49 | 61 mm | 1.16 | 51 mm | 0.84 mm/h |
| `gentle` | 0.81 | 23 mm | 1.07 | 19 mm | 0.51 mm/h |

- **For `forest`, `bare` and `town` the amount that comes out is almost the same**, because the water that infiltrated also
  reaches the river within two days. What differs is when it comes out.
- **The mountains of permeable rock keep half of the first storm in the rock.** It becomes the water of the river on days
  without rain. Before the second storm 61 mm are left, and in the second storm more water comes out than fell.
- **The gentle hills also keep one fifth of the first storm in the soil after 48 hours.**

## Changing the settings

`forest` was also computed with a time step of 2 s. The peak of the second storm is 16.5 mm/h (16.4 mm/h with 4 s), at the
same time of 2.8 hours. The peak of the first storm and the amounts of water that came out do not change.

To try other values, rewrite `CHANGE` in `make_init.py` for the values that differ from land to land and `param.txt` for the
values common to all five and for those of the weathered bedrock layer, and start again from `make clean`. The fraction that
is paved is `PAVED` in `make_init.py`.

## What this model does not represent, and the limits of accuracy

- **Nothing is compared with observations.** The five lands are schematic settings. There is no catchment in which half of
  steep mountains has become a town. In real catchments land use, terrain, soil and rock change together.
- **All of the delay is put on the lateral flow.** The time the infiltrated water needs to sink to the base of the soil is not
  included. For steep forested mountains there is a view that much of the delay arises during that time (**vertical
  infiltration**). The same catchment computed with vertical infiltration is in
  [Supplement 4 of source_area](../../source_area/en/README.md#supplement-4-applying-vz-runoff-to-the-catchment).
- **Differences in the total amount of water that comes out over a long period do not appear**, because evapotranspiration,
  interception (rain that is held on leaves and branches and evaporates) and leakage deep underground are not included. In a
  real forest part of the rain does not reach the river.
- **The sewers of the town are not included.** Sewers carry water to the river faster still. A compilation of observations in
  the United States gives, for a catchment of 2.6 km², a flood peak in an average year 2.5 times as large when all of it is
  paved and 8 times as large when all of it also has sewers[^leopold68].
- **At the start all the water that drains has gone from the soil.** Starting from wet soil would make the difference between
  `forest` and `bare` smaller.
- **The response of `aquifer` is set by the amount of water the rock can store and by the rate of entry into the rock.** Both
  are assumed. With rock twice as thick (10 m) the peak of the first storm drops to 1.2 mm/h (0.12 of the rain) and comes
  after 31 hours (a trial computation). With the rate of entry at the guide value for forested mountains of Japan (0.1 to
  1 mm/h), most of the rain becomes lateral flow as in `forest` (in the
  [minimal input of the chapter](../../../docs/en/users_guide/runoff.md#checking-the-result) the weathered bedrock layer lowers
  the peak by only 5 %).
- **A 50 m grid cannot represent narrow valleys.** The slopes come out longer than they are.

## References

[^leopold68]: Leopold, L. B. (1968): *Hydrology for Urban Land Planning — A Guidebook on the Hydrologic Effects of Urban Land Use*. U.S. Geological Survey Circular 554. <https://pubs.usgs.gov/circ/1968/0554/report.pdf>

## Related documents

- Primer [How rain becomes runoff, and how models represent it](../../../docs/en/users_guide/runoff_guide.md) (paths of rain, differences between lands, choosing a model)
- Chapter [Rainfall-runoff](../../../docs/en/users_guide/runoff.md) (choosing a combination, and minimal inputs)
- [Groundwater](../../../docs/en/users_guide/gwflow.md) (infiltration capacity, lateral flow, weathered bedrock layer)
- Example [source_area](../../source_area/en/README.md) (the same catchment, changing the model instead of the land)
- Example [detention_infiltration](../../detention_infiltration/en/README.md) (turning forest into a town, with detention ponds and infiltration facilities)
- Example [ashfall_lahar](../../ashfall_lahar/en/README.md) (mountains where volcanic ash keeps water from soaking in)
