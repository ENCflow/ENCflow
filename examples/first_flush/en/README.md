# first_flush — How much of the pollution does a town keep out of the river by storing the first flush?

English mirror of [examples/first_flush/README.md](../README.md).

Dirt that has built up on roofs and roads enters the river in the first part of the runoff of a storm, where the water is most
concentrated (the first flush). One measure is to hold only this concentrated water in a storage tank and keep it out of the river.
The size of the tank is set as "how many mm of the first runoff to store".

This example puts a shower on a model town (1.1 km × 0.55 km) and asks three questions.

1. How much does the load to the river fall when the tank is made larger?
2. How does the answer change with the place of the dirty blocks and the place of the tank?
3. How well does a simple formula, which ignores the time the water takes to flow, estimate it?

The washoff coefficients are those of the [street_washoff example](../../street_washoff/en/README.md), which was compared with an
experiment on a full-scale street. The shape of the town and the distribution of the dirt are schematic and do not reproduce any
particular town. The only thing checked is that the runoff fraction, the concentration and the load fall within the ranges measured in
urban areas.

**Key results**

- **For a town with an even load, the simple formula gives a usable estimate.** A tank at the outlet with 2.5 mm of water averaged over
  the whole town (about 1,500 m³) catches 32 % of the load that a shower of 20 mm sends to the river. The simple formula gives 37 %.
- **The place of the dirty blocks changes the share caught by a factor of two.** With the same tank it is 43 % when the dirty blocks are
  near the outlet and 20 % when they are far from it. When they are far, the tank is full before their water reaches the outlet.
- **Tanks in the dirty blocks catch twice as much as a tank at the outlet.** In the town whose dirty blocks are far from the outlet, the
  same total volume catches 44 %. A larger volume does not add to this, because the dirt of the other blocks never reaches these tanks.
- **The best place depends on how uneven the load is.** With tanks of 2.5 mm, it is better to put them only in the dirty blocks when the
  load per area there is more than about 2.7 times that of the other blocks. When the difference is smaller, tanks spread over all
  streets catch more.
- **Letting the roof water soak into the ground makes the same tank catch more.** The share caught by the tank at the outlet rises from
  20 % to 34 %.
- **The highest concentration in the water to the river does not always fall.** Tanks in the dirty blocks cut the load to the river by
  44 %, but the highest concentration stays at 73 mg/L.
- **The share caught is smaller than the guide value in a document of the Ministry of the Environment of Japan.** The document says that
  the first 1 mm of runoff holds 37 to 45 % of the load of a storm. In this town and shower it holds 9 to 25 %.

**Contents**

