# debris_dam — from a rain-triggered slope failure to a natural dam, its breach and the flood downstream

English mirror of examples/debris_dam/README.md

[日本語](../README.md)

Heavy rain makes a slope fail; the failed mass becomes a debris flow, runs down a valley and blocks a river, forming a
natural dam (landslide dam). Water ponds upstream, and when the flow that overtops the dam erodes and breaches it, the
stored water becomes a flood that strikes the reach downstream. This example connects, in continued computations, the
onset of the failure by rain infiltration, the debris flow, the blockage, the ponding, the overtopping, the breach and the
damage to the houses of a village downstream. Neither the shape of the dam nor the time of the breach is prescribed: the dam
built by the debris flow in the first half is overtopped and breached as it is in the second half.

This page gives the contents of the computations and their main results. The figures, the comparisons of conditions and the
limits are explained in detail on two pages, [First half: formation of the natural dam and ponding](formation.md) and
[Second half: overtopping, breach and the flood downstream](breach.md).

The values are schematic, chosen to make the phenomena easy to see; this is not a reproduction of a particular disaster.

![from the rain to the damaged houses](figs/chain.webp)

The base case as a whole. (a) Maps at four times. (b) Crest of the dam and water level just upstream of it; discharge just
below the dam and at the village. The black numbered circles mark the times of the maps in (a). (c) Periods in which each
process was at work. The numbers in parentheses give the order of computation within one time step, as in Fig. 6 of
[Overview of ENCflow](../../../docs/en/users_guide/overview.md#step) in the users guide.

**Summary of the results**

| | [First half: formation of the natural dam and ponding](formation.md) | [Second half: overtopping, breach and the flood downstream](breach.md) |
|---|---|---|
| Phenomena | Rain infiltration, slope failure, debris flow, blockage, ponding | Overtopping, erosion and breach of the dam, flood downstream, damage to houses, coarsening after the breach |
| Computed times (base case) | 0–200 min | 200–270 min |
| Base result | The slope fails 10.5 minutes after the start of the rain, and a natural dam 13.4 m high has formed by 16 minutes. At 200 minutes the lake has risen to 0.18 m below the crest | Eight minutes after the start of overtopping the discharge reaches 483 m³/s (12 times the inflow). In the village 1.5 km downstream, the two rows of houses nearest the river are destroyed |
| Under other conditions | With other treatments of the pore water, options of the slope-stability test or grid spacings, the dam is only 7.7–9.1 m high or does not form. With a drain pipe there is neither overtopping nor breach | The peak is 307–713 m³/s for other lake volumes, 223 m³/s for a grain size of 10 cm, and 407–607 m³/s with other laws for the sediment carried in gentle reaches |
| How far the results can be trusted | On the 5 m grid no setting builds the same dam as on the 10 m grid. The height of the dam stays the same when the sixth digit of the rain intensity is changed | Changing the inflow by ±1 % leaves the peak at 472–483 m³/s. It is 0.5–1.4 times an empirical formula (Costa 1988), but the formulas differ from one another by a factor of 4–8 |

**Contents**

- [First half: formation of the natural dam and ponding](#first-half-formation-of-the-natural-dam-and-ponding)
- [Second half: overtopping, breach and the flood downstream](#second-half-overtopping-breach-and-the-flood-downstream)
- [Common settings](#common-settings)
- [How the first and second halves are connected](#how-the-first-and-second-halves-are-connected)
- [Cases](#cases)
- [How to run](#how-to-run)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)
- [Related pages](#related-pages)

## First half: formation of the natural dam and ponding

![sequence](figs/sequence.webp)

Six times, from the basin to the failure slope (yellow = colluvium, red = moving sediment, brown = deposit, blue = water).

- **Rain makes the slope fail, and the failed mass becomes a debris flow**: rain of 80 mm/h infiltrates the colluvium of the
  slope, which fails after 10.5 minutes. The 149,000 m³ of sediment, still holding its water, runs down the tributary valley
  at up to 22 m/s and reaches the main river about 30 seconds later.
- **It blocks the river and becomes a natural dam**: the sediment fills the valley of the main river and stops, and by 16
  minutes a dam 13.4 m high has formed. The 40 m³/s of the river pond in the basin upstream, and at 200 minutes the water has
  risen to 0.18 m below the crest (the lake volume up to the crest is 490,000 m³). The time to fill the lake is set by lake
  volume ÷ inflow.
- **The height of the dam changes with the treatment of the pore water and the settings of the slope-stability test**: with
  other ways of counting the water that the failed soil takes with it, the dam is 8.3–9.1 m high. With the depth judged at one
  time set to half the soil layer, it is 7.7 m. Without the settings meant for submerged slopes and thick deposits, the
  deposited sediment is fluidised again and again and does not consolidate into a dam. The height of the dam sets the lake
  volume, so it changes even the size of the flood in the second half.
- **A drain pipe can prevent the overtopping**: with a culvert connecting the upstream and downstream sides of the dam, the
  lake level stops 2.6 m below the crest, and the dam is neither overtopped nor breached.

Details: [formation.md](formation.md), which also compares the size of the lake, the grain size of the sediment and its
range, and the grid spacing.

## Second half: overtopping, breach and the flood downstream

![time series of the breach](figs/hydro.svg)

(a) Water level just upstream of the dam and the elevation of the dam crest (the highest point of the lowest points across
the valley). (b) Discharge. The dashed vertical line marks the start of overtopping.

- **Once overtopping starts, the breach develops within minutes**: the lake level passes the crest at about 207 minutes. The
  flow gathers in the lowest part of the crest and erodes the dam there, and that part becomes the breach. The crest is
  lowered by nearly 5 m in 6 minutes, and 8 minutes after the start of overtopping (216 min) the discharge reaches 483 m³/s,
  12 times the inflow. After the peak the discharge drops for some tens of seconds each time a wall of the breach fails and
  blocks it for a moment.
- **The houses near the river are destroyed first**: at the village 1.5 km downstream, the flood peaks at 460 m³/s ten and a
  half minutes after the start of overtopping. The rows of houses 25 m and 55 m from the bank are destroyed, the row at 85 m
  has a mean damage ratio of 0.10, and the row at 115 m is undamaged.
- **The larger the lake, the more rapid the breach; coarser sediment makes it slower**: with lake volumes of 197,000, 490,000
  and 848,000 m³ the peak is 307, 483 and 713 m³/s. With a grain size of 10 cm instead of 3 cm it falls to 223 m³/s and comes
  later. The inflow has a smaller effect: between 20 and 80 m³/s the peak is 438–566 m³/s.
- **The choice of the formulas alone changes the peak by a factor of 1.5**: with other laws for the sediment carried in
  gentle reaches, the same dam gives 407–607 m³/s. The empirical formulas also differ from one another by a factor of 4–8, so
  the computation is better suited to comparing conditions than to predicting a single value.
- **After the breach, the erosion stops where coarse gravel is left**: in a dam of mixed grain sizes of 1, 5 and 40 cm, the
  finer sediment is carried away first and the surface coarsens, and the lowering of the breach stops at 0.1 m. With the
  single size of 10 cm, the breach is still falling 4 hours after the breach.

Details: [breach.md](breach.md), which also covers the correspondence with what is known about real natural dams, the spread
of the results and the comparison with empirical formulas.

## Common settings

![setup](figs/setup.webp)

Top: terrain (contours every 20 m). Red = the failure slope with the colluvium, dashed blue = rain area, blue dots = houses,
vertical bars = discharge lines, dotted purple = drain pipe (case drain), dashed blue line in the basin = edge of the valley
floor of the widened basin (case fill_large). Bottom left: long profile of the main river. Bottom right: long profile of the
tributary and the failure slope (numbers are slopes).

- **Domain and grid**: 3,000 m × 800 m, grid spacing 10 m (300 × 80 cells), time step 0.1 s. x points down the main river.
- **Main river**: bed slope 0.02. A gorge with a 40 m wide floor (walls at 35°); 40 m³/s enters at the upstream end (normal
  depth 0.47 m). Upstream of the junction, at x = 150–780 m, the valley floor widens to the north into a basin (floor 150 m
  wide), where the blocked water ponds. The downstream end is a free outflow. The cases comparing the size of the lake use
  terrain with a basin floor 300 m wide (`fill_large`) and terrain without the basin, the gorge only (`fill_small`).
- **Tributary and failure slope**: the tributary joins from the north at x = 900 m. Its floor is 20 m wide and its slope
  increases from 0.20 at the junction to 0.40 at the valley head. Above the head, a slope of 0.40 (21.8°; 200 m wide × 250 m
  long) carries 3 m of colluvium (150,000 m³). Only this is a soil layer; everything else is non-erodible bedrock (deposited
  sediment is erodible).
- **Rain and failure**: 80 mm/h of rain for 60 minutes on the tributary floor and the failure slope. The water in the soil
  layer and the failure condition are on the [page of the first half](formation.md#settings).
- **Debris flow and erosion of the dam**: the stony type of Takahashi & Nakagawa (1991). Grain size 3 cm, internal friction
  angle 35°, erosion coefficient δe = 0.0007 (default; Takahashi's general value), deposition coefficient δd = 0.5 (the value
  the paper applied to Horadani). Gentle slopes use the equilibrium concentration of the bedload-like collective flow, 6.7c∞²
  (Takahashi, Nakagawa & Yamashiki 1991). Bed load (Ashida & Michiue 1972) is combined, with an effective-shear ratio of 0.6
  (the ratio of the grain roughness, 0.027–0.031 (from the reference resistance of Rickenmann & Recking 2011), to the channel
  roughness, 0.04, raised to the power 1.5; "Combination with bed load", §3 of the
  [explanation of debris flows and slope failures](../../../docs/en/users_guide/massflow.md) in the users guide). The direction of
  the bed load includes the bed-slope term (`fluv_slope = 1`).
- **Village**: on the north bank downstream of x = 2,100 m, 70 houses stand in four rows 25, 55, 85 and 115 m from the bank.
  The details of the low-water channel, the floodplain and the houses are on the
  [page of the second half](breach.md#settings).
- **Output**: maps every 2 minutes (bil; every 10 minutes in the runs of the 3 hours after the breach); probes and discharge
  lines every 10 seconds.

The failure, the debris flow and the erosion of the dam happen one after another inside the same sediment computation
(`f_debris`); the laws are not switched on the way, and neither the shape of the dam nor the time of the breach is prescribed
(only the runs of the 3 hours after the breach switch the configuration through save and restore; [breach.md](breach.md)).
The tables of real phenomena and the ENCflow settings that represent them are on the pages of the
[first half](formation.md#mechanisms-needed-for-the-reproduction) and the
[second half](breach.md#mechanisms-needed-for-the-reproduction), and the equations and the basis of the default values are in
the [explanation of debris flows and slope failures](../../../docs/en/users_guide/massflow.md) of the users guide.

## How the first and second halves are connected

The first-half cases from which a second-half case starts save their final state (`f_state_save = 1`; saved
in `save_<case>/`, the directory given by `dir_save`). A second-half case reads that save as its initial
condition (`f_state_restore = 2`) and continues the computation from the time of the save (`t0`). The save
holds the terrain (ground elevation including deposition and erosion), the soil depth, the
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
python3 plot_results.py             # the figures (figs/) and tables (argument en writes the English version to en/figs/; setup.webp can be drawn before the computation)
python3 plot_chain.py               # the figure of the whole sequence, figs/chain.webp (argument en: English version; uses only the cases base and breach)
```

A second-half case starts after the first-half case it continues has finished (`make_init.py` writes the
dependencies to `deps.mk`). `make form` computes only the 12 first-half cases, and `make breach` the 16
second-half cases (and the first-half cases they need, if those have not been computed). For a single case,
run `./encflow param.txt` (the base case of the first half) and then `./encflow param_breach.txt` (its second
half).

The computing time, with the default build, one thread per case and four cases at a time (4 cores of an Intel Xeon at
2.1 GHz), is about 3.5 hours for all 28 cases (13 hours in total). In the first half, the base case (200 min) takes about
1 hour, the drain pipe (270 min) 1 hour 10 minutes, the wide basin (365 min) 1 hour 20 minutes, the graded sediment
50 minutes, and the 30-minute computations of how the dam forms 7–8 minutes each (17 minutes for `dmax15`, 50 minutes on the
5 m grid). Each of the 16 cases of the second half takes 13–50 minutes. The output totals about 1.5 GB (`make clean`
removes it).

## What it cannot do, and the limits of accuracy

- **The debris-flow laws use one representative grain size**: even combined with mixed grain sizes, the range of sizes acts
  only on the bed load and the coarsening of the surface. The rise of the flow concentration by fine particles held in
  suspension and the gathering of boulders at the front of the flow are not represented.
- **Laws that carry the sediment in gentle reaches**: the law of the bedload-like collective flow and a bed-load formula are
  added together, and there is no formula that joins the two regimes. The choice of laws changes the peak discharge of the
  breach by a factor of 1.5.
- **Dependence on the grid spacing**: the numbers of this example are those of the 10 m grid. On the 5 m grid no setting
  builds the same dam, and the breach cannot be narrower than the grid spacing.
- **The dam is breached only by overtopping erosion**: the failure caused by seepage progressing through the dam (piping) and
  deep slips are not represented.
- **The time scale is short**: filling in a little over 3 hours is a setting chosen to keep the computation short. Nearly 80 %
  of real natural dams last a day or more from formation to failure (Schuster & Costa 1986).

The reasons, and the other limits, are given in the
[limits of the first half](formation.md#what-this-model-cannot-represent-first-half) and the
[limits of the second half](breach.md#what-this-model-cannot-represent-second-half).

## Related pages

- [Overview of ENCflow](../../../docs/en/users_guide/overview.md) (primer: how many processes are connected in one computation,
  explained with the figure of this example)
- [Slope failures and debris flows](../../../docs/en/users_guide/debris_flow.md) (primer: how a failure turns into a debris flow, and where landslide dams fit in)
- [debris_fan](../../debris_fan/en/README.md) — a debris flow from a slope failure down a valley to a residential area on the
  fan; the grid spacing, and the dependence on the direction of the valley.
- [debris_fan_flume](../../debris_fan_flume/en/README.md) — comparison with a flume experiment on a fan built by a debris flow
  of mixed-size sediment.
- [breach_flume](../../breach_flume/en/README.md) — comparison with a laboratory experiment in which a sand levee fails by
  overtopping.
- Users guide: [Debris flow, slope failure and moving bed layer](../../../docs/en/users_guide/massflow.md),
  [the settings pattern for natural dams](../../../docs/en/users_guide/geomorph_applications.md#7-formation-and-breach-of-natural-dams),
  [Building destruction and debris](../../../docs/en/users_guide/bldgdebris.md),
  [Suspend and Restart](../../../docs/en/users_guide/restart.md) (continuing from a saved state).
- [Verification and validation](../../../docs/en/validation.md) — what the results of this and the other examples are compared
  with, and how well they agree.

## References

English titles of works published in Japanese are translations made for this page, not the published English titles.

- Ashida, K., Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. Proceedings
  of JSCE, 206, 59–69 (in Japanese).
- PWRI (Public Works Research Institute) (2008): Manual for monitoring natural dams (draft). Technical Note of PWRI No. 4121
  (in Japanese). (The regression of Costa 1988 is as cited in this note.)
- Rickenmann, D., Recking, A. (2011): Evaluation of flow resistance in gravel-bed rivers through a large field data set. Water
  Resources Research, 47, W07538.
- Schuster, R. L., Costa, J. E. (1986): A perspective on landslide dams. In: Landslide Dams: Processes, Risk, and Mitigation,
  American Society of Civil Engineers, 1–20. (From the abstract.)
- Takahashi, T., Nakagawa, H. (1991): Prediction of stony debris flow induced by severe rainfall. Shin-Sabo, 44(3), 12–19 (in
  Japanese).
- Takahashi, T., Nakagawa, H., Yamashiki, Y. (1991): Formation and erosion of debris fans composed of sediment mixtures.
  Annuals of the Disaster Prevention Research Institute, Kyoto University, 34 B-2, 355–372 (in Japanese).
