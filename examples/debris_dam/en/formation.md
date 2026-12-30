# debris_dam (first half) — from a rain-triggered slope failure to a debris flow, a natural dam and its lake

English mirror of examples/debris_dam/formation.md

[日本語](../formation.md) | [entry page of the example](README.md) | Second half: [overtopping, breach and the flood downstream](breach.md)

Heavy rain makes a slope fail; the failed mass becomes a debris flow, runs down a valley and blocks a river, forming a
natural dam (landslide dam), and water ponds upstream. This page computes the time from the start of the rain until the
lake approaches the dam crest (200 minutes in the base case). It shows how the failure, the debris flow and the
blockage proceed, what decides the height and shape of the dam (treatment of the pore water, options of the
slope-stability test, judged depth, grid spacing), and how the size of the lake, the grain size of the sediment and a
drain pipe change the ponding. The final state is saved and becomes the initial condition of the overtopping, the breach
and the flood downstream in the [second half](breach.md).

The values are schematic, chosen to make the phenomena easy to see; this is not a reproduction of a
particular disaster.

**Contents**

- [What happens at real natural dams (formation)](#what-happens-at-real-natural-dams-formation)
- [Mechanisms needed for the reproduction](#mechanisms-needed-for-the-reproduction)
- [Settings](#settings)
- [Results](#results)
- [What this model cannot represent (first half)](#what-this-model-cannot-represent-first-half)
- [Notes](#notes)
- [Starting points for sensitivity experiments](#starting-points-for-sensitivity-experiments)

## What happens at real natural dams (formation)

- **Formation**: Soil and rock that fail in earthquakes or heavy rain, or debris flows, fill a river and pond
  water upstream. In Japan natural dams formed in the 1889 Totsukawa disaster, the 1953 Arida River disaster,
  the 1961 Onishiyama collapse and the Ontake collapse of the 1984 Western Nagano earthquake (Otaki River),
  among others (Ishikawa et al. 1992). In the 2004 Niigata Chuetsu earthquake they formed in the Imo River
  basin (Higashi-Takezawa and others), where pumping and monitoring were carried out (PWRI 2008).
- **They are short-lived**: In a sample of 63 documented cases, 22 % failed in less than 1 day after formation
  and half failed within 10 days (Schuster & Costa 1986). Hardly any dam failed before the lake was full
  (Ishikawa et al. 1992). How they fail is summarised in [breach.md](breach.md).
- **Countermeasures**: Excavating a drainage channel through the dam is the common measure, and pumps or
  siphons are used when the inflow is small. To prevent a breach by overtopping, either the lake level is
  lowered so that the dam is not overtopped, or a channel is made so that it is overtopped safely
  (Ishikawa et al. 1992).

## Mechanisms needed for the reproduction

| Real phenomenon | Representation in ENCflow | Settings |
|---|---|---|
| Heavy rain infiltrates the soil layer of the slope and the groundwater table rises | Rain (map × time series) and Green-Ampt infiltration; the subsurface storage of the soil layer fills from the bottom | `fn_precip` (`prtype = 2`), `fn_gwflow` (`f_gwvertical = 2`, `gw_sat0`) |
| Pore pressure makes the slope fail | The soil layer of cells whose infinite-slope safety factor falls below 1 is fluidised | `f_slide = 1`, `slide_phi`, `slide_gamma` |
| The failed mass flows out with the water it contains | The water of the soil layer (drainable water and the retained water that moves with the soil) is moved into the flow together with the sediment | `f_dbwet = 3`, `sy0`, `fluv_porosity` |
| The debris flow runs down the valley and deposits where the slope is gentle | Resistance law and erosion–deposition law of Takahashi & Nakagawa (1991); sediment that has stopped becomes terrain | `f_debris = 1`, `f_dbed = 3`, `f_dbres = 3`, `f_dbstop = 1` |
| The deposit blocks the river and water ponds upstream | The deposit raises the ground elevation, and the shallow-water computation solves the ponding | (terrain update) |
| Slopes under the lake and the dam do not fail merely because they are submerged | The seepage force enters the safety factor through the total-head gradient; in thick deposits only the surface layer is judged | `f_slide_seep = 1`, `slide_dmax`, `f_slide_wet = 1`, `f_slide_noflow = 1` |
| A drain lowers the lake level | A culvert connecting the upstream and downstream sides of the dam | `fn_structure` (`&list_struct_culvert`) |
| The range of grain sizes of the sediment, and the coarsening of the surface by the river flow (armouring) | Mixed grain sizes (size classes × an exchange layer and a substrate); bed load is carried class by class, and the debris flow carries the composition by class | `f_bedmix = 1`, `bmix_d`, `bmix_frac0`, `bmix_la` (the cases with graded sediment) |

The failure, the debris flow and the deposition happen one after another inside the same sediment computation
(`f_debris`); the laws are not switched on the way, and the shape of the dam is not prescribed. The settings for the
erosion by overtopping and the destruction of houses are on the
[page of the second half](breach.md#mechanisms-needed-for-the-reproduction) (they are switched on in the first half too).
The equations and the basis of the default values are in the
[explanation of debris flows and slope failures](../../../docs/en/users_guide/massflow.md) of the users guide.

## Settings

A main river with a slope of 0.02 (discharge 40 m³/s) runs through a valley 3 km long, and a tributary joins it from the
north midway. At the head of the tributary valley, 3 m of colluvium (150,000 m³) on a slope of 0.40 fails in the rain.
Upstream of the junction lies a basin where the blocked water ponds. The grid spacing is 10 m. The figure of the setup and
the values of the terrain and of the debris-flow laws are under [Common settings](README.md#common-settings) on the entry
page of the example. The settings that concern the first half are the following.

- **Rain and soil layer**: 80 mm/h of rain for 60 minutes on the tributary floor and the failure slope. The
  porosity of the soil layer is 0.4, of which 0.2 is drainable (specific yield) and the remaining 0.2 is
  retained water that moves with the soil. The saturated hydraulic conductivity is 100 mm/h (all the rain
  infiltrates) and the initial saturation is 0.83 (a slope wetted by antecedent rain).
- **Failure condition**: infinite-slope safety factor (cohesion 0, friction angle 35°, saturated unit weight
  19.5 kN/m³). On the slope of 0.40 the safety factor falls below 1 when the saturation rises to 0.85.
  Starting from 0.83, this takes about 10 minutes of rain at 80 mm/h (the missing water is
  (0.853 − 0.83) × 0.2 × 3 m = 14 mm). The friction angle and the unit weight are matched to the internal
  friction angle and the concentration of the debris flow, so that a mass that fails when saturated flows
  out as it is ("Matching the failure condition and the flow condition", §4 of the
  [explanation of debris flows and slope failures](../../../docs/en/users_guide/massflow.md)).
- **Options of the stability test**: Slopes and the dam under the lake are also judged, so the seepage force
  is taken from the gradient of the total head (`f_slide_seep = 1`), only failures caused by pore pressure
  are mobilized (`f_slide_wet = 1`), and cells under a dense mixture are not judged (`f_slide_noflow = 1`;
  the default when the stability test is used; cells whose mixture is thin are judged). The depth judged and
  mobilized at one time, `slide_dmax`, is 3 m (the thickness of the colluvium). The colluvium saturates from
  its base, so the slip surface is at the base of the layer, and a smaller value delays the failure
  (`dmax15`). On the other hand, if it is large relative to the grid spacing, the step left by a mobilization
  brings down the neighbouring cells and the mobilization propagates (`g5` on the 5 m grid uses 0.6 times
  the grid spacing; [section below](#how-the-dam-forms-pore-water-treatment-options-of-the-stability-test-judged-depth-grid-spacing)).

The list of cases, how the state of the first half is handed to the second half and how to run them are on the entry page,
under [Cases](README.md#cases),
[How the first and second halves are connected](README.md#how-the-first-and-second-halves-are-connected) and
[How to run](README.md#how-to-run).

## Results

### The chain (base case)

![sequence](figs/sequence.webp)

Six times, from the basin to the failure slope (yellow = colluvium, red = moving sediment, brown = deposit,
blue = water).

![time series](figs/series.svg)

(a) Saturation and safety factor of the colluvium before the failure. (b) Where the sediment goes (bulk
volume). (c) Water level just upstream of the dam and the elevation of the dam crest. (d) Discharge. The dashed
vertical line marks the time at which the failed mass reaches the junction. In (c) and (d), the thin lines
beyond 200 minutes (grey band) are the second half computed as a continuation ([breach.md](breach.md)).

1. **Rain infiltration and failure (0–11 min)**: Rain infiltrates and the saturation of the colluvium rises
   from 0.83 to 0.852 in 10 minutes. At 10.5 minutes the safety factor falls below 1 and 494 of the 500 cells
   with a soil layer fail within 30 seconds.
2. **Debris flow (11–14 min)**: The failed mass (bulk volume 149,000 m³) flows out with the water it contains
   and runs down the tributary valley at up to 22 m/s (when the front passes, the flow depth is 5–7 m in the
   middle of the valley and up to 15 m at the junction). The front reaches the junction about 30 seconds after
   the failure.
3. **Blockage (until 16 min)**: The debris flow fills the valley of the main river and stops; the deposit in
   the main river is up to 8 m thick at 12 minutes and 13 m at 14 minutes. By 16 minutes a dam 13.4 m high (crest
   elevation 65.50 m) has formed (at 28 minutes 77,000 m³ lies in the main river and 70,000 m³ in the tributary
   valley). The dam is a triangle 200 m long along the river (x = 820–1,020 m), and the mean slope of its faces
   (from the crest to where the height above the original bed is one tenth of that of the crest) is 0.13 on the
   upstream side and 0.12 on the downstream side. The crest is higher on the tributary side (3.4 m higher at the
   foot of the valley wall), and the three cells on the opposite side (30 m wide) are nearly flat, within 0.5 m
   of each other. The discharge just below the dam drops to 1 m³/s at 14 minutes, and the river at the village
   dwindles (half the discharge at 20 minutes, 3 m³/s at 30 minutes, 1 m³/s at 40 minutes).
4. **Ponding (16–200 min)**: The 40 m³/s of the main river ponds in the basin upstream, and by 200 minutes the
   water level has risen to 0.18 m below the crest (the lake volume up to the crest is 490,000 m³). Meanwhile
   the shape of the dam hardly changes (rain water from the tributary runs down the downstream face, and by
   100 minutes the deposit at the toe has extended only about 10 m downstream), and the river downstream
   stays dry (the water depth in the low-water channel of the village falls from 0.71 m to 0.01 m). The first
   half saves its state here. The lake level passes the crest at about 207 minutes; the overtopping and the
   breach are computed as a continuation in the second half ([breach.md](breach.md)).

### How the dam forms (pore-water treatment, options of the stability test, judged depth, grid spacing)

![how the dam forms](figs/formation.webp)

(a) Long profile of the main river at 28 minutes. (b) Deposit thickness.

| Case | Dam height (m) | Dam length (along the river; m) | Face slopes: upstream / downstream | Deposit in the main river (10⁴ m³) | Deposit in the tributary (10⁴ m³) | Sediment still moving (10⁴ m³) | Colluvium left on the slope (10⁴ m³) |
|---|---|---|---|---|---|---|---|
| `base` | 13.4 | 200 | 0.13 / 0.12 | 7.7 | 7.0 | 0.2 | 0.1 |
| `wet0` (no pore-water entrainment) | 9.1 | 220 | 0.039 / 0.086 | 7.9 | 6.3 | 0.2 | 0.6 |
| `wet2` (no exchange of retained water) | 8.3 | 150 | 0.053 / 0.12 | 5.5 | 8.7 | 0.6 | 0.1 |
| `slide0` (no options of the stability test) | does not consolidate into a dam (1.3) | — | — | 1.4 | 0.7 | 12.9 | 0.0 |
| `noflow0` (judged under a dense mixture) | does not consolidate into a dam (4.5) | — | — | 3.5 | 1.0 | 10.6 | 0.0 |
| `dmax15` (`slide_dmax` = 1.5 m) | 7.7 | 190 | 0.049 / 0.11 | 6.3 | 6.9 | 0.2 | 1.6 |
| `g5` (5 m grid) | 8.4 | 155 | 0.085 / 0.11 | 5.1 | 5.3 | 4.4 | 0.2 |

Values at 28 minutes (17.5 minutes after the failure). The dam height is the largest height of the long
profile of the main river (lowest point across the valley) above the original bed. The length and the face
slopes are measured from the crest to where the height is one tenth of that of the crest (in `dmax15` the
part upstream of the crest is flat, so the upstream slope comes out small).

- **Pore-water treatment**: In the base case (`f_dbwet = 3`) the failed mass flows out with all the water of
  the soil layer (drainable and retained), and takes up the same proportion of water from the flow when it
  deposits. In `wet2` and `wet0` the failed mass carries only the drainable water and is denser
  (concentration 0.78; 0.62 in the base case). In `wet2` more sediment stays in the tributary valley
  (87,000 m³) and the dam is 5.1 m lower. In `wet0` the deposit takes no water from the flow, so it spreads
  flatter and longer (220 m long, faces 0.039 and 0.086) and the dam is 4.3 m lower. The dam height sets the
  lake volume, so the pore-water treatment changes even the size of the later breach.
- **Options of the stability test**: In `slide0`, without the four options, the deposited sediment is
  fluidised again and again and does not become terrain; at 28 minutes 129,000 m³ is still moving sediment
  (the river is blocked, but the mass does not consolidate into a dam; the rise that has become terrain is
  1.3 m). This is because without the options the slope-stability test uses the formula that assumes
  slope-parallel seepage, which estimates the safety factor of a submerged slope at about half its value, and
  fluidises a thick deposit down to its base at once ("Options of the slope-stability test" in the
  [explanation of debris flows and slope failures](../../../docs/en/users_guide/massflow.md#options-of-the-slope-stability-test)).
  In `noflow0`, where only `f_slide_noflow`, the option that skips cells under a dense mixture, is set to 0, no
  dam forms either (106,000 m³ is still moving at 28 minutes): the bed under the flow is judged and fluidised,
  and the dense sediment that cannot move returns to the bed, saturates and is fluidised again, over and over.
- **Upper limit of the judged and mobilized depth**: With `slide_dmax` set to 1.5 m, half the thickness of the
  colluvium (`dmax15`; the initial saturation is raised to 0.9035 so that the failure occurs at the same time),
  the failure takes place in two stages, the lower layer failing after the upper layer has flowed away, and
  the dam is only 7.7 m high. The 16,000 m³ left on the slope is a deposit that settled again at the foot of
  the slope (median thickness 3.0 m, with cells thicker than the original layer; safety factor 1 or more).
  A `slide_dmax` shallower than the layer that is to fail delays the failure and lowers the dam (§4 of the
  same explanation).
- **Grid spacing**: With the 5 m grid (`g5`) the deposited sediment is fluidised again and again; at
  28 minutes 44,000 m³ is still moving in the tributary valley and on the dam, and the dam is only 8.4 m high.
  `slide_dmax` (3 m) is 0.6 times the grid spacing, so the step left by mobilizing one cell brings down the
  saturated neighbouring cell (§4 of the same explanation). At 0.3 times the grid spacing, 1.5 m, the
  repetition stops, but the failure takes place in two stages as in `dmax15`, and the dam was 6.5 m high
  (developer.md §130.16, in Japanese). With a thick soil layer and a fine grid, no setting builds the same dam
  as the base case. The numbers of this example are those of the 10 m grid.

### Ponding: size of the lake, grain size of the sediment, drain pipe

![ponding](figs/fill.svg)

(a) Water level just upstream of the dam (x = 800 m); thick bars are the crest elevations, dashed lines the
second half computed as a continuation. (b) The dam at the end of the first half (the time of the save): height
of the long profile of the main river (lowest point across the valley) above the original bed. (c) Discharge
at the village (solid) and just below the dam (dashed) with and without the drain pipe (the vertical axis is
logarithmic above 10 m³/s).

| Case | Basin floor width (m) | Grain size of the sediment | Dam height (m) | Crest elevation (m) | Lake volume up to the crest (10⁴ m³) | Time of the save (min) | Lake level − crest at the save (m) |
|---|---|---|---|---|---|---|---|
| `fill_small` | none (gorge, 40 m) | 3 cm | 13.4 | 65.49 | 19.7 | 80 | −0.50 |
| `base` | 150 | 3 cm | 13.4 | 65.50 | 49.0 | 200 | −0.18 |
| `fill_large` | 300 | 3 cm | 13.2 | 65.26 | 84.8 | 365 | +0.15 |
| `fill_d10` | 150 | 10 cm | 13.4 | 65.54 | 49.0 | 200 | −0.18 |
| `fill_mix10` | 150 | 1, 5, 40 cm (mean 10 cm) | 13.4 | 65.54 | 49.1 | 200 | −0.19 |

- **Size of the lake**: The width of the basin changes only the terrain upstream of the dam, so the dam is
  almost the same (13.2–13.4 m high) and the lake volume up to the crest becomes 197,000, 490,000 and
  848,000 m³. The time to fill the lake is set by lake volume ÷ inflow, and the water level reaches the crest at
  about 88, 207 and 357 minutes. The first half is saved at 80 minutes for the gorge-only terrain (0.5 m below
  the crest) and at 365 minutes for the wide basin (the level is 0.15 m above the crest; the overflow has started
  to run down the downstream face, but it has eroded no more than 5 cm and has not reached the foot of the dam,
  below which the discharge is 0.003 m³/s), and the second half continues from there with the same settings.
- **Grain size and range of grain sizes**: With a grain size of 10 cm the dam hardly changes (13.4 m high; the
  deposit in the main river at 28 minutes is 78,000 m³, against 77,000 m³ with 3 cm). In the tributary valley the
  sediment comes to rest later (8,000 m³ is still moving at 28 minutes; 2,000 m³ with 3 cm), but the amount left
  there at the end of the first half, 69,000 m³, is almost the same as the 70,000 m³ with 3 cm. `fill_mix10`,
  with a range of 1, 5 and 40 cm (mean 10 cm), builds almost the same dam as the single size of 10 cm (13.4 m
  high, 80,000 m³ in the main river). The debris-flow laws are computed with the representative size
  (`db_d50` = 10 cm), and the
  composition by size class is only carried along, so the way the sediment flows and deposits does not change
  with the range of sizes. The surface of the dam also keeps the composition of the material (class fractions
  0.50, 0.30 and 0.20; mean grain size 10.0 cm). The range of sizes matters when the river flow coarsens the
  surface after the breach ("A graded dam and the coarsening after the breach" in [breach.md](breach.md)).
- **Drain pipe (`drain`)**: The culvert starts to carry water at 45 minutes, when the lake level exceeds the
  inlet invert (59.5 m). The discharge grows as the level rises, and at 270 minutes 38 m³/s (96 % of the
  inflow) flows at a level of 62.87 m, nearly in balance. The level stops 2.6 m below the crest (65.50 m), and
  the dam is neither overtopped nor breached; it stays 13.4 m high. The river at the village starts to recover
  at about 70 minutes and slowly approaches its normal discharge (20 m³/s at 110 minutes). The floodplain is not
  flooded and no house is damaged. Without the drain pipe the lake passes the crest at about 207 minutes and
  the dam is breached (the continuation of the base case in (c); [breach.md](breach.md)).

## What this model cannot represent (first half)

- **Failure**: Only the slope given a soil layer fails, and the location and size of the failure are set by
  the distribution of the soil layer. The failed mass is moved into the flow, with the water in place, at the
  update in which the safety factor falls below 1 (the sliding of the mass along a slip surface and the
  spreading of the failure over the slope are not represented).
- **Range of grain sizes**: The debris-flow laws (equilibrium concentration, rates of erosion and deposition,
  resistance) keep a single representative size `db_d50`. Combined with mixed grain sizes (`f_bedmix`;
  [mixed grain sizes](../../../docs/en/users_guide/geomorph.md#mixed-grain-sizes-f_bedmix)), the debris flow carries
  the composition by class and bed load moves class by class, but the way the debris flow runs and the way the
  dam forms do not change with the range of sizes (`fill_d10` and `fill_mix10`). Sorting within the flow (the
  gathering of boulders at the front) and the rise of the flow concentration by fine particles held in
  suspension are not represented ([explanation of debris flows](../../../docs/en/users_guide/massflow.md#coupling-with-mixed-grain-sizes-f_bedmix)).
- **Change of the properties of the deposit**: Consolidation of the deposit and the dissipation of excess pore
  pressure are not represented. The deposited dam is a saturated soil layer of porosity 0.4 from the start.
- **Rain and catchment**: The rain falls only on the tributary floor and the failure slope, and the discharge
  of the main river is constant. Floods of the main river, runoff from the valley walls and driftwood are not
  included.
- **Time scale**: Filling in a little over 3 hours is a setting chosen to keep the computation short (a small
  lake and a large inflow). Nearly 80 % of real natural dams last a day or more from formation to failure, and
  half last 10 days or more (Schuster & Costa 1986); countermeasures are taken in that time.
- **Countermeasures**: The drain pipe is a culvert that carries water only; clogging of the inlet and sediment
  in the pipe are not represented. Excavating a channel through the dam is not included (the prescribed bed
  motion that lowers the ground with time does not change the soil-layer thickness, so it cannot be combined
  with the erosion after the excavation).

The limits from the overtopping on (how the dam fails, the shape of the breach, sediment transport in gentle
reaches) are in [breach.md](breach.md).

## Notes

- **Reproducibility of the numbers**: From the overtopping on, the numbers change even when only the sixth digit of the
  inflow is changed ("Spread of the results" in [breach.md](breach.md)). The first half is stable against slight
  differences (including the rounding differences of computers and compilers). In a check run of the base case with the
  sixth digit of the rain intensity changed (80.0001 mm/h; not among the cases of the example), the dam height (13.4 m)
  and the crest elevation (65.50 m) are the same, and the volumes deposited in the main river and the tributary at 28
  minutes differ by at most 1 %. The thickness of the deposit differs by up to 1.7 m at single places.
- **Messages at the end of a run**: `slide min Fs = …, fluidized cells = …`, `angle-of-repose avalanching moved
  …` and `fluvial supply limiter … fired`, printed at the end, are cumulative counts and amounts. A thin deposit
  left on steep bedrock stops, returns to the bed, becomes saturated by rain or flowing water and is mobilized
  again, repeatedly, so the cumulative number of mobilizations is far larger than the number of cells of the
  failure slope (500). Look at the soil-thickness output (`Sd`) for the size of the failure.
- **The values are schematic**: The terrain, soil layer, rain and discharge were chosen so that the whole chain
  fits in a short computation. For a real site, decide the failure conditions (thickness, saturation and
  strength of the soil layer) and the properties of the sediment against records and surveys.

## Starting points for sensitivity experiments

- **Timing and size of the failure**: `gw_sat0` (initial saturation), the rain intensity (`prval`), and in
  `make_init.py` the thickness of the colluvium `DS` and the size of the slope `LS`, `WS`. The amount of
  sediment decides the height of the dam.
- **How the dam forms**: `f_dbwet`, `slide_dmax`, the options of the slope-stability test, the grain size
  `db_d50` ("How the dam forms" above).
- **Lake volume**: the terrain variants `GEOMS` in `make_init.py` (basin floor width `wb`) and the main-river
  discharge `Q_BASE`. Put the save times (`T_SAVE`, `T_SAVE_SMALL`, `T_SAVE_LARGE`) before the start of the
  overtopping (the time at which the lake is full can be estimated as lake volume ÷ inflow).
- **Countermeasures**: the cross-section `CULV_B`, `CULV_D` and the invert `CULV_RISE` of the drain pipe (smaller
  values only delay the overtopping instead of preventing it).
- **Range of grain sizes**: `MIX10` in `make_init.py` (sizes and fractions of the classes, thickness of the
  exchange layer).
- The starting points for the second half (the breach) are in [breach.md](breach.md). The terrain of the
  village (such as the width of the low-water channel `WC`) is terrain of the first half, so changing it means
  computing again from the first half.

## References

English titles of works published in Japanese are translations made for this page, not the published
English titles.

- Ishikawa, Y., Irasawa, M., Kuang, S. (1992): Prediction of the flood caused by the breach of a natural dam
  and countermeasures. Shin-Sabo (Journal of the Japan Society of Erosion Control Engineering), 45(1), 14–23
  (in Japanese).
- PWRI (Public Works Research Institute) (2008): Manual for monitoring natural dams (draft). Technical Note
  of PWRI No. 4121 (in Japanese).
- Schuster, R. L., Costa, J. E. (1986): A perspective on landslide dams. In: Landslide Dams: Processes, Risk,
  and Mitigation, American Society of Civil Engineers, 1–20. (From the abstract.)
- Takahashi, T., Nakagawa, H. (1991): Prediction of stony debris flow induced by severe rainfall. Shin-Sabo,
  44(3), 12–19 (in Japanese).
