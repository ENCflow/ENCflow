# debris_dam — from a rain-triggered slope failure to a debris flow, and the formation of a natural dam and its lake (first half)

English mirror of examples/debris_dam/README.md

[日本語](../README.md) · Second half: [overtopping, breach and the flood downstream (breach.md)](breach.md)

Heavy rain makes a slope fail; the failed mass becomes a debris flow, runs down a valley and blocks a river,
forming a natural dam (landslide dam). Water ponds upstream, and when the flow that overtops the dam erodes
and breaches it, the stored water becomes a flood that strikes the reach downstream. This example connects,
in continued computations, the onset of the failure by rain infiltration, the debris flow, the blockage, the
ponding, the overtopping, the breach and the damage to the houses of a village downstream. The computations
and the documents are split into a first half and a second half.

- **First half (this document)**: from the start of the rain until the lake approaches the dam crest (200
  minutes in the base case). It shows how the failure, the debris flow and the blockage proceed, what decides
  the height and shape of the dam (treatment of the pore water, options of the slope-stability test, judged
  depth, grid spacing), and how the size of the lake, the grain size of the sediment and a drain pipe change
  the ponding. The final state is saved.
- **Second half ([breach.md](breach.md))**: starting from the saved state of the first half, the time is
  continued and the overtopping, the breach, the flood downstream and the damage to the houses are computed.
  The dam shape is not prescribed: the dam built by the debris flow in the first half is breached as it is.
  The conditions that make a breach rapid (lake volume, inflow, grain size, laws that carry the sediment) are
  compared and set against what is known about real natural dams; computations with slightly different
  inflows show the spread of the results, and a dam with a range of grain sizes shows the coarsening after
  the breach.

The values are schematic, chosen to make the phenomena easy to see; this is not a reproduction of a
particular disaster.

**Contents**

