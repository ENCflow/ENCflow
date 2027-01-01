# Rainfall-runoff

> English mirror of docs/users_guide/runoff.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

This chapter is about putting together a computation that goes from rain to the discharge of a river. ENCflow has no
single setting called a "runoff model". You choose the parts that suit your target from flow over the ground,
infiltration, flow through the soil, flow through the bedrock and the runoff models of zones, and stack them. The chapter
explains which to choose, how to run them, and how to fit them to observations. How to write each setting is described
in the chapter of that feature.

**Contents**

- [Choosing a combination](#choosing-a-combination)
- [Just try it (minimal input)](#just-try-it-minimal-input)
- [Giving the rain and the initial wetness](#giving-the-rain-and-the-initial-wetness)
- [Starting points by kind of land](#starting-points-by-kind-of-land)
- [Order of fitting to observations](#order-of-fitting-to-observations)
- [Features that cannot be combined](#features-that-cannot-be-combined)
- [Output and checks](#output-and-checks)
- [Verification and examples](#verification-and-examples)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)

If you want to know how runoff works, read the primer
[How rain becomes runoff, and how models represent it](runoff_guide.md) first. With one example catchment it explains
the paths of rain, the differences between lands, the kinds of models, and why a matching discharge does not mean that
the contents are right. The terms of this chapter are summarised in the [addendum of the primer](runoff_guide.md#words).

## Choosing a combination

In every combination the water on the ground and in the rivers is solved as [shallow water flow](swflow.md). What
differs is **which part carries the delay until the rain comes out into the river**.

| Combination | Settings used | What carries the delay | Suited to | Values to fit |
|---|---|---|---|---|
| **Surface only** | `fn_precip` | Roughness of the slopes | Urban areas, bare rock, rough estimates of flooding in large floods | Roughness of the slopes (equivalent roughness), `runoff_rate` |
| **Subtract infiltration** | the above + [`fn_gwflow`](gwflow.md) (`f_gwvertical = 2`) | Roughness of the slopes | Farmland, grassland, trodden soil: places where only heavy rain runs off | Infiltration capacity |
| **Lateral flow** | the above + `f_gwlateral = 1` | Lateral flow (flow in the soil, down along the slope) | Forested slopes, gentle slopes, rain that falls in succession | Lateral conductivity |
| **Lateral flow and weathered bedrock layer** | the above + `f_gwlayer2 = 1` | Lateral flow in the soil and the bedrock | Discharge on days without rain, mountains whose rock also conducts water | Thickness and conductivity of the weathered bedrock layer (the rock below the soil that conducts water), rate of entry from the soil |
| **VZ** (vertical unsaturated infiltration) | [`fn_vz`](vz.md) | Vertical infiltration (movement in the soil, straight down) | Heavy rain on the wet soil of steep forested mountains | Soil depth, water retention and conductivity (how much water the soil holds, and how easily it lets water through) |
| **Storage function method** | [`fn_sfm`](sfm.md) | One tank | Catchments with discharge records, when flooding downstream is the main purpose | K, P and the lag time |

To these you add what you need: sewers
([conduit continuum layer](gwflow.md#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit)),
[rice paddies](paddy.md), and [snow, evapotranspiration and interception](forcing.md) (rain that is held on leaves and
branches and evaporates).

**Some things cannot be added to VZ and to the storage function method.** They are snow and the features of groundwater
(`fn_gwflow`). Sewers, frozen soil and wells also belong to the features of groundwater. Separating the places does not
help, so one computation cannot treat the mountains with "VZ" and the town downstream with "subtract infiltration +
sewers". Split the computation in two, and give the discharge from the mountains to the
[inflow boundary](boundary.md#segment-inflow-list_bound_inflow) of the computation of the town
([Features that cannot be combined](#features-that-cannot-be-combined)).

**If you are not sure which to choose** (a guide of our own):

1. If **the purpose is flooding or sediment and the water of the catchment comes out fast**, start from "surface only" or
   "subtract infiltration". They have few values and run fast.
2. For **heavy rain on forested mountains**, compute with both "lateral flow" and "VZ". There is a view that in steep
   forested mountains much of the delay arises in vertical infiltration. The primer takes this view, but the question is
   not settled ([section 3 of the primer](runoff_guide.md#twoviews)). If two computations fitted to the same discharge
   give different answers for heavier rain, show the difference as a range.
3. For **discharge on days without rain, or computations across seasons**, add
   [evapotranspiration](forcing.md#evapotranspiration-list_evap) to "lateral flow and weathered bedrock layer".
4. If you want **only the discharge upstream and the flooding in detail downstream**, make the mountains upstream zones of
   "VZ" or of the "storage function method" and hand their water to the **channel cells** (the cells that are rivers). The
   thin surface flow on the mountain cells then does not have to be solved.

**The roughness of "surface only" is not the roughness of the ground.** It also has to carry the delay of the water that
passes through the soil, so it becomes larger than the roughness of the real ground (it is called an **equivalent
roughness**). As a guide, practice in Japan uses 0.4 to 0.8 for forested mountains
([summary in the example source_area](../../../examples/source_area/en/README.md#what-happens-in-real-mountain-catchments)).
In the same example, imitating the "lateral flow" run took 2 ([section 7 of the primer](runoff_guide.md#physical)). With
the roughness alone the discharge can be made almost the same as in the runs of other combinations, but the depth and the
velocity on the slopes differ from the real ones. When you compute sediment or water quality, include infiltration and set
the roughness to [the value of the ground](geoinfo.md#roughness-manning-coefficient).

## Just try it (minimal input)

Copy the terrain of the example [runoff_contrast](../../../examples/runoff_contrast/en/README.md) (a mountain catchment of
35 km² on a 50 m grid) and make a case of your own.

```bash
cd ~/ENCflow/examples/runoff_contrast
make                                          # make the data of the catchment (data/)
mkdir -p ~/ENCflow/work/runoff_first
cp -r data ~/ENCflow/work/runoff_first/
cd ~/ENCflow/work/runoff_first
```

If you have checked out only part of the repository, first get the original terrain data and the tools as well.

```bash
cd ~/ENCflow
./get.sh add examples/runoff_contrast examples/source_area test/chichibu
```

### Surface only

Write the following in `param.txt`. Rain of 30 mm/h falls for 3 hours, and all of it runs over the ground.

```
&list_sysparam
  dt = 4.0                  ! time step (s)
  tt_c = "12h"              ! length of the computation
  dt_disp_c = "1h"          ! interval of the progress on the screen
  dt_file_c = "1h"          ! interval of the fields written out
  dt_recrd_c = "10m"        ! interval of the discharge at the transect
  fn_geoinfo = '-'          ! '-' means "written in this same file"
  fn_precip = '-'           ! rain
  fn_record = '-'           ! discharge at the transect
  fn_boundary = '-'         ! outlet of the catchment
  dir_data = 'data'
  dir_result = 'result'
  dd = 0.0001               ! depth regarded as dry (m); keeps flow a few mm deep on the slopes from stopping
  dv = 0.0001
/
&list_precip
  prtype = 1                ! the same rain everywhere
  prval(:,1) =   0, 30.0    ! (time in min, rain intensity in mm/h)
  prval(:,2) = 180, 30.0
  prval(:,3) = 181,  0.0
/
&list_geoinfo
  nx = 172
  ny = 143
  dx = 50.0
  dy = 50.0
  f_ztype = 1
  fn_z = 'z.txt'            ! ground elevation
  f_masktype = 1
  fn_mask = 'mask.txt'      ! area computed (the catchment)
  fn_rw = 'rw.txt'          ! channel cells
  rn0 = 0.3                 ! roughness of the slopes
  rn0_rw = 0.05             ! roughness of the channel cells
/
&list_record
  flxytype = 0
  flxy(:,1) = 152, 40, 152, 36     ! transect just upstream of the outlet
/
&list_bound_stage
  stage_cell(:,1,1) = 153, 39      ! outlet cell of the catchment
  stage_eta(1) = -999.0            ! a low level, so that water always drains
/
```

```bash
~/ENCflow/bin/encflow param.txt
```

The discharge of the river appears every 10 minutes in column 3 (m³/s) of `result/fluxes/flux0001.csv`.

With these settings `Cn_max` on the screen and in `result/Log.txt` (the Courant number, a measure of how many cells a change
of the water surface travels in one time step) reaches at most 0.85. Above 1 the computation stops. If it stops because you
made the rain heavier or the roughness smaller, make `dt` smaller ([Courant number and the time step](courant.md)).

For the other combinations, copy this "surface only" file and add the following lines.

- `…` means that the lines of the file above stay as they are. Add the lines of `&list_sysparam` and `&list_geoinfo` inside
  the groups of the same name that are already there (from `&` to `/`). If a group of the same name is written twice, the
  computation does not start.
- Start every combination from the "surface only" file. If the lines of another combination are left in, features that cannot
  be combined collide.
- Change `dir_result` for each combination, for example to `'result_vz'`. With the same name the previous results are
  overwritten.

### Subtract infiltration

Only the rain above the infiltration capacity runs over the ground. The water that has infiltrated collects in the soil and
does not come out again. The soil holds up to soil depth `sd0` × effective porosity `sy0` (the fraction of the volume that is
pores in which water collects and from which it drains), which is 1 m × 0.2 = 200 mm if you do not write them. When it is
full, infiltration stops and all the rain runs over the ground.

```
&list_sysparam
  …
  fn_gwflow = '-'
/
&list_gwflow
  f_gwvertical = 2          ! rain infiltrates into the soil (Green-Ampt)
/
&list_gwflow_greenampt
  gw_ksv_mmh = 10.0         ! infiltration capacity (mm/h)
/
```

To make places where nothing infiltrates, such as pavement, set those cells to 0 in a map of the infiltration capacity
(`fn_gw_ksv`). `gw_ksv_mmh = 0` is taken as "not written" and gives the default of 10 mm/h.

### Lateral flow

All the rain infiltrates and moves down along the slope inside the soil.

```
&list_sysparam
  …
  fn_gwflow = '-'
/
&list_geoinfo
  …
  sd0 = 0.5                 ! soil depth (m)
  sy0 = 0.2                 ! effective porosity (fraction of pores in which water collects and from which it drains)
/
&list_gwflow
  f_gwvertical = 2
  f_gwlateral = 1           ! infiltrated water moves down along the slope (lateral flow)
/
&list_gwflow_greenampt
  gw_ksv_mmh = 200.0        ! infiltration capacity of forest soil (mm/h)
/
&list_gwflow_lateral
  gw_ksh_mmh = 36000.0      ! lateral conductivity (mm/h); its speed is close to the time-of-concentration formula
/
```

### Lateral flow and weathered bedrock layer

Water that enters the weathered bedrock layer from the base of the soil keeps coming out into the river long after the rain.

```
&list_sysparam
  …
  fn_gwflow = '-'
/
&list_geoinfo
  …
  sd0 = 0.5
  sy0 = 0.2
/
&list_gwflow
  f_gwvertical = 2
  f_gwlateral = 1
  f_gwlayer2 = 1            ! weathered bedrock layer (the rock below the soil also conducts water)
/
&list_gwflow_greenampt
  gw_ksv_mmh = 200.0
/
&list_gwflow_lateral
  gw_ksh_mmh = 36000.0
/
&list_gwflow_layer2
  gw2_depth = 5.0           ! thickness of the weathered bedrock layer (m)
  gw2_sy = 0.05             ! effective porosity of the weathered bedrock layer
  gw2_infil_mmh = 1.0       ! upper limit of infiltration from the soil into the weathered bedrock layer (mm/h)
  gw2_ksh_mmh = 50.0        ! lateral conductivity of the weathered bedrock layer (mm/h)
  gw2_sat0 = 0.5            ! initial saturation (the layer is half full of water at the start)
/
```

### VZ

"VZ" and the "storage function method" use a map that gives zone numbers to the slope cells. Save the following as
`make_zone.py` in `~/ENCflow/work/runoff_first` (all the slopes become zone 1).

```python
import numpy as np
slope = (np.loadtxt('data/mask.txt') > 0) & (np.loadtxt('data/rw.txt') == 0)
np.savetxt('data/zone.txt', slope.astype(int), fmt='%d')
```

```bash
python3 make_zone.py                          # makes data/zone.txt
```

A single **soil column** (a piece of soil cut out from the surface downward in the shape of a column) is solved, and the water
leaving downward is read at the soil depth.

```
&list_sysparam
  …
  fn_vz = '-'
/
&list_geoinfo
  …
  sd0 = 0.5                 ! soil depth (m); the water leaving downward is read at this depth
/
&list_vz
  fn_vz_zone = 'zone.txt'
/
&list_vz_zone
  vz_zone_col(1) = 1        ! number of the soil column used
  vz_out_kind(1) = 2        ! water leaving the base of the soil goes out of the system (out of the computation; its amount is in result/vz_zone.csv)
/
```

If the values of the soil column (`&list_vz_column`) are not written, they are those of a forest soil in Okayama
Prefecture, Japan. They are trial values, so give the values of your site in a real study
([Basis of the VZ defaults](vz.md#parameters-and-the-basis-of-their-defaults)).

### Storage function method

All the slopes are regarded as one tank. The zone map is the same as above.

```
&list_sysparam
  …
  fn_sfm = '-'
/
&list_sfm
  fn_sfm_zone = 'zone.txt'
/
&list_sfm_zone
  sfm_k(1) = 11.3           ! storage coefficient K. S (mm) = K × q (mm/h) ^ P
  sfm_p(1) = 0.6            ! storage exponent P
  sfm_out_kind(1) = 2       ! the water that leaves goes out of the system (its amount is in result/sfm_zone.csv)
/
```

The K of 11.3 was determined from all the water in the catchment (45.0 mm) when the "lateral flow" run of this catchment is
in balance with the rain (example
[source_area](../../../examples/source_area/en/README.md#relation-to-the-storage-function-method)). That includes the water
on its way down the river (12.7 mm), so K also contains the delay of travelling down the river. When you hand the water to
channel cells (next item), make K smaller so that the delay of the river is not counted twice. For other catchments, determine
it from observations.

### Handing the water to channel cells

The examples of "VZ" and of the "storage function method" above send the water out of the system. To let it flow into the
river, set the kind of outlet to 1 and list the channel cells and the shares they receive.

```
&list_vz_zone
  vz_zone_col(1) = 1
  vz_out_kind(1) = 1             ! hand the water leaving the base of the soil to channel cells
  vz_out_cell(:,1,1) = 144, 43   ! first channel cell (i, j); in the parentheses: (:, number of the cell, number of the zone)
  vz_out_cell(:,2,1) = 145, 45   ! second channel cell
  vz_out_w(1:2,1) = 0.83, 0.17   ! shares, adding up to 1
/
```

- This example gives the water to the two rivers that join near the outlet, in proportion to the areas upstream. The peak at
  the transect is 261 m³/s (3.0 h), and the water that leaves in 12 hours, divided by the area of the catchment, is 79 mm.
- For the "storage function method", write the same in `&list_sfm_zone` with `sfm_` in place of `vz_`.
- One zone can hand water to at most 99 cells. Cells with a prescribed water level (153, 39, the outlet of this example) cannot
  receive it.
- If a few cells receive much water, those cells alone become deep (7.3 m in this example). In a real study, make a zone for
  each tributary and increase the number of cells. A script that finds from the terrain which channel cell receives what share
  and writes the settings (`vzbasin.py`) is in the example
  [source_area](../../../examples/source_area/en/README.md#supplement-4-applying-vz-runoff-to-the-catchment).

```bash
cd ~/ENCflow/examples/source_area
make                                          # make the data of the catchment (data/)
python3 vzbasin.py inputs                     # make data/vz_zone.txt and param_vzbasin_<case>.txt
```

### Checking the result

Compare with this table to see whether it worked. The rain is 90.5 mm (90 mm in 3 hours and 0.5 mm in the minute in which it
stops), and 30 mm/h over the whole catchment corresponds to 289 m³/s.

| Combination | Peak discharge | Time of the peak | Water that left in 12 hours | File to look at |
|---|---|---|---|---|
| Surface only | 289 m³/s | 3.0 h | 89 mm | `result/fluxes/flux0001.csv` |
| Subtract infiltration | 193 m³/s | 3.0 h | 52 mm | same |
| Lateral flow | 256 m³/s | 3.2 h | 77 mm | same |
| Lateral flow and weathered bedrock layer | 244 m³/s | 3.2 h | 71 mm | same |
| VZ (where it leaves the slopes) | 274 m³/s | from 1.7 h to the end of the rain | 83 mm | `result/vz_zone.csv` |
| Storage function method (where it leaves the slopes) | 172 m³/s | 3.0 h | 79 mm | `result/sfm_zone.csv` |

- The last two are amounts before the water travels down the river. In `vz_zone.csv` the differences of `vdrain` (the
  cumulative water that left, m³) and in `sfm_zone.csv` the values of `q` (mm/h) multiplied by the area of the slopes
  (32.9 km²) were converted to discharge. The water that left is divided by the area of the slopes. For these two,
  `flux0001.csv` contains only the rain that fell directly on the river.
- **The differences of the peaks do not show which combination is right.** The values are given as examples and are not
  fitted to observations. The lateral conductivity of "lateral flow" was chosen so that the speed of the storm runoff is
  close to the [time-of-concentration formula](runoff_guide.md#byhand), and the K of the "storage function method" was taken
  from that computation.

## Giving the rain and the initial wetness

| What to give | Setting (where to write it) | Notes |
|---|---|---|
| The same rain everywhere | `prtype = 1` (`&list_precip`) | Times are in minutes; the points are joined by straight lines |
| Rain that differs from place to place | `prtype = 3` (`&list_precip`; a distribution file for each time) | Radar rainfall and the like. There is no feature that spreads the point values of rain gauges over the area, so convert them to a distribution beforehand. VZ and the storage function method also need the setting that uses the mean rain of the zone (`f_vz_rain = 1` in `&list_vz`, `f_sfm_rain = 1` in `&list_sfm`); without it the computation stops where the rain differs inside a zone |
| Let only part of the rain run off | `runoff_rate` (`&list_precip`) | For subtracting losses as a ratio in "surface only". Leave it at 1.0 when you use groundwater or interception |
| Interception (rain held on leaves and branches) | [`fn_intercept`](forcing.md#rainfall-interception-list_intercept) | Matters in computations across seasons |
| Initial wetness (subtract infiltration, lateral flow) | Initial saturation `gw_sat0` (`&list_gwflow`; 0 to 1) | 0 is soil from which the water that drains by gravity has gone, not soil without water |
| Initial wetness (weathered bedrock layer) | Initial saturation `gw2_sat0` (`&list_gwflow_layer2`; 0 to 1) | 0 (empty) if you do not write it. Until the layer fills there is no discharge on days without rain |
| Initial wetness (VZ, storage function method) | `vz_q0_mmh` (`&list_vz_column`), `sfm_q0_mmh` (`&list_sfm_zone`) | Estimate it from the discharge of the river before the rain (converted to mm/h) |
| A state computed from before the rain | [Start from a saved state](restart.md#using-as-an-initial-condition-f_state_restore--2) | Includes the differences of wetness from place to place |

The initial wetness strongly changes the time at which the river starts to rise and the runoff of small storms. If there is
no record, compute a dry and a wet case and show the range.

## Starting points by kind of land

Guide values are in the tables behind the links.

| Land | Combination | What to decide first | Guide values | Nearby examples |
|---|---|---|---|---|
| Steep forested mountains | Lateral flow or VZ | Soil depth. For lateral flow the lateral conductivity, for VZ the water retention and conductivity | [Configuration and values by target](gwflow.md#recommended-values-by-pattern), [water retention and conductivity](vz.md#parameters-and-the-basis-of-their-defaults) | [source_area](../../../examples/source_area/en/README.md), [vz_tani2023](../../../examples/vz_tani2023/en/README.md) |
| Mountains whose rock also conducts water | Lateral flow and weathered bedrock layer | The amount of water the weathered bedrock layer can hold | [Configuration and values by target](gwflow.md#recommended-values-by-pattern) | "Permeable rock" of [runoff_contrast](../../../examples/runoff_contrast/en/README.md) |
| Farmland, grassland, bare soil | Subtract infiltration | Infiltration capacity, and the water the soil can hold (soil depth × effective porosity) | [Table by soil texture](gwflow.md#recommended-values-by-pattern) (use `gw_ksv_mmh`, `gw_psif` and `sy0` as a set) | [badland_storm](../../../examples/badland_storm/en/README.md), [ashfall_lahar](../../../examples/ashfall_lahar/en/README.md) |
| Cities | Surface only or subtract infiltration; plus the conduit layer if you look at the sewers | Infiltration capacity of 0 for pavement (a map with `fn_gw_ksv`), roughness of pavement | [Values of conduits](gwflow.md#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit), [roughness](geoinfo.md#roughness-manning-coefficient) | [detention_infiltration](../../../examples/detention_infiltration/en/README.md) (no sewers), [sewer_hybrid](../../../examples/sewer_hybrid/en/README.md) (sewers), [coastal_compound_flood](../../../examples/coastal_compound_flood/en/README.md) (sewers of a coastal town) |
| Dry lands | Subtract infiltration | Infiltration capacity, and the rate of infiltration into the bed of dry rivers ([`f_gwbed`](gwflow.md#streambed-exchange-f_gwbed1-2-list_gwflow_bed)) | [Table by soil texture](gwflow.md#recommended-values-by-pattern); for the bed, the row on exchange between river and aquifer in the same section | [badland_storm](../../../examples/badland_storm/en/README.md) |
| Snowy places, places that freeze | Subtract infiltration or lateral flow, plus `fn_snow` and `fn_meteo`; where the soil freezes, plus `f_gwfrost = 1` | Air temperature (`fn_meteo`). Temperature of melting, reduction of infiltration by frozen soil | [Guide values of the degree-day factor](forcing.md#guide-values-of-the-degree-day-factor), [frozen ground](gwflow.md#infiltration-suppression-by-frozen-ground-f_gwfrost1-list_gwflow_frost) | [snowmelt_frost](../../../examples/snowmelt_frost/en/README.md), [snowpack_snotel](../../../examples/snowpack_snotel/en/README.md) |
| Limestone | Subtract infiltration, plus a weathered bedrock layer and a conduit layer (joined to the weathered bedrock layer with `gwc_leak_layer = 2`) | Places of sinkholes, conveyance of the fissures | [Configuration and values by target](gwflow.md#recommended-values-by-pattern) | [karst](../../../examples/karst/en/README.md) (a sample of how to set sinkholes, not an example of discharge) |
| Rice paddies | Surface only + [`fn_paddy`](paddy.md) | Shape of the outlets, fraction of paddies | [Paddy chapter](paddy.md) | [paddy_basin](../../../examples/paddy_basin/en/README.md) |

## Order of fitting to observations

Fit one thing at a time, starting from what has the largest effect. The order and the directions are a guide of this manual
(our own).

1. **Check the rain and the area.** Look first at the area of the catchment and at the times of the rain and of the
   discharge (daylight saving time and UTC are easily confused).
2. **Fit the amount of water.** Compare, between the observation and the computation, the share of the rain (mm) that left as
   water during the storm (mm). Subtract the water that was flowing before the rain from the observation, or add it to the
   computation (`vz_base` for VZ, `sfm_base` for the storage function method).
3. **Fit the delay.** Compare the time from the rain to the rise, and the time of the peak.
4. **Look at the peak and the recession.** Fit the remaining difference after 2 and 3 agree.
5. **Check with other storms.** Without changing the values, compute storms of another size and another season.

| What does not agree | Values to move | Direction |
|---|---|---|
| Too much water leaves | Surface only: `runoff_rate`. Subtract infiltration: infiltration capacity `gw_ksv_mmh`. Weathered bedrock layer: the rate of entry from the soil `gw2_infil_mmh`. VZ, storage function method: interception `fn_intercept`. Long computations: evapotranspiration (it does not act on the soil of VZ) | Lower `runoff_rate`; increase the others |
| The rise starts too early | Lateral flow: initial saturation `gw_sat0`, soil depth `sd0` × effective porosity `sy0`. VZ: soil depth `sd0` | Lower the initial saturation; increase the others |
| The peak is too late | Surface only, subtract infiltration: roughness of the slopes `rn0`. Lateral flow: lateral conductivity `gw_ksh_mmh`. VZ: soil depth `sd0`. Storage function method: `sfm_k`, `sfm_tl_h` | Increase the conductivity; decrease the others |
| The recession is too fast | Add a weathered bedrock layer, `gw2_ksh_mmh` | Add the layer, or lower its conductivity so that it drains for longer |
| Only heavy rain does not agree | The combination itself | A sign that the paths of the water differ. Suspect flow over the ground, vertical infiltration or sewers. The records of the discharge of large floods also have large errors |

If the disagreement is the other way round (too little, too late and so on), reverse the direction.

A fitted value far from the measured value is not necessarily wrong. The lateral conductivity is an effective value that
includes the work of preferential pathways
([Lateral conductivity and the speed of storm runoff](gwflow.md#recommended-values-by-pattern)). The value holds, however,
only together with the grid spacing and the soil depth with which it was fitted. If you change the grid spacing, the soil
depth or `sy0`, fit it again.

How to measure the agreement (NSE) and what to watch for when checking are in
[section 8 of the primer](runoff_guide.md#fitting).

## Features that cannot be combined

The following combinations stop at the start with a message that gives the reason.

| Feature | Cannot be combined with | Notes |
|---|---|---|
| Groundwater `fn_gwflow` (subtract infiltration, lateral flow, weathered bedrock layer, conduit layer = sewers, frozen soil, wells) | VZ, the storage function method, paddies with resolved plots (`fn_pd_plot`), the Soil Water Index | The bucket (`f_gwvertical = 1`) cannot be combined with lateral flow or the weathered bedrock layer |
| VZ `fn_vz` | Groundwater, snow, glaciers, landform change, water quality, fresh and salt water layers, nesting, the STG grid | The run stops midway if the rain is stronger than roughly the saturated conductivity. Evapotranspiration can be used, but it is withdrawn only from the water on the ground and does not reduce the water of the soil column (the run does not stop and gives no notice) |
| Storage function method `fn_sfm` | Groundwater, snow, glaciers, landform change, water quality, fresh and salt water layers, nesting, the STG grid | Can be used with evapotranspiration (withdrawn from the tank), and with VZ if the zones do not overlap |
| Rice paddies `fn_paddy` | Fresh and salt water layers, nesting, the STG grid. With resolved plots, also evapotranspiration and groundwater | Paddy cells cannot be zones of VZ or of the storage function method |
| Soil Water Index `fn_swi` | Groundwater, evapotranspiration, snow, glaciers, landform change, water quality, fresh and salt water layers, meteorological forcing, interception with an initial loss | A dedicated computation of the index from rain alone |
| Snow `fn_snow` | VZ, the storage function method, the Soil Water Index | Needs air temperature (`fn_meteo`) |

Each feature becomes active when you write the name of its settings file (snow `fn_snow`, glaciers `fn_glacier`, landform
change `fn_geomorph`, water quality `fn_wq`, fresh and salt water layers `fn_salt`, nesting `fn_nest`, meteorological forcing
`fn_meteo`, evapotranspiration `fn_evap`). The STG grid is `f_gridsystem = 1`.

Combinations are checked for the whole computation. The run stops even if the places where the features are used are far
apart.

Cells of rivers, the sea, boundary conditions, springs and structures cannot be zones of VZ or of the storage function
method. Detailed conditions are in the chapter of each feature
([VZ](vz.md#scope-and-restrictions-on-combinations),
[storage function method](sfm.md#scope-and-restrictions-on-combinations),
[paddies](paddy.md#combinations-that-cannot-be-used), [Soil Water Index](swi.md#contract-dedicated-runs),
[snow and evapotranspiration](forcing.md#summary-of-combination-requirements)).

## Output and checks

- **Discharge of the river**: `result/fluxes/flux0001.csv` of the transect. Column 1 is the time (h) and column 3 the
  discharge (m³/s). To set it beside the rain intensity, convert it to mm/h with
  **discharge × 3.6 ÷ area of the catchment (km²)**
  ([Measurement](record.md#flux-transects-time-series-of-crossing-discharge)).
- **Water balance**: `S_total` in `result/Log.txt` (`S` in "surface only") is the water in the catchment converted to a depth
  (m). Check every time that the rain (mm) equals the sum of the following. If it does not, water leaks elsewhere than
  through the outlet, or the transect does not cross the whole river.
  - The water that passed the transect, and the increase of `S_total`
  - The water withdrawn by evapotranspiration, and the water held on leaves and evaporated (when you use them)
  - The water of the zones sent out of the system (outlet kind 2; `vexternal` in `vz_zone.csv` and `sfm_zone.csv` ÷ area
    of the catchment)
- **Saturated area** (where the soil is filled with water): `f_out_hg = 1` (`&list_sysparam`) writes the distribution of the
  water in the soil, `Hg`. It is the cells where `Hg` has reached `sd0` × `sy0`.
- **Runoff of zones** (VZ, storage function method): take it from the differences in time of the
  cumulative volumes (m³) in `result/vz_zone.csv` and `result/sfm_zone.csv`.
- **Whether water on the slopes is stuck**: if water stays on the slopes after the rain has stopped, make `dd` and `dv`
  smaller ([Numerical constants](swflow.md#numerical-constants-list_sysparam)).
- **Whether the river is interrupted by ponds**: water collecting in depressions of the elevations delays and lowers the
  discharge. ENCflow does not correct the elevations, so fill the depressions beforehand
  ([Terrain preprocessing](../../../examples/chichibu_flood/en/README.md#terrain-preprocessing)).

## Verification and examples

- [test/vshaped](../../../test/vshaped/en/README.md), [test/hillslope](../../../test/hillslope/en/README.md): the runoff of
  a V-shaped catchment and of a single slope compared with kinematic wave theory. Checks of "surface only".
- [test/gwlateral](../../../test/gwlateral/en/README.md), [test/gwtani](../../../test/gwtani/en/README.md): "lateral flow"
  and the weathered bedrock layer compared with analytical solutions and with a theory for steep slopes.
- [test/vzcol](../../../test/vzcol/en/README.md), [test/vzzone](../../../test/vzzone/en/README.md): the soil column of
  "VZ" and the water balance of the zones.
- [test/sfzone](../../../test/sfzone/en/README.md): the tank of the "storage function method".
- [examples/source_area](../../../examples/source_area/en/README.md): the same catchment computed with "surface only",
  "lateral flow", "VZ" and the "storage function method", to see how far the discharges coincide and where they part. Fitted
  to the discharge of the same rain, the first three almost coincide, and the "storage function method" does not reproduce
  the rise. In heavier rain "VZ" departs from the others.
- [examples/runoff_contrast](../../../examples/runoff_contrast/en/README.md): the same catchment and the same rain with only
  the soil and the land use changed.
- [examples/chichibu_flood](../../../examples/chichibu_flood/en/README.md): a flood of a 715 km² catchment computed with
  "surface only".
- [examples/vz_tani2023](../../../examples/vz_tani2023/en/README.md): the runoff of forested slopes and small catchments
  computed with "VZ" and compared with the computations and the observations of a paper.

The list of comparisons with theory, experiments and observations is in
[Verification and validation](../validation.md#2-runoff-evapotranspiration-and-snow).

## What it cannot do, and the limits of accuracy

- **There is no example yet that compares the storm runoff of a catchment with observed discharge.** "VZ" on slopes and in
  small catchments, and mountain snow, are compared with observations.
- **There is no automatic fitting of values.** You rewrite the settings and run several times.
- **There is no feature that spreads the point values of rain gauges over the area.** Convert them to a distribution before
  giving them.
- **Preferential pathways (holes and cracks through which water drains fast) are not held as a separate path.** "Lateral
  flow" includes them in a large conductivity. "VZ" assumes that the water reaching the base of the soil comes out at the
  foot of the slope without delay.
- **A catchment delayed by both vertical infiltration and lateral flow cannot be represented**, because "VZ" and "lateral
  flow" cannot be used together.
- **Evapotranspiration does not reduce the water of the weathered bedrock layer.** It is withdrawn only from the water of the
  soil.
- **The age of the water is not tracked.** The results do not tell what share of the water that reached the river was there
  before the rain.
- **The time step cannot change during one computation.** Periods without rain advance with the same time step as the flood,
  so computations over a whole year are limited to small catchments or coarse grids. If you split the computation, the time
  step can be changed when you [start from a saved state](restart.md#using-as-an-initial-condition-f_state_restore--2).

The limits common to all models are summarised in [section 11 of the primer](runoff_guide.md#limits).