- [What happens in real urban areas](#what-happens-in-real-urban-areas)
- [Mechanisms needed](#mechanisms-needed)
- [Geometry and settings](#geometry-and-settings)
- [How to read the answer from the runs](#how-to-read-the-answer-from-the-runs)
- [How to run](#how-to-run)
- [Results](#results)
- [Guide for use in other towns](#guide-for-use-in-other-towns)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Related documents](#related-documents)

## What happens in real urban areas

- **The concentration depends on how the blocks are used.** The National Institute for Land and Infrastructure Management of Japan (NILIM
  2013) measured the water of the storm sewers of three drainage areas (18 to 95 ha) with separate sewers in 5 storms. Between area A, in
  the centre of a city with trunk roads, and area C, a residential area without trunk roads, the mean concentration differs by a factor of
  1.6 for suspended solids (SS) and 4.1 for zinc.
- **The volume to store is set as a depth of runoff.** A document of the Ministry of the Environment of Japan says that the first 1 mm of
  runoff (10 m³ per ha) holds 37 % of the COD, 45 % of the nitrogen and 41 % of the phosphorus of a storm. These values summarize
  measurements of 9 storms in Chiba Prefecture. In the United States, regulations often specify 6.35 mm or 12.7 mm (0.25 in or 0.5 in)
  (Froehlich 2024).
- **The first runoff is not always concentrated.** Bertrand-Krajewski et al. (1998) examined 197 storms. In separate sewers, for half of
  the storms, 80 % of the load was in the first 74 % of the runoff. That is not far from the 80 % of a constant concentration.
- **The smaller the drainage area, the stronger the first flush** (Lee et al. 2002). In a large area, water from near and far reaches the
  outlet at different times, and the concentrated first water mixes with weaker water. This is thought to be one of the reasons.

## Mechanisms needed

| Real phenomenon | Representation in ENCflow | Settings |
|---|---|---|
| Rain, water held in small hollows, infiltration into gardens | Uniform rain over the town. An initial loss and the fraction that soaks in afterwards, for each land use | `fn_precip`, `fn_intercept` (`f_icmodel = 2`) |
| Thin flow on roofs, pavement and roads | Shallow water flow on a 10 m grid. Flow thinner than 1 mm also moves | `dd` and `dv` = 1e-4 |
| Ditches and storm sewers | Channels narrower than the grid (0.6 to 3.0 m wide). Open channels take the place of the sewers | `fn_rw`, `fn_depth_rw`, `fn_width` |
| Dirt built up before the storm | An amount for each land use, in the initial pool on the surface | `fn_wq_bd0` |
| Washoff by rain | Washoff proportional to the rain intensity, split into 12 % that is washed off fast and 88 % that is washed off slowly | `wq_pool_frac`, `wq_wash_kr` |
| Storage tank for the first flush | A pond in a channel cell. It takes all the water that reaches it until it is full, and then lets the water pass | `fn_rscap` |

Open channels take the place of the sewers because the [conduit layer](../../../docs/en/users_guide/gwflow.md) does not carry matter.

## Geometry and settings

![Land use of the town, ditches and places of the tanks, load before the storm, and the four storms](figs/setup.webp)

The figure is drawn from the input that `make_init.py` writes.

| Item | Value | Basis |
|---|---|---|
| Town | 1,100 m × 550 m (60.5 ha), 10 m grid. Roads 17 %, roofs 30 %, paved yards 23 %, gardens 30 % | Assumed (the 70 % outside the gardens is close to the impervious 61 to 69 % of the three NILIM areas) |
| Slope | Streets and back streets 1/200, trunk channel 1/1000, blocks 1 % towards the roads | Assumed |
| Ditches and channels | Streets 1.0 m wide and 0.6 m deep, back streets 0.6 m and 0.4 m. Trunk channel 1.5 to 3.0 m wide and 1.5 to 2.6 m deep | Assumed (large enough not to overflow in the large storm) |
| Roughness | Roads, pavement and channels 0.015, roofs 0.02, gardens 0.10 | Assumed |
| Initial loss | Roofs, pavement and roads 1 mm, gardens 10 mm. In the gardens, 80 % of the later rain soaks in | Assumed |
| Load before the storm | Roads 15, paved yards 8, roofs 2.5, gardens 0 kg/ha. 4 times these values in the dirty blocks, and 1.6 times everywhere in the even town. The total is 503 kg in every town | Assumed (set so that the concentration and the load to the river fall within the ranges of SS in the NILIM areas). The factor of 4 is the difference of zinc |
| Washoff coefficients | 500 /m for 12 % and 60 /m for 88 % | Sediment of mixed grain sizes in the street_washoff example |
| Rain | Triangles with the peak in the middle. The shower, the base case, has 20 mm in 1 hour | Assumed |
| Tanks | 2.5 mm averaged over the whole town (1,512 m³), divided equally among the places | Assumed |
| Computation | Time step 1.5 s (2.5 s for the gentle storm), until 1 hour after the end of the rain | Stability condition of the shallow water flow |

There are three distributions of the dirt: the town "up", whose dirty blocks (20 % of the area) are far from the outlet, the town "down",
whose dirty blocks are near the outlet, and the town "even", without a difference.

The tanks are placed in three ways, always with the same total volume.

- One at the outlet of the town.
- One at the outlet of every street, 20 in all (76 m³ each).
- One at the outlet of each street of the dirty blocks, 4 in all (378 m³ each).

The volume is written as the mean depth over the whole town. 1 mm is 10 m³ per ha, and 605 m³ in this town.

**How to give the volume of a tank**: `fn_rscap` is the depth (m) per area of the cell. The channel width of a tank cell is set to 0, which
makes the whole cell a channel. If the width is left in place, the tank holds less water, in proportion to the share of the cell that the
channel takes up ([Ponds](../../../docs/en/users_guide/geoinfo.md#ponds)).

The names of the cases are `<storm>_<town>_<tank>`. `shower_up_outlet`, for example, is the shower on the town "up" with a tank at the
outlet. The names are listed at the top of `make_init.py`.

| File | Contents |
|---|---|
| `param.txt` | Annotated settings of `shower_up_outlet` (comments in Japanese), the template of the other cases |
| `make_init.py` | Writes the input of the town (`input_dx10/`) and the settings of each case (`param_<case>.txt`) |
| `plot_results.py` | Figures (Japanese and English) and tables of numbers (English) |

## How to read the answer from the runs

The "share caught" is the load that enters the tanks divided by the load that reaches the river in the run without tanks.

**No run is needed for each volume.** A tank takes all the water that reaches it until it is full. The water that enters before it is full
is the same for every volume, so the following single run gives the answer for any volume.

- **Tank at the outlet**: add up the water and the load that pass the outlet in the run without tanks. The answer is the total load at the
  time when the total water reaches the volume.
- **Tanks in the streets**: run with tanks so large that they never fill. The answer is the load in the tanks at the time when the total
  water in the tanks reaches the volume. The water comes from the output field `Hrs` (`f_out_hrs = 1`) and the load from `mass_rs_g` in the
  ledger `wq.csv`.

The reading for the streets is an approximation that treats the separate tanks as if they filled at the same time. The difference from the
runs with tanks of 2.5 mm is within 0.3 percentage points (below Table 3).

**The unevenness of the load can also be changed without new runs.** The amount washed off is proportional to the initial load. A weighted sum
of the runs for the even town and for the town with a factor of 4 gives the answer for any other factor.

**The simple formula** is an estimate that ignores the time the water takes to flow. It was made for this example.

```math
\eta(D) = \frac{g(D/f)}{g(P_e)}, \qquad g(x) = \sum_i a_i \left(1 - e^{-k_i x}\right)
```

$`\eta`$ is the share caught, $`D`$ the volume of the tank (mean depth over the whole town, m), $`f`$ the fraction of the area whose rain
runs off (0.70 in this town, everything but the gardens), and $`P_e`$ the rain minus the initial loss (m). $`a_i`$ and $`k_i`$ are the
fractions and the coefficients of the washoff components. $`g(x)`$ is the fraction that a rain depth $`x`$ washes off. It has the same form
as the exponential washoff of SWMM (Rossman and Huber 2016) with an exponent of 1 on the runoff rate.

## How to run

```bash
cd examples/first_flush
make                                # links to the executables, input and settings (make_init.py)
OMP_NUM_THREADS=1 make -j4 run      # 13 cases with the shower
OMP_NUM_THREADS=1 make -j4 sens     # 12 cases with other storms, coefficients and time step (Table 5)
OMP_NUM_THREADS=2 make -j2 fine     # 2 cases on a 3.33 m grid (optional, Table 5)
make figs                           # figures (Japanese and English)
make tables                         # tables of numbers (English)
```

On a computer with 4 cores, `run` takes about 5 minutes, `sens` about 6 minutes and `fine` about 17 minutes. `plot_results.py` uses only
the finished cases for the figures and tables.

## Results

The numbers are taken from the tables of `make tables`.

### Without a tank

![Distribution of the concentration at 20, 30, 40 and 60 minutes of the shower](figs/maps.webp)

This is the shower on the town "up". The western 20 % are the dirty blocks. Their concentrated water enters the trunk channel from the
ditches and flows about 1 km to the outlet in the east. The white squares are gardens that do not give any water yet.

Table 1 Runoff and load without a tank (town "up")

| Storm | Runoff (mm) | Runoff / rain | Load to the river (kg/ha) | Mean concentration (mg/L) | Peak discharge (m³/s) |
|---|---:|---:|---:|---:|---:|
| Shower, 20 mm in 1 h | 13.5 | 0.67 | 5.9 | 44 | 3.9 |
| Small, 10 mm in 1 h | 6.1 | 0.61 | 3.9 | 63 | 1.8 |
| Gentle, 20 mm in 3 h | 13.6 | 0.68 | 5.9 | 43 | 1.5 |
| Large, 50 mm in 3 h | 36.4 | 0.73 | 7.9 | 22 | 4.0 |

- **The runoff fraction and the load are within the ranges measured in the drainage area in the city centre.** In NILIM's area A the runoff
  fraction is 0.27 to 0.85 and SS is 2.3 to 23 kg/ha. The values are larger than in the residential areas B and C (0.04 to 0.27, and 0.14
  to 2.2 kg/ha).
- **The mean concentration is also within the range of the three areas (27 to 86 mg/L).** The exception is the large storm, which dilutes
  the load with more water.
- The amount washed off is set by the depth of the rain, so the shower and the gentle storm send the same load to the river.

### A tank at the outlet: the place of the dirty blocks matters

![Discharge at the outlet, and load from the dirty blocks and from the other blocks over time](figs/arrival.svg)

(a) is the discharge at the outlet. (b) and (c) split the load that passes the outlet into the part from the dirty blocks and the part from
the other blocks. The light blue band is the time in which the first 2.5 mm pass the outlet. A tank of 2.5 mm holds the water of this time.

- **In the town "up", the tank is full before the water of the dirty blocks arrives.** The first 2.5 mm have passed by 35 minutes, and the
  water of the dirty blocks arrives right after that. Only the load of the other blocks enters the tank.
- **In the town "down", 62 % of the load of the dirty blocks enters the tank**, because their water reaches the outlet first.
- The discharge at the outlet rises before the water from upstream arrives. A change of the water level travels faster than the water itself
  and first pushes out the water that was in the lower part of the channel. A rising discharge does not mean that the dirty water from
  upstream has arrived.

![Volume of the tank and share of the load caught: (a) tank at the outlet, (b) places compared](figs/depth.svg)

(a) shows the volume of the tank at the outlet and the share caught. (b) is used in the next section.

Table 2 Share of the load caught (%, shower), and the volume needed to catch 40 %

| Place | Town | 1 mm | 2.5 mm | 5 mm | 10 mm | Volume for 40 % |
|---|---|---:|---:|---:|---:|---:|
| Simple formula | even | 19 | 37 | 59 | 87 | 2.8 mm |
| Outlet | even | 15 | 32 | 55 | 86 | 3.2 mm |
| Outlet | up | 9 | 20 | 43 | 80 | 4.7 mm |
| Outlet | down | 25 | 43 | 64 | 90 | 2.2 mm |
| All streets | up | 18 | 35 | 56 | 81 | 3.0 mm |
| Dirty streets | up | 28 | 44 | 44 | 44 | 1.9 mm |

- **The simple formula is 1 to 5 percentage points higher than the outlet of the even town.** At the outlet, water from near that has become
  weaker mixes with the concentrated first water from far away. The simple formula ignores this mixing.
- **The volume needed to catch 40 % differs by a factor of two with the place of the dirty blocks**: 4.7 mm in the town "up" and 2.2 mm in the
  town "down".
- The red bar in the figure is the guide value of the Ministry's document. Possible reasons why it is higher than the computation are given
  under [the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy).

### Where to put the tanks

Table 3 Runs with tanks of 2.5 mm (shower, town "up")

| Place | Load to the river (kg) | Share caught (%) | Mean concentration (mg/L) | Highest concentration (mg/L) | Highest load to the river (g/s) |
|---|---:|---:|---:|---:|---:|
| None | 356 | — | 44 | 73 | 217 |
| Town outlet | 284 | 20 | 42 | 56 | 215 |
| All streets | 229 | 36 | 34 | 48 | 136 |
| Dirty streets | 201 | 44 | 30 | 73 | 114 |

- **Tanks in the dirty blocks catch twice as much as a tank at the outlet**, because the weaker water of the other blocks does not enter them.
- **There is an upper limit to the share caught.** The streets of the dirty blocks collect 2.4 mm of water in the whole storm. Tanks of 2.5 mm
  hold all of it, and larger ones do not go beyond 44 %.
- **Above a volume of 3.4 mm, tanks spread over all streets catch more.** With 5 mm the shares are 56 % and 44 %.

To one decimal place, the shares in the table are 20.4, 35.7 and 43.7 %. The values [read](#how-to-read-the-answer-from-the-runs) from the run
without a tank and from the runs with tanks that never fill are 20.4, 35.4 and 43.6 %.

![Concentration of the water to the river, and load per second over time](figs/river.svg)

- **Tanks in the dirty blocks do not lower the highest concentration.** The 73 mg/L belong to the first water of the blocks near the outlet,
  which reaches the river without passing a tank.
- **The tank at the outlet does not lower the highest load per second**, because after it is full the dirty water from upstream flows straight
  into the river.
- Tanks spread over all streets lower the highest concentration to 48 mg/L and the highest load per second to 136 g/s.

### The best place changes with the unevenness of the load

![Factor of the load per area in the dirty blocks, and share of the load caught: (a) 2.5 mm, (b) 1 mm](figs/ratio.svg)

The figure shows what happens when the load per area of the dirty blocks is changed relative to the other blocks (town "up", shower). The dotted
lines are the ratios of the mean concentration between NILIM's areas A and C: 1.6 for SS and 4.1 for zinc.

- **The dividing line is a factor of 2.7 for tanks of 2.5 mm and 1.9 for tanks of 1 mm.** Above it, tanks only in the dirty blocks catch more.
  Below it, tanks spread over all streets catch more.
- **The best place depends on the substance to be reduced.** With 2.5 mm, spreading over all streets is better for the factor of 1.6 of SS (35 %
  against 25 %), and the dirty blocks are better for the factor of 4.1 of zinc (35 % against 44 %).
- Tanks spread over all streets catch 35 % whatever the unevenness. This is the safe choice when it is not known where the load is high.

### Letting the roof water soak in

Table 4 All rain on the roofs soaks into the ground (shower, town "up", tank of 2.5 mm at the outlet)

| Roof water | Runoff (mm) | Peak discharge (m³/s) | Load to the river without a tank (kg) | Share caught (%) | Load to the river with the tank (kg) |
|---|---:|---:|---:|---:|---:|
| Drained to the ditches | 13.5 | 3.9 | 356 | 20 | 284 |
| Soaks in | 7.8 | 2.2 | 304 | 34 | 201 |

- **The roofs cover 30 % of the town but hold only 14 % of the load.** When this weak water stays out of the ditches, more concentrated water
  enters the same tank.
- Together with the tank, the load to the river falls by 43 %. This is about as effective as tanks in the dirty blocks, and the peak discharge
  also falls by more than 40 %.

### Other storms, coefficients and grids

![Share of the load caught by tanks of 2.5 mm for other storms and washoff coefficients](figs/storms.svg)

Table 5 Share of the load caught by tanks of 2.5 mm (%, town "up")

| Run | Outlet | Dirty streets | Simple formula (even town) |
|---|---:|---:|---:|
| Shower, 20 mm in 1 h (base) | 20 | 44 | 37 |
| Small, 10 mm in 1 h | 37 | 45 | 55 |
| Gentle, 20 mm in 3 h | 29 | 44 | 37 |
| Large, 50 mm in 3 h | 19 | 33 | 28 |
| Washoff coefficient 200 /m | 27 | 43 | 52 |
| Washoff coefficient 37 /m | 15 | 44 | 24 |
| Half the time step | 20 | 44 | 37 |
| Grid of 3.33 m | 22 | 43 | 37 |

- **The tanks in the dirty blocks catch 33 to 45 % for all storms and coefficients.** The tank at the outlet varies between 15 and 37 %.
- **The smaller the storm, the larger the share caught**, because the volume of the tank is a larger part of the runoff.
- **For the same 20 mm, the tank at the outlet catches more of the gentle storm.** In the gentle storm the tank is full only after 83 minutes, and
  the water of the dirty blocks arrives more than 10 minutes before that.
- **The finer the dirt, the more the tank at the outlet catches.** 200 /m is the value for sediment with a median grain size of 30 µm (the
  street_washoff example). 37 /m is the rate at which the SS concentration falls in the observations at 56 sites in the City of Austin
  (Richter 2014).
- **Halving the time step changes the values by 0.2 percentage points at most.** On the grid of 3.33 m, the value for the dirty streets
  also changes by 0.2 at most, but the tank at the outlet catches 1.4 percentage points more (2.6 for a volume of 5 mm).

## Guide for use in other towns

1. **Get a first idea of the volume from the simple formula.** Table 6 uses the coefficients of this example and an initial loss of 1 mm. The volume
   is a depth over the area that drains (roofs, pavement and roads). Multiply it by the fraction of this area to get the mean depth over the whole
   town.
2. **For a tank at the outlet, check the travel time.** When the water of the dirty blocks arrives after the tank is full, its load is not caught,
   and the share is smaller than the value of the simple formula.
3. **Find out where the load is high, for each substance to be reduced.** If the load per area differs by more than 2 to 3 times, put the tanks in
   the dirty blocks. If the difference is smaller or unknown, spread them over the streets.
4. **Keep weak water out of the tanks.** Letting the roof water soak in is one way.
5. **Compare several storms.** The share caught is larger in small storms and smaller in large ones.

Table 6 Share of the load caught, from the simple formula (%)

| Rain | 1 mm | 2 mm | 3 mm | 5 mm | 10 mm |
|---|---:|---:|---:|---:|---:|
| 5 mm | 34 | 60 | 82 | 100 | 100 |
| 10 mm | 20 | 36 | 49 | 70 | 100 |
| 20 mm | 14 | 24 | 33 | 47 | 72 |
| 30 mm | 12 | 21 | 28 | 40 | 61 |
| 50 mm | 10 | 18 | 25 | 35 | 54 |

For the same kind of computation in ENCflow, mind these settings.

- Set `dd` and `dv` to 1e-4 m so that the thin flow on roofs and pavement moves. With the default of 1e-3 m the thin flow stops, and the washoff
  stops with it.
- Set `fn_width` to 0 in the tank cells.
- To compare many volumes, run once with a volume that never fills, and read the answers from `Hrs` and `mass_rs_g`.

## What this model cannot represent, and the limits of accuracy

- **This is not a comparison with measurements.** The shape of the town, the distribution of the dirt and the initial losses are assumed. What was
  checked against measured ranges is the runoff fraction, the mean concentration and the load to the river. The share caught has not been compared
  with the records of a real tank.
- **The share caught is smaller than the guide value of the Ministry's document.** There are three possible reasons. This example cannot tell which
  of them matters.
  - The original measurements are of storms of 5 to 18 mm. The smaller the storm, the larger the part of the first 1 mm. For a volume
    of 1 mm averaged over the whole town, the simple formula also gives 46 % for a storm of 5 mm and 35 % for 7 mm.
  - At 60 ha this town is large, and water from near and far reaches the outlet at different times.
  - COD, nitrogen and phosphorus include dissolved parts. The coefficients of this example come from an experiment with sediment and do not include
    the faster release of dissolved matter.
- **Open channels take the place of the storm sewers.** Pressurized flow, manholes and the stirring up of deposits in the sewers in heavy rain are not
  included.
- **The washoff depends only on the rain intensity.** The scour by the fast flow in the ditches is not included. In the sediment experiment, a formula
  that depends only on the rain intensity washed off too much fine sand in weak rain (the street_washoff example).
- **The dirt moves at the speed of the water.** Settling in the ditches and channels, and mixing along the channels, are not included.
- **The tanks only hold water and dirt.** Treatment by settling, pumping to a treatment plant and emptying before the next storm are not computed.
- **Each run is a single storm.** The reduction over a year needs the results for storms of many sizes, weighted by how often they occur, and the rate at
  which dirt builds up between storms.

## Related documents

- [Ponds in the chapter on terrain and grid](../../../docs/en/users_guide/geoinfo.md#ponds) (how to use `fn_rscap`, and how its volume is counted)
- [Surface buildup and washoff in the water-quality chapter](../../../docs/en/users_guide/wq.md#surface-buildup--washoff-nonlinear-l-q)
  (how to use `fn_wq_bd0`, `wq_pool_frac` and `wq_wash_kr`)
- [Surface buildup and washoff in the water-quality models](../../../docs/en/users_guide/wq_models.md#5-surface-buildup-and-washoff)
  (the formulas and the sources of the coefficients)
- [The chapter on channels](../../../docs/en/users_guide/channel.md) (channels narrower than the grid)
- [Example street_washoff](../../street_washoff/en/README.md) (the street experiment from which the washoff coefficients come)
- [Example detention_infiltration](../../detention_infiltration/en/README.md) (detention ponds and infiltration to lower the peak discharge)
- [List of the examples](../../README.en.md)

## References

- Bertrand-Krajewski, J.-L., Chebbo, G. and Saget, A. (1998): Distribution of pollutant mass vs volume in stormwater discharges and the
  first flush phenomenon. *Water Research*, 32(8), 2341–2356.
  [doi:10.1016/S0043-1354(97)00420-X](https://doi.org/10.1016/S0043-1354(97)00420-X) (numbers from the abstract; the full text was not checked)
- Froehlich, D. C. (2024): A modified rational method approach for calculating first flush design flow rates to mitigate nonpoint source
  pollution from stormwater runoff. *Hydrology*, 11(2), 21.
  [doi:10.3390/hydrology11020021](https://doi.org/10.3390/hydrology11020021)
- Lee, J. H., Bang, K. W., Ketchum, L. H., Choe, J. S. and Yu, M. J. (2002): First flush analysis of urban storm runoff. *Science of the
  Total Environment*, 293(1–3), 163–175. [doi:10.1016/S0048-9697(02)00006-2](https://doi.org/10.1016/S0048-9697(02)00006-2)
  (from the abstract; the full text was not checked)
- Ministry of the Environment, Japan: Reduction of the discharged load by measures against nonpoint sources (in Japanese).
  [PDF](https://www.env.go.jp/council/content/i_07/900430437.pdf) (measure A-1, storage and treatment of the first flush)
- National Institute for Land and Infrastructure Management (NILIM), Japan (2013): Report on integrated environmental planning and
  management of coastal areas (in Japanese). Project Research Report of NILIM No. 40, chapter 3 on the stormwater loads of urban areas.
  [PDF](https://www.nilim.go.jp/lab/bcg/siryou/kpr/prn0040pdf/kp004006.pdf)
- Richter, A. (2014): *Stormwater Control Measure Bypass Pollutant Concentrations Based On Storm Runoff Concentrations*. SR-14-10,
  City of Austin, Watershed Protection Department.
  [PDF](https://services.austintexas.gov/edims/document.cfm?id=214826)
- Rossman, L. A. and Huber, W. C. (2016): *Storm Water Management Model Reference Manual, Volume III – Water Quality*.
  EPA/600/R-16/093, U.S. Environmental Protection Agency.