- [What happens at real natural dams (formation)](#what-happens-at-real-natural-dams-formation)
- [Mechanisms needed for the reproduction](#mechanisms-needed-for-the-reproduction)
- [Geometry and settings](#geometry-and-settings)
- [How the first and second halves are connected](#how-the-first-and-second-halves-are-connected)
- [Cases](#cases)
- [How to run](#how-to-run)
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
| The overflow erodes the dam and carries the sediment downstream (second half) | Erosion law for a saturated deposit, equilibrium concentration on gentle slopes (bedload-like collective flow), bed load, angle-of-repose avalanching of the breach walls | `f_dbimm = 1`, `db_immexp = 2`, `f_fluvial = 1`, `f_repose = 1` |
| The flood sweeps houses away (second half) | Destruction of houses by the load (h + (1 + s) hs) V², and their debris | `fn_bldgdebris` (`f_bdcrit = 2`), `fn_gv` |
| The range of grain sizes of the sediment, and the coarsening of the surface by the river flow (armouring) | Mixed grain sizes (size classes × an exchange layer and a substrate); bed load is carried class by class, and the debris flow carries the composition by class | `f_bedmix = 1`, `bmix_d`, `bmix_frac0`, `bmix_la` (the cases with graded sediment) |

The failure, the debris flow and the erosion of the dam happen one after another inside the same sediment
computation (`f_debris`); the laws are not switched on the way, and neither the shape of the dam nor the time
of the breach is prescribed (only the runs of the 3 hours after the breach switch the configuration through save
and restore; [breach.md](breach.md)). The equations and the basis of the default values are in the
[explanation of debris flows and slope failures](../../../docs/en/users_guide/massflow.md) of the users guide.

## Geometry and settings

![setup](figs/setup.png)

Top: terrain (contours every 20 m). Red = the failure slope with the colluvium, dashed blue = rain area, blue
dots = houses, vertical bars = discharge lines, dotted purple = drain pipe (case drain), dashed blue line in the
basin = edge of the valley floor of the widened basin (case fill_large). Bottom left: long profile of the main
river. Bottom right: long profile of the tributary and the failure slope (numbers are slopes).

- **Domain and grid**: 3,000 m × 800 m, grid spacing 10 m (300 × 80 cells), time step 0.1 s. x points down
  the main river.
- **Main river**: bed slope 0.02. A gorge with a 40 m wide floor (walls at 35°); 40 m³/s enters at the
  upstream end (normal depth 0.47 m). Upstream of the junction, at x = 150–780 m, the valley floor widens to
  the north into a basin (floor 150 m wide), where the blocked water ponds. The downstream end is a free
  outflow. The cases comparing the size of the lake use terrain with a basin floor 300 m wide (`fill_large`)
  and terrain without the basin, the gorge only (`fill_small`).
- **Tributary and failure slope**: The tributary joins from the north at x = 900 m. Its floor is 20 m wide
  and its slope increases from 0.20 at the junction to 0.40 at the valley head. Above the head, a slope of
  0.40 (21.8°; 200 m wide × 250 m long) carries 3 m of colluvium (150,000 m³). Only this is a soil layer;
  everything else is non-erodible bedrock (deposited sediment is erodible).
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
- **Debris flow and erosion of the dam**: the stony type of Takahashi & Nakagawa (1991). Grain size 3 cm,
  internal friction angle 35°, erosion coefficient δe = 0.0007 (default; Takahashi's general value),
  deposition coefficient δd = 0.5 (the value the paper applied to Horadani). Gentle slopes use the
  equilibrium concentration of the bedload-like collective flow, 6.7c∞² (Takahashi, Nakagawa & Yamashiki
  1991). Bed load (Ashida & Michiue 1972) is combined, with an effective-shear ratio of 0.6 (the ratio of the
  grain roughness, 0.027–0.031 (from the reference resistance of Rickenmann & Recking 2011), to the channel
  roughness, 0.04, raised to the power 1.5; "Combination with bed load", §3 of the same explanation).
- **Village**: downstream of x = 2,100 m. A low-water channel 20 m wide and 1.2 m deep (96 m³/s bankfull) and
  a floodplain 150 m wide on the north bank (1 m higher 100 m away from the bank). The houses are 70 buildings
  (one building is 20 m × 10 m, 2 cells) in four rows 25, 55, 85 and 115 m from the bank (building porosity
  0.5; house stock at the default, 0.3 m³/m²). They start to fail at a load (h + (1 + s) hs) V² of 1 m³/s²,
  and the destructible fraction becomes 1 at 4 m³/s² (the guide values for "debris flows and flood flows
  striking a village" in [house destruction and debris](../../../docs/en/users_guide/bldgdebris.md) of the
  users guide). The damage to the village is examined in the second half ([breach.md](breach.md)).
- **Output**: maps every 2 minutes (bil; every 10 minutes in the runs of the 3 hours after the breach);
  probes and discharge lines every 10 seconds.

## How the first and second halves are connected

The first-half cases from which a second-half case starts save their final state (`f_state_save = 1`; saved
in `save_<case>/`, the directory given by `dir_save`). A second-half case reads that save as its initial
condition (`f_state_restore = 2`) and continues the computation from the time of the save (`t0`). The save
holds the terrain (ground elevation including deposition and erosion), the thickness of the soil layer, the
water depth and discharge, the moving sediment, the subsurface storage and the state of the house damage, so
the second half starts from the last state of the first half as it is. There is no need to place a dam at
the start: the dam built by the debris flow is overtopped and breached as it is.

- In the second half, the inflow, the choice and coefficients of the sediment laws, the output and so on can
  be changed. The terrain, the grid and the layout of the houses are those of the first half (comparisons of
  the size of the lake or the grain size of the sediment are computed from the first half).
- The time series of the rain and the inflow are read again at the time of the continuation (the rain stops
  at 60 minutes, so no rain falls in the second half). Continued with the same settings, the run gives the
  same results as a run that is not stopped (the base case computed without stopping up to 270 minutes and
  `breach` continued from the save at 200 minutes agree bit for bit in the terrain, water depth, sediment,
  damage ratio of the houses and the discharge time series). Maximum-value outputs such as the maximum flow
  depth are counted afresh from the start of the second half.
- The second-half cases that save their own state (`breach_d10cm`, `breach_mix10`; the starting points of the
  runs of the 3 hours after the breach) first copy `save_<source>/` to `save_<case>/` so that the save of the
  source is not overwritten (`make` copies it).

## Cases

`param.txt` (the base case of the first half, `base`) is the annotated template, and `make_init.py` writes
`param_<case>.txt` of the other cases by replacing lines (replaced lines carry the note "基本ケースは …", i.e.
the value of the base case, and the second-half cases get an added line `f_state_restore = 2`).

| Half | Case | Difference from the base case | Computed times |
|---|---|---|---|
| First | `base` | — (from the heavy rain to the ponding; the state at 200 min is saved) | 0–200 min |
| | `drain` | drain pipe (a culvert 4 m wide × 3 m high; inlet at x = 600 m, outlet at x = 1,200 m, inverts 1.5 m above the bed); confirms up to 270 min that the dam is not overtopped | 0–270 min |
| | `wet0` | no pore-water entrainment (`f_dbwet = 0`, `f_dbunsat = 0`; no water is exchanged with the bed in erosion and deposition) | 0–30 min |
| | `wet2` | no exchange of retained water (`f_dbwet = 2`; only the drainable water is exchanged) | 0–30 min |
| | `slide0` | none of the four options of the stability test | 0–30 min |
| | `noflow0` | cells under a dense mixture are also judged (`f_slide_noflow = 0`) | 0–30 min |
| | `dmax15` | `slide_dmax` = 1.5 m (half the thickness of the colluvium; the initial saturation is set to 0.9035 so that the failure occurs at the same time) | 0–30 min |
| | `g5` | grid spacing 5 m | 0–30 min |
| | `fill_small` | terrain without the basin, the gorge only (small lake); saved | 0–80 min |
| | `fill_large` | basin floor 300 m wide (large lake); saved | 0–365 min |
| | `fill_d10` | grain size 10 cm (`db_d50`, `fluv_d50`); saved | 0–200 min |
| | `fill_mix10` | the 10 cm sediment split into three size classes of 1, 5 and 40 cm (fractions 0.50, 0.30 and 0.20; exchange layer 0.4 m thick) (`f_bedmix = 1`); saved | 0–200 min |
| Second | `breach` | continuation of `base` | 200–270 min |
| | `breach_m1`, `breach_eps`, `breach_p1` | only the inflow of `breach` is changed to 39.6, 40.0001 and 40.4 m³/s (spread of the results) | 200–270 min |
| | `breach_q20`, `breach_q80` | the inflow is switched to 20 and 80 m³/s at 200 min | 200–300 min, 200–260 min |
| | `breach_nofluv` | bed load is not combined (`f_fluvial = 0`) | 200–300 min |
| | `breach_imm0` | no equilibrium concentration for gentle slopes (`f_dbimm = 0`) | 200–270 min |
| | `breach_delte` | erosion coefficient δe = 0.0001 (the value Takahashi & Nakagawa applied to Horadani) | 200–300 min |
| | `breach_small`, `breach_large` | continuations of `fill_small` and `fill_large` | 80–150 min, 365–460 min |
| | `breach_d10cm`, `breach_mix10` | continuations of `fill_d10` and `fill_mix10`; the state at 300 min is saved | 200–300 min |
| | `breach_mix10_sel2` | continuation of `fill_mix10` with the erosion by the debris-flow law limited to the movable size classes (`f_dbsel = 2`) | 200–360 min |
| | `after_one`, `after_mix` | from the final states of `breach_d10cm` and `breach_mix10`, the main-river discharge of 40 m³/s keeps running without the debris-flow model and the slope-stability test (bed load only) | 300–480 min |

## How to run

```bash
cd examples/debris_dam
make                                # links, and the inputs, settings and dependencies of all cases (make_init.py)
OMP_NUM_THREADS=1 make -j4 run      # compute the 28 cases, one thread per case, four at a time
python3 plot_results.py             # figs/*.png and tables (argument en writes the English version to en/figs/; setup.png can be drawn before the computation)
```

A second-half case starts after the first-half case it continues has finished (`make_init.py` writes the
dependencies to `deps.mk`). `make form` computes only the 12 first-half cases, and `make breach` the 16
second-half cases (and the first-half cases they need, if those have not been computed). For a single case,
run `./encflow param.txt` (the base case of the first half) and then `./encflow param_breach.txt` (its second
half).

## Results

### The chain (base case)

![sequence](figs/sequence.png)

Six times, from the basin to the failure slope (yellow = colluvium, red = moving sediment, brown = deposit,
blue = water).

![time series](figs/series.png)

(a) Saturation and safety factor of the colluvium before the failure. (b) Where the sediment goes (bulk
volume). (c) Water level just upstream of the dam and the elevation of the dam crest. (d) Discharge. The dashed
vertical line marks the time at which the failed mass reaches the junction. In (c) and (d), the thin lines
beyond 200 minutes (grey band) are the second half computed as a continuation ([breach.md](breach.md)).

1. **Rain infiltration and failure (0–11 min)**: Rain infiltrates and the saturation of the colluvium rises
   from 0.83 to 0.852 in 10 minutes. At 10.5 minutes the safety factor falls below 1 and 494 of the 500 cells
   with a soil layer fail within 30 seconds.
2. **Debris flow (11–14 min)**: The failed mass (bulk volume 148,000 m³) flows out with the water it contains
   and runs down the tributary valley at up to 22 m/s (when the front passes, the flow depth is 5–7 m in the
   middle of the valley and up to 15 m at the junction). The front reaches the junction about 30 seconds after
   the failure.
3. **Blockage (until 16 min)**: The debris flow fills the valley of the main river and stops; the deposit is
   more than 10 m thick at 12 minutes. By 16 minutes a dam 13.4 m high (crest elevation 65.46 m) has formed (at
   28 minutes 75,000 m³ lies in the main river and 72,000 m³ in the tributary valley). The dam is a triangle
   180 m long along the river (x = 825–1,005 m), and the mean slope of its faces (from the crest to where the
   height above the original bed is one tenth of that of the crest) is 0.13 on both the upstream and the
   downstream side. The crest is higher on the tributary side (3.5 m higher at the foot of the valley wall),
   and the three cells on the opposite side (30 m wide) are nearly flat, within 0.4 m of each other. The
   discharge just below the dam drops to 1 m³/s at 14 minutes, and the river at the village dwindles (half
   the discharge at 20 minutes, 3 m³/s at 30 minutes, less than 1 m³/s at 40 minutes).
4. **Ponding (16–200 min)**: The 40 m³/s of the main river ponds in the basin upstream, and by 200 minutes the
   water level has risen to 0.15 m below the crest (the lake volume up to the crest is 486,000 m³). Meanwhile
   the shape of the dam hardly changes (between 50 and 100 minutes, while rain water from the tributary runs
   down the downstream face, the deposit at the toe extends about 20 m downstream), and the river downstream
   stays dry (the water depth in the low-water channel of the village falls from 0.71 m to 0.01 m). The first
   half saves its state here. The lake level passes the crest at about 206 minutes; the overtopping and the
   breach are computed as a continuation in the second half ([breach.md](breach.md)).

### How the dam forms (pore-water treatment, options of the stability test, judged depth, grid spacing)

![how the dam forms](figs/formation.png)

(a) Long profile of the main river at 28 minutes. (b) Deposit thickness.

| Case | Dam height (m) | Dam length (along the river; m) | Face slopes: upstream / downstream | Deposit in the main river (10⁴ m³) | Deposit in the tributary (10⁴ m³) | Sediment still moving (10⁴ m³) | Colluvium left on the slope (10⁴ m³) |
|---|---|---|---|---|---|---|---|
| `base` | 13.4 | 180 | 0.13 / 0.13 | 7.5 | 7.2 | 0.1 | 0.1 |
| `wet0` (no pore-water entrainment) | 9.2 | 230 | 0.071 / 0.083 | 7.7 | 6.5 | 0.2 | 0.6 |
| `wet2` (no exchange of retained water) | 8.6 | 150 | 0.074 / 0.11 | 5.5 | 8.7 | 0.6 | 0.2 |
| `slide0` (no options of the stability test) | does not consolidate into a dam (3.6) | — | — | 2.6 | 2.1 | 10.3 | 0.1 |
| `noflow0` (judged under a dense mixture) | does not consolidate into a dam (4.1) | — | — | 2.4 | 1.0 | 11.6 | 0.0 |
| `dmax15` (`slide_dmax` = 1.5 m) | 7.8 | 170 | 0.029 / 0.11 | 6.0 | 7.0 | 0.2 | 1.8 |
| `g5` (5 m grid) | 9.1 | 130 | 0.12 / 0.14 | 4.9 | 5.2 | 4.6 | 0.2 |

Values at 28 minutes (17.5 minutes after the failure). The dam height is the largest height of the long
profile of the main river (lowest point across the valley) above the original bed. The length and the face
slopes are measured from the crest to where the height is one tenth of that of the crest (in `dmax15` the
part upstream of the crest is flat, so the upstream slope comes out small).

- **Pore-water treatment**: In the base case (`f_dbwet = 3`) the failed mass flows out with all the water of
  the soil layer (drainable and retained), and takes up the same proportion of water from the flow when it
  deposits. In `wet2` and `wet0` the failed mass carries only the drainable water and is denser
  (concentration 0.78; 0.62 in the base case). In `wet2` more sediment stays in the tributary valley
  (87,000 m³) and the dam is 4.8 m lower. In `wet0` the deposit takes no water from the flow, so it spreads
  flatter and longer (230 m long, faces 0.071 and 0.083) and the dam is 4.2 m lower. The dam height sets the
  lake volume, so the pore-water treatment changes even the size of the later breach.
- **Options of the stability test**: In `slide0`, without the four options, the deposited sediment is
  fluidised again and again and does not become terrain; at 28 minutes 103,000 m³ is still moving sediment
  (the river is blocked, but the mass does not consolidate into a dam; the rise that has become terrain is
  3.6 m). This is because without the options the slope-stability test uses the formula that assumes
  slope-parallel seepage, which estimates the safety factor of a submerged slope at about half its value, and
  fluidises a thick deposit down to its base at once ("Options of the slope-stability test" in the
  [explanation of debris flows and slope failures](../../../docs/en/users_guide/massflow.md#options-of-the-slope-stability-test)).
  In `noflow0`, where only `f_slide_noflow`, the option that skips cells under a dense mixture, is set to 0, no
  dam forms either (116,000 m³ is still moving at 28 minutes): the bed under the flow is judged and fluidised,
  and the dense sediment that cannot move returns to the bed, saturates and is fluidised again, over and over.
- **Upper limit of the judged and mobilized depth**: With `slide_dmax` set to 1.5 m, half the thickness of the
  colluvium (`dmax15`; the initial saturation is raised to 0.9035 so that the failure occurs at the same time),
  the failure takes place in two stages, the lower layer failing after the upper layer has flowed away, and
  the dam is only 7.8 m high. The 18,000 m³ left on the slope is a deposit that settled again at the foot of
  the slope (median thickness 2.9 m, with cells thicker than the original layer; safety factor 1 or more).
  A `slide_dmax` shallower than the layer that is to fail delays the failure and lowers the dam (§4 of the
  same explanation).
- **Grid spacing**: With the 5 m grid (`g5`) the deposited sediment is fluidised again and again; at
  28 minutes 46,000 m³ is still moving in the tributary valley and on the dam, and the dam is only 9.1 m high.
  `slide_dmax` (3 m) is 0.6 times the grid spacing, so the step left by mobilizing one cell brings down the
  saturated neighbouring cell (§4 of the same explanation). At 0.3 times the grid spacing, 1.5 m, the
  repetition stops, but the failure takes place in two stages as in `dmax15`, and the dam was 6.5 m high
  (developer.md §130.16, in Japanese). With a thick soil layer and a fine grid, no setting builds the same dam
  as the base case. The numbers of this example are those of the 10 m grid.

### Ponding: size of the lake, grain size of the sediment, drain pipe

![ponding](figs/fill.png)

(a) Water level just upstream of the dam (x = 800 m); thick bars are the crest elevations, dashed lines the
second half computed as a continuation. (b) The dam at the end of the first half (the time of the save): height
of the long profile of the main river (lowest point across the valley) above the original bed. (c) Discharge
at the village (solid) and just below the dam (dashed) with and without the drain pipe (the vertical axis is
logarithmic above 10 m³/s).

| Case | Basin floor width (m) | Grain size of the sediment | Dam height (m) | Crest elevation (m) | Lake volume up to the crest (10⁴ m³) | Time of the save (min) | Lake level − crest at the save (m) |
|---|---|---|---|---|---|---|---|
| `fill_small` | none (gorge, 40 m) | 3 cm | 13.4 | 65.48 | 19.6 | 80 | −0.50 |
| `base` | 150 | 3 cm | 13.4 | 65.46 | 48.6 | 200 | −0.15 |
| `fill_large` | 300 | 3 cm | 13.3 | 65.36 | 86.4 | 365 | +0.05 |
| `fill_d10` | 150 | 10 cm | 13.4 | 65.55 | 49.1 | 200 | −0.18 |
| `fill_mix10` | 150 | 1, 5, 40 cm (mean 10 cm) | 13.5 | 65.62 | 49.7 | 200 | −0.24 |

- **Size of the lake**: The width of the basin changes only the terrain upstream of the dam, so the dam is
  almost the same (13.3–13.4 m high) and the lake volume up to the crest becomes 196,000, 486,000 and
  864,000 m³. The time to fill the lake is set by lake volume ÷ inflow, and the water level reaches the crest at
  about 87, 206 and 361 minutes. The first half is saved at 80 minutes for the gorge-only terrain (0.5 m below
  the crest) and at 365 minutes for the wide basin (just after the level has passed the lowest point of the
  crest by 5 cm; the overflow has not yet come out below the dam, where the discharge is 0.003 m³/s), and the
  second half continues from there with the same settings.
- **Grain size and range of grain sizes**: With a grain size of 10 cm the dam height hardly changes (13.4 m).
  Slightly more sediment deposits in the main river (79,000 m³ at 28 minutes; 75,000 m³ with 3 cm) and less
  stays in the tributary valley (64,000 m³; 72,000 m³ with 3 cm). `fill_mix10`, with a range of 1, 5 and 40 cm
  (mean 10 cm), builds almost the same dam as the single size of 10 cm (13.5 m high, 79,000 m³ in the main
  river). The debris-flow laws are computed with the representative size (`db_d50` = 10 cm), and the
  composition by size class is only carried along, so the way the sediment flows and deposits does not change
  with the range of sizes. The surface of the dam also keeps the composition of the material (class fractions
  0.50, 0.30 and 0.20; mean grain size 10.0 cm). The range of sizes matters when the river flow coarsens the
  surface after the breach ("A graded dam and the coarsening after the breach" in [breach.md](breach.md)).
- **Drain pipe (`drain`)**: The culvert starts to carry water at 45 minutes, when the lake level exceeds the
  inlet invert (59.5 m). The discharge grows as the level rises, and at 270 minutes 38 m³/s (96 % of the
  inflow) flows at a level of 62.87 m, nearly in balance. The level stops 2.6 m below the crest (65.46 m), and
  the dam is neither overtopped nor breached; it stays 13.4 m high. The river at the village starts to recover
  after 70 minutes and slowly approaches its normal discharge (20 m³/s at 110 minutes). The floodplain is not
  flooded and no house is damaged. Without the drain pipe the lake passes the crest at about 206 minutes and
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

- **Computing time**: With one thread per case and four cases at a time, all 28 cases take a little over
  5 hours (20 hours in total). In the first half, the base case (200 min) takes 54 minutes, the drain pipe
  (270 min) 1 hour 14 minutes, the wide basin (365 min) 1 hour 48 minutes, the graded sediment 1 hour 20 minutes,
  and the 30-minute computations of how the dam forms 7–8 minutes each (1 hour 4 minutes on the 5 m grid). The
  second half is in [breach.md](breach.md). The output totals about 1.5 GB (`make clean` removes it).
- **Reproducibility of the numbers**: The numbers from the overtopping on change when only the sixth digit of
  the inflow is changed ("Spread of the results" in [breach.md](breach.md)). How the numbers of the failure, the
  debris flow and the blockage of the first half respond to such slight differences (including rounding
  differences between computers or compilers) is not compared in this example.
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

- Ashida, K., Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial
  streams. Proceedings of JSCE, 206, 59–69 (in Japanese).
- Ishikawa, Y., Irasawa, M., Kuang, S. (1992): Prediction of the flood caused by the breach of a natural dam
  and countermeasures. Shin-Sabo (Journal of the Japan Society of Erosion Control Engineering), 45(1), 14–23
  (in Japanese).
- PWRI (Public Works Research Institute) (2008): Manual for monitoring natural dams (draft). Technical Note
  of PWRI No. 4121 (in Japanese).
- Rickenmann, D., Recking, A. (2011): Evaluation of flow resistance in gravel-bed rivers through a large
  field data set. Water Resources Research, 47, W07538.
- Schuster, R. L., Costa, J. E. (1986): A perspective on landslide dams. In: Landslide Dams: Processes, Risk,
  and Mitigation, American Society of Civil Engineers, 1–20. (From the abstract.)
- Takahashi, T., Nakagawa, H. (1991): Prediction of stony debris flow induced by severe rainfall. Shin-Sabo,
  44(3), 12–19 (in Japanese).
- Takahashi, T., Nakagawa, H., Yamashiki, Y. (1991): Formation and erosion of debris fans composed of
  sediment mixtures. Annuals of the Disaster Prevention Research Institute, Kyoto University, 34 B-2,
  355–372 (in Japanese).
