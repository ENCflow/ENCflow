# mesa — formation of mesas and buttes with a cap rock (parallel retreat of cliffs, benches, rockfall and talus)

> English mirror of examples/mesa/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This example reproduces how a plateau in which a hard cap rock covers soft layers shrinks by
cliff retreat into a mesa → butte → pinnacle and disappears, with
[dry-slope erosion](../../../docs/en/users_guide/geomorph.md#dry-slope-erosion-f_splash)
(f_splash) and erodibility factors of horizontal strata (`spl_strata`). A plateau with a cap rock
is compared with a plateau without strata; the supplements compare whether a hard bed partway
down the cliff makes a step (bench), the saturation of the hollow amplification (`spl_ksat`), and
how the rules of rockfall and talus
([f_rockfall](../../../docs/en/users_guide/geomorph.md#rockfall-and-talus-f_rockfall)) change the
shape and retreat of the cliffs. The values are schematic, chosen to make the phenomena visible,
and do not reproduce a particular landform. The figures of the results have Japanese labels
(shared with the Japanese version).

The erosion law of dry-slope erosion is an **original formulation** by the ENCflow developer and
has not been published as a paper (see "Mechanisms needed for the reproduction" in
[badland](../../badland/en/README.md)).

**Contents**

- [What happens in real mesas and buttes](#what-happens-in-real-mesas-and-buttes)
- [Mechanisms needed for the reproduction](#mechanisms-needed-for-the-reproduction)
- [Geometry and settings](#geometry-and-settings)
- [How to run](#how-to-run)
- [Results](#results)
- [Supplement 1: does a bench appear with a thicker, harder intermediate bed?](#supplement-1-does-a-bench-appear-with-a-thicker-harder-intermediate-bed)
- [Supplement 2: do vertical cliffs and a bench coexist with saturated amplification (spl_ksat)?](#supplement-2-do-vertical-cliffs-and-a-bench-coexist-with-saturated-amplification-spl_ksat)
- [Supplement 3: adding rockfall and talus (f_rockfall)](#supplement-3-adding-rockfall-and-talus-f_rockfall)
- [What this model cannot represent (differences from the real phenomenon)](#what-this-model-cannot-represent-differences-from-the-real-phenomenon)
- [Notes](#notes)
- [Starting points for sensitivity experiments](#starting-points-for-sensitivity-experiments)

## What happens in real mesas and buttes

- **The cap rock protects a flat top**: on a plateau where a hard bed among horizontal strata
  (sandstone, conglomerate, lava and the like) covers soft beds (mudstone, shale and the like),
  the hard bed protects the top from erosion, and a flat top with steep cliffs forms (the mesas
  and buttes of Monument Valley on the Colorado Plateau, USA, are typical).
- **The cliffs retreat while staying steep**: the soft bed below the cliff erodes faster and
  undercuts the cap rock, and the cap rock, having lost its support, cracks and falls. Repeating
  this, the cliff retreats while keeping its steep form (parallel retreat).
- **Plateau → mesa → butte → pinnacle**: the plateau shrinks by cliff retreat into a mesa (wider
  than tall), a butte (narrower than tall) and a thin pinnacle, and disappears once it loses its
  cap rock.
- **Talus protects the foot**: the fallen debris forms talus at the foot of the cliff and covers
  the soft slope below. Blocks fallen from the cap rock govern the form of the slope and how long
  the landform survives (Glade et al. 2017).
- **Steps (benches)**: a hard bed partway down the cliff makes a flat step on its top, and the cliff
  becomes two-tiered.

How cliffs retreat is explained from the beginning in the primer
[Erosion of slopes and landforms over long times](../../../docs/en/users_guide/landscape.md#cliff).

## Mechanisms needed for the reproduction

![Schematic of the mechanisms](figs/mechanism.png)

Schematic. (a) Retreat of a mesa cliff: the cap rock protects the flat top, the soft bed erodes
faster and undercuts the cap rock, and the cap rock, having lost its support, falls. The debris
forms talus that covers the foot. (b) A plateau shrinks to a mesa → butte → pinnacle and
disappears. (c) Rules of rockfall and talus: a raster (grid) cannot hold overhangs, so collapse is
approximated by rules on the heights of columns (cells) (from the left: drop to the neighbouring
cell, drop to the lowest point within a disc, protection of a face whose foot is covered by
talus, undercutting of a soft foot).

| Real phenomenon | Mechanism in the model | Setting |
|---|---|---|
| A hard cap rock covers soft beds | Erodibility factors of horizontal strata (cap 0.05, soft beds 1). The bed is set by the elevation, and the bed below is exposed as the surface erodes | `spl_strata` |
| The cliff edge erodes and retreats | Dry-slope erosion. The edge cells face a steep cliff, so the slope S is large and they erode even with a factor of 0.05 | `f_splash`, `spl_*` |
| The foot of the cliff (a hollow) erodes faster | Hollow amplification $`1 + c_b\kappa`$; to bound it, saturate it with an effective curvature | `spl_cb`, `spl_ksat` |
| A hard bed partway down the cliff makes a step | Factor of the intermediate hard bed | `spl_strata` |
| The cap rock falls and the debris becomes talus protecting the foot | Rockfall and talus: drops exceeding the critical height H_c collapse and accumulate as talus (thickness ht). Dry erosion on cells covered by talus is multiplied by rf_ftalus | `f_rockfall`, `rf_hc`, `rf_rc`, `rf_phi`, `rf_ftalus` |
| A face whose foot is covered by talus is not eroded | Support scheme | `rf_fface` |
| A soft foot is undercut and the cap rock falls | Collapse by undercutting: a column falls when its foot, softer than the column, loses u_c | `rf_uc` |
| Soil movement at the foot | Weak creep (linear diffusion) | `f_creep`, `creep_d = 3×10⁻⁷` |
| No overland flow occurs | All infiltrates (Green-Ampt 36 mm/h > rain 10 mm/h) | `f_gwvertical = 2` |

A raster cannot hold overhangs, so in the main case the cliff retreat is represented by "edge cells
eroding with a steep slope (S ≈ cliff height / Δx)", not by the mechanics of a collapsing cap rock.
Supplement 3, which adds rockfall and talus, approximates collapse by rules on the heights of
columns (cells) and compares how the rules change the shape of the cliffs and what controls their
retreat.

## Geometry and settings

![Settings](figs/setup.png)

Upper left: initial terrain (dashed = position of the section). Lower left: section through the
centres of the two plateaus. Middle: positions and factors of the hard beds (main case cap,
bench2 used by most supplements, uc_cap). Right: summary of the settings.

200 m × 100 m, Δx = 1 m (200 × 100 cells). Two plateaus 20 m high stand on a plain (z = 0 = base
level of erosion): a mesa of radius 30 m and a butte candidate of radius 12 m (edges tanθ = 2 ≈ 63°,
white noise ±0.5 m on the edge positions, fixed seed).

- **Strata (main case)**: the top 3 m (z ≥ 17 m) is the cap rock (factor 0.05), an intermediate
  hard bed lies at z = 8 to 10 m (factor 0.3), and the rest is soft (factor 1). The control has no
  strata. The soil is 100 m thick over the whole plateau (the hardness of the rock is given by the
  strata factors).
- **Rain and infiltration**: uniform 10 mm/h, all infiltrates (no surface flow).
- **Dry-slope erosion**: the same coefficients as badland_round ($`k_r`$ = 2×10⁻⁴, $`k_t`$ = 0.05,
  $`h`$ = 1.5, $`c_b`$ = 32 m, ℓ = 2 m). Weak creep D = 3×10⁻⁷ m²/s is added (soil movement at the
  foot).
- **Time**: dt = 2 s; the landform is updated every 2 s with morfac = 500. 48 hours = T_geo
  8.6×10⁷ s. Z is written every 4 hours (T_geo 7.2×10⁶ s). About 8 to 9 minutes per case (14 to 16
  minutes for the rc, face and uc series, which use the window version; 30 to 40 seconds for Δx = 4 m).

| Series | Cases (param_<name>.txt) | Content |
|---|---|---|
| Main case | cap / nocap | with cap rock (top 3 m factor 0.05, z = 8–10 m factor 0.3) / no strata |
| Supplement 1: intermediate hard bed | bench / bench2 / bench3 | intermediate hard bed z = 6–10 m, factor 0.05 / z = 5–10 m, factor 0.02 / bench2 without hollow amplification (spl_cb = 0) |
| Supplement 2: saturation of amplification | sat2 / sat | bench2 with spl_ksat = 0.2 / 0.05 (amplification capped at 7.4× / 2.6×) |
| Supplement 3: collapse (step rule) | rock2 / rock4 / rock3 / rock5, rock | bench2 with collapse (drop to the neighbouring cell > H_c = 4 m). Talus erodibility 0.1 / 0.02 / 0.02 + κ_s 0.2 / 0.005 + κ_s 0.2; rock is 0.3 |
| Supplement 3: Δx = 4 m | dx4 / dx4_rock / dx4_rock2 | the terrain of bench2 with Δx = 4 m. No collapse / H_c = 6 m, talus 0.1 / 0.01 |
| Supplement 3: window version | rc / rc2, dx4_rc / dx4_rc2 | drop within a disc (radius r_c = 8 m) > H_c = 15 m. Talus 0.1 / 0.01 + κ_s 0.2 (Δx = 1 m / 4 m) |
| Supplement 3: support scheme | face / face2 / face3, face4 / face5 | rc2 with the support scheme (rf_fface = 0). Talus 0.01 / 0.1 / 0.3; face4 and face5 have H_c = 8 m, talus 0.01 / 0.1 |
| Supplement 3: undercutting | uc / uc2 / uc3 | face with undercutting u_c = 0.5 m. Talus 0.1 / 0.3 / 1 |
| Supplement 3: options for both | uc_cap / uc_slow | cap rock of uc2 made 7 m (z ≥ 13 m) / talus of uc at 0.03× and the run doubled (T_geo 1.7×10⁸ s) |

## How to run

```
cd examples/mesa
make                                         # link to the executable and inputs (make_terrain.py writes z.txt)
make run                                     # main cases cap and nocap (8 min each)
python3 plot_setup.py                        # figs/mechanism.png, setup.png (does not use the results)
python3 plot_results.py | tee analysis.txt   # figs/maps.png, sections.png, series.png and the tables
make bench                                   # supplement 1 (bench, bench2, bench3)
python3 plot_results.py bench                # figs/maps_bench.png, sections_bench.png (also uses cap)
make sat                                     # supplement 2 (sat, sat2; also uses bench2 and bench3)
python3 plot_results.py sat                  # figs/maps_sat.png, sections_sat.png
make rock                                    # supplement 3, step rule (rock to rock5)
python3 plot_results.py rock                 # tables (tables of rock and rock2: python3 plot_results.py rock4)
make dx4                                     # supplement 3, Δx = 4 m (5 cases using z_dx4.txt; 30 to 40 s each)
python3 plot_results.py dx4                  # tables (tables of the window version: python3 plot_results.py dx4rc)
make rc                                      # supplement 3, window version (rc, rc2)
python3 plot_results.py rc                   # figs/talus_rc.png and tables
make face                                    # supplement 3, support scheme (face to face5)
python3 plot_results.py face                 # tables (tables for H_c = 8 m: python3 plot_results.py face8)
make uc                                      # supplement 3, undercutting and the options (uc to uc3, uc_cap; uc_slow about 30 min)
python3 plot_results.py uc                   # tables (tables of the options: python3 plot_results.py ucx)
python3 plot_results.py rf                   # figs/sections_rf.svg (comparison figure of supplement 3; uses the results of the five series above)
```

The cases used for comparison in the figures (bench2, rc2, face and so on) are computed by the
targets before each series. Besides the azimuthally averaged measures, the tables (standard output)
of the supplementary series give the shape in the section (y = 50 m), namely the edge of the cap rock, the step,
the lower cliff and the apron, and the directional bias of the outline of the cap rock (largest radius along the
axes and the diagonals). Only the figures shown here are drawn. To draw the others as well (maps,
sections, series and talus of each series), add the argument `all`
(`python3 plot_results.py face all` and so on). With the argument `en` the figures are drawn with
English labels into en/figs/ (`python3 plot_setup.py en`, `python3 plot_results.py [series] en`).

## Results

![Evolution of the terrain](figs/maps.png)

Top: with cap rock, bottom: no strata. Shaded relief at T_geo = 0, 7.2×10⁶, 1.4×10⁷, 2.2×10⁷ s
(red line = contour z = 17 m at the base of the cap rock = outline of where the cap rock remains).

![Evolution of the section](figs/sections.png)

Evolution of the section through the centres of the two plateaus (y = 50 m) (grey bands = cap rock
and intermediate hard bed).

![Shrinking of the plateau surface and height of the top](figs/series.png)

Left: equivalent radius √(A/π) of the plateau surface (z ≥ 17 m) (a straight line = parallel
retreat). Right: height of the top.

Budget check: no surface flow, groundwater storage 0.48 m = cumulative rain, loss of surface
volume = sediment that left the domain ÷ 0.6 (both cases).

| Time T_geo (s) | 0 | 7.2×10⁶ | 1.4×10⁷ | 2.2×10⁷ | 2.9×10⁷ |
|---|---|---|---|---|---|
| With cap R₀ = 30 m: equivalent radius of the plateau surface (z ≥ 17 m) (m) / height of the top (m) | 31.5 / 20 | 27.2 / 20 | 18.6 / 20 | 6.4 / 20 | 0 / 10.3 |
| With cap R₀ = 12 m | 13.6 / 20 | 10.1 / 20 | 5.2 / 20 | 0 / 15.2 | 0 / 5.3 |
| No strata R₀ = 30 m | 31.5 / 20 | 17.9 / 20 | 0 / 13.4 | 0 / 5.3 | 0 / 3.5 |
| No strata R₀ = 12 m | 13.6 / 20 | 4.7 / 20 | 0 / 5.6 | 0 / 2.9 | 0 / 2.1 |

- **With cap rock**: the plateau surface stays flat at 20 m, and the edge retreats as a nearly
  vertical cliff (a mesa). The small plateau becomes an isolated hill (butte) of radius 5 m at
  1.4×10⁷ s, loses its cap rock at 2.2×10⁷ s, becomes a pinnacle and disappears. On the large
  plateau, after 1.4×10⁷ s the edge is cut into amphitheatres by the hollow feedback, and by
  2.2×10⁷ s the remnant of the cap rock is dissected into finger-like ridges. The initial rate of
  retreat is 4 to 5 m / 7.2×10⁶ s (≈ 6×10⁻⁷ m/s; S^1.5 erosion of the edge cells × factor 0.05).
- **No strata**: by 7.2×10⁶ s the edge is already deeply cut into a star shape, and neither a flat
  top nor vertical cliffs are kept. By 1.4×10⁷ s the plateau surface has disappeared, dissected
  into radial ridges.
- The intermediate hard bed (z = 8 to 10 m, factor 0.3) does not become a step (the soft beds go
  down to the base level at once, so a bed 2 m thick with a factor of 0.3 does not remain within
  the cliff). Supplement 1 is the contrast with a thicker, harder bed.

## Supplement 1: does a bench appear with a thicker, harder intermediate bed?

| Case | Intermediate hard bed | spl_cb | Retreat rate of the large plateau (R₀ = 30 m) (m/s) | Height of the top of the large plateau (m) (T_geo 4.3×10⁷ s) |
|---|---|---|---|---|
| cap | z = 8–10 m, factor 0.3 | 32 | 1.2×10⁻⁶ (accelerating; dissected at 2.2×10⁷ s) | 2.6 |
| bench | z = 6–10 m, factor 0.05 | 32 | 5.1×10⁻⁷ (linear) | 20 |
| bench2 | z = 5–10 m, factor 0.02 | 32 | 3.3×10⁻⁷ (linear) | 20 |
| bench3 | z = 5–10 m, factor 0.02 | 0 | 1.9×10⁻⁷ (linear) | 20 |

![Sections with the intermediate hard bed](figs/sections_bench.png)

![Terrain with the intermediate hard bed](figs/maps_bench.png)

Radial width (m) occupied by each elevation band on the azimuthally averaged profile (large
plateau) (T_geo = 4.3×10⁷ s):

| Case | Cap 17–20 | Soft 10.5–17 | Top of hard bed 9.5–10.5 | Hard bed 5–9.5 | Foot 1–5 |
|---|---|---|---|---|---|
| bench | 10 | 2 | 0 | 2 | 2 |
| bench2 | 19 | 2 | 0 | 1 | 2 |
| bench3 | 22 | 7 | 1 | 4 | 5 |

- **A thick, hard intermediate bed alone does not give a wide bench** (bench, bench2). The top of
  the hard bed appears only as a one-cell step (shoulder), and the cliff remains a single steep
  scarp from 20 m to 0 m over a horizontal distance of 4 to 5 m. The cause is the hollow
  amplification (spl_cb = 32): the foot of the upper cliff = the top of the hard bed is a hollow
  (κ > 0), so the edge of the hard bed is eroded by the amplification (κ ≈ S/ℓ makes 1 + c_b κ
  exceed 100), and the step disappears as soon as it forms. The convex edge of the cap rock is not
  amplified, so the upper and lower cliffs retreat at almost the same rate and the width of the
  step does not grow.
- However, the intermediate hard bed **makes the mesa last longer**. The soft bed goes down only
  from just below the cap rock to the top of the hard bed, so the drop at the edge of the cap rock
  falls from 20 m to 10 m, the S^1.5 erosion of the edge cells decreases, and the retreat becomes
  linear and 2 to 4 times slower; the amphitheatre-like notches of the edge (cap at 1.4×10⁷ s) do
  not occur either. At 4.3×10⁷ s the large plateau still keeps a flat top (20 m; cap: 2.6 m), and by
  then the small plateau has gone from a butte to a pinnacle.
- **Switching off the hollow amplification (bench3, spl_cb = 0) gives a bench**. A shoulder several
  metres wide runs all around at the top of the hard bed, z ≈ 10 m (the band of the hard bed 5 to
  9.5 m is 4 m wide, the soft band 10.5 to 17 m is 7 m), and in plan view the contours split into two
  bundles: a two-tiered mesa (upper cliff + shoulder + lower slope). In exchange, the cliff relaxes
  to a slope of about 45° (without amplification a steep scarp is smoothed by S^1.5) and is no longer
  a vertical wall. "Vertical cliffs" and "a wide bench" cannot both be had just by switching the
  amplification (spl_cb) on or off.

Equivalent radius of the plateau surface (z ≥ 17 m) (m) / top height (m) late in the run (tables of
`python3 plot_results.py bench`):

| Case | Plateau | 4.3×10⁷ s | 5.8×10⁷ s | 7.2×10⁷ s | 8.6×10⁷ s |
|---|---|---|---|---|---|
| bench | large (R₀ = 30 m) | 11.0 / 20 | 3.0 / 19.7 | 0 / 7.8 | 0 / 2.3 |
| bench2 | large | 18.7 / 20 | 13.7 / 20 | 8.8 / 20 | 4.0 / 19.6 |
| bench3 | large | 22.5 / 20 | 20.1 / 20 | 17.4 / 20 | 15.1 / 20 |
| bench | small (R₀ = 12 m) | 0 / 6.5 | 0 / 1.6 | 0 / 0.9 | 0 / 0.7 |
| bench2 | small | 0 / 14.3 | 0 / 8.2 | 0 / 2.2 | 0 / 1.0 |
| bench3 | small | 3.2 / 18.7 | 0 / 14.3 | 0 / 12.0 | 0 / 10.8 |

- **Late in the run the large plateau of bench also loses its cap rock.** The edge of the large
  plateau retreats linearly to the end (5.1×10⁻⁷ m/s in bench), and in bench the area where cap rock
  remains disappears between 5.8×10⁷ and 6.5×10⁷ s. After that the hill without cap rock is lowered
  quickly (11.8 m at 6.5×10⁷ s, 2.3 m at 8.6×10⁷ s). bench2, which retreats more slowly, keeps its
  top (19.6 m) even at 8.6×10⁷ s, and in bench3 a plateau with an equivalent radius of 15 m remains.
  The small plateau goes down to about 1 m after losing its cap rock in bench and bench2, but in
  bench3 its top stays near the top of the intermediate hard bed (z = 10 m; 10.8 m at 8.6×10⁷ s).

## Supplement 2: do vertical cliffs and a bench coexist with saturated amplification (spl_ksat)?

`spl_ksat`, which replaces κ in the hollow amplification $`1 + c_b\kappa`$ by the effective curvature
$`\tilde\kappa = \kappa/(1 + \kappa/\kappa_s)`$, is added to the bench2 set-up, capping the
amplification at 2.6 times (κ_s = 0.05) and 7.4 times (κ_s = 0.2) (over 100 times without
saturation; no amplification = bench3).

![Sections with saturated amplification](figs/sections_sat.png)

![Terrain with saturated amplification](figs/maps_sat.png)

| Case | Cap on amplification | Area within ±0.5 m of the top of the hard bed (m²) (T_geo 4.3×10⁷ / 8.6×10⁷ s) | Mean angle of the upper cliff (1.4×10⁷ / 4.3×10⁷ / 6.5×10⁷ s) | Retreat rate of the large plateau (m/s) |
|---|---|---|---|---|
| bench2 (no saturation) | 161 | 70 / 32 | 65° / 73° / 73° | 3.3×10⁻⁷ |
| sat2 (κ_s = 0.2) | 7.4 | 143 / 111 | 58° / 52° / 58° | 2.3×10⁻⁷ |
| sat (κ_s = 0.05) | 2.6 | 282 / 359 | 58° / 52° / 43° | 2.3×10⁻⁷ |
| bench3 (no amplification) | 1 | 311 / 416 | 58° / 43° / 43° | 1.9×10⁻⁷ |

(Angle of the upper cliff = drop of 6.5 m of the soft bed 10.5 to 17 m ÷ horizontal width on the
azimuthally averaged profile.)

- **With saturation a step remains**. With κ_s = 0.05 a shoulder 2 to 4 m wide runs all around at the
  top of the hard bed, z ≈ 10 m, making a two-tiered mesa (the step area is about 90 % of that without
  amplification); with κ_s = 0.2 the shoulder is narrow, 1 to 2 m. The width of the step can be
  controlled continuously by the cap on the factor.
- **The cliff angle eases by that much**. Against 73° without saturation (65° at 1.4×10⁷ s), the angle is 52 to 58°
  for κ_s = 0.2, 58° → 43° for κ_s = 0.05 and 43° without amplification. In this erosion law,
  the amplification at the foot of the cliff (a hollow) is also the mechanism that keeps the cliff
  steep (erosion of the foot = in place of undercutting), so suppressing the amplification leaves a
  step but relaxes the cliff.
- **How far they coexist**: κ_s = 0.2 gives "a cliff of about 60° + a step of 1 to 2 m" and κ_s =
  0.05 gives "a cliff of about 50° + a step of 2 to 4 m" at the same time; κ_s connects continuously
  between no saturation (73°, no step) and no amplification (43°, a wide step). The vertical cliffs
  of real mesas are kept by undercutting of the soft bed and collapse of the cap rock (supply of
  debris and protection by talus), so "vertical cliffs + a wide bench" need a mechanism of cliff
  collapse besides the amplification (supplement 3).

## Supplement 3: adding rockfall and talus (f_rockfall)

Collapse of the cap rock and protection by talus are added with `f_rockfall`. The part of a drop
exceeding the critical height H_c is moved from the higher to the lower side (volume conserved),
the moved part is stacked as talus of thickness ht (output Ht), and dry erosion on cells covered by
talus is reduced to rf_ftalus times ("talus erodibility" below). Talus spreads at an angle of repose
of 35°. Five schemes for judging collapse and handling talus are compared on top of the bench2 set-up
(supplement 1). The key points, the comparison figure and the table come first, and the results of
each scheme follow in the subsections.

- **No scheme makes the cliff vertical.** In the section (y = 50 m), the angle of the edge of the cap
  rock (19 → 12 m) is 38 to 60° (4.3×10⁷ and 8.6×10⁷ s) in the seven cases with collapse in the table
  below (65° and 60° without collapse).
- **The support scheme makes a steep edge with a wide step, and undercutting makes the retreat
  controlled by the removal of talus; no setting satisfies both at the same time.** The support scheme
  (H_c = 15 m) widens the step in front of the edge to up to 9 m, but the retreat of the edge does not
  depend on the talus erodibility. With undercutting the retreat depends on the talus erodibility
  (10 times the erodibility gives 1.6 times), but the edge is a bedrock slope of 37 to 50° and the step
  stays at 1 to 3 m. A thicker cap rock or slower removal of talus (the options for both) does not
  change this.
- The cause comes down to two points of the rules. (i) A falling column falls only to the height of its
  lower neighbour, so if the foot is partway down a slope, the remaining bedrock becomes a step of a
  ramp. (ii) Debris cannot stay on faces steeper than the angle of repose, so the debris of one column
  cannot cover the face and flows down to the foot.
- **The amount and the form of collapse depend on the grid.** The rule that judges the step to the
  neighbouring cell works only on a coarse grid (Δx = 4 m) where the cliff is a step of 1 or 2 cells,
  and H_c becomes a calibration quantity that changes with the grid spacing. The window version, which
  judges the drop within a disc, gives the critical gradient H_c/r_c independently of the grid, but
  whether collapse happens is decided by how steep the section made by dry erosion is, and with
  Δx = 4 m only the initial cliff collapses.

![Comparison in supplement 3: sections of a representative case of each scheme](figs/sections_rf.svg)

| Scheme | Case | Angle of the edge of the cap rock (section 19 → 12 m; 4.3×10⁷ / 8.6×10⁷ s) | Width of the step (section 12 → 10.5 m; same) | Total talus (m³, final) | Retreat rate of the edge (m/s) | Dependence of the retreat on the talus erodibility |
|---|---|---|---|---|---|---|
| No collapse (supplement 1) | bench2 | 65° / 60° | 0.7 / 0.9 m | – | 3.3×10⁻⁷ | – |
| Step rule (Δx = 1 m) | rock2 | 57° / 55° | 1.2 / 1.2 m | < 0.1 | 2.4×10⁻⁷ | none (same as rock4) |
| Step rule (Δx = 4 m) | dx4_rock | 47° / 41° | 2.7 / 2.1 m | 965 | 1.7×10⁻⁷ | none (same as dx4_rock2) |
| Window version | rc2 | 43° / 42° | 0.7 / 0.7 m | 558 | 1.3×10⁻⁷ | not compared |
| Support scheme (H_c = 15 m) | face | 60° / 47° | 5.2 / 8.9 m | 1328 | 3.1×10⁻⁷ | none (same as face2 and face3) |
| Support scheme (H_c = 8 m) | face4 | 49° / 55° | 3.7 / 7.1 m | 8849 | 1.8×10⁻⁷ | weak (face5; 10 times the erodibility gives 1.5 times) |
| Undercutting | uc2 | 41° / 38° | 2.1 / 2.5 m | 105 | 1.9×10⁻⁷ | yes (uc and uc3; 10 times the erodibility gives 1.6 times) |
| Option 1 for both (cap rock 7 m) | uc_cap | 49° / 45° | 2.1 / 1.9 m | 142 | 1.3×10⁻⁷ | not compared |

In the figure the lines are the surface at the start (dashed) and at three times (darker is later),
orange is the final talus, and gray is the cap rock and the hard intermediate bed. The horizontal and
vertical scales are the same, so the slope of a line is the angle of the cliff itself. The angles and
step widths in the table are measured in the same section as the figure, and the retreat rate is the
rate at which the equivalent radius of the plateau surface (z ≥ 17 m) of the large plateau decreases,
the same as in the tables of the subsections.

### Step rule (Δx = 1 m; the cliff is a slope 4 to 5 cells wide)

Four cases adding to the bench2 set-up (hard bed 5 to 10 m, factor 0.02, spl_cb = 32) a rule that
collapses the part of the step to the neighbouring cell exceeding H_c = 4 m (the 3 to 4 m steps at
the edge are the target; a step to a diagonal neighbour is compared with H_c·√2 = 5.7 m; with
H_c = 18 m or 6 m the steps do not reach it and nothing collapses).

| Case | Talus erodibility | κ_s | Volume moved by collapse (cumulative m³) | Total talus (m³) | Angle of the upper cliff (1.4×10⁷ / 4.3×10⁷ / 6.5×10⁷ s) | Retreat rate of the large plateau (m/s) |
|---|---|---|---|---|---|---|
| bench2 (no collapse) | – | – | – | – | 65° / 73° / 73° | 3.3×10⁻⁷ |
| rock2 | 0.1 | – | 772 | < 0.1 | 65° / 58° / 65° | 2.4×10⁻⁷ |
| rock4 | 0.02 | – | 766 | < 0.1 | 65° / 58° / 65° | 2.4×10⁻⁷ |
| rock3 | 0.02 | 0.2 | 14 | < 0.1 | 58° / 52° / 58° | 2.2×10⁻⁷ |
| rock5 | 0.005 | 0.2 | 7 | < 0.1 | 58° / 52° / 58° | 2.2×10⁻⁷ |

- **With Δx = 1 m collapse has almost no effect.** On a raster the 20 m cliff is a slope 4 to 5 cells
  wide at 58 to 73°, and collapse (step > H_c) occurs only at the steepest 1 or 2 cells. The fallen
  debris is soon eroded at the foot, and less than 0.1 m³ of talus remains. The retreat of the cliff
  continues to be carried by dry erosion (S^1.5) of the face cells, so lowering the talus erodibility
  from 0.1 to 0.02 changes nothing (rock2 and rock4). Collapse makes the cliff gentler than in bench2
  (58° / 65° at 4.3×10⁷ / 6.5×10⁷ s; 73° in bench2) and slows the retreat from 3.3 to 2.4×10⁻⁷ m/s.
- With saturated amplification κ_s = 0.2 added (rock3 and rock5), collapse hardly occurs (7 to
  14 m³), and the cliff angles and retreat rate are almost the same as in the case with saturated
  amplification alone (sat2) (58° / 52° / 58°, 2.2×10⁻⁷ m/s; 2.3×10⁻⁷ in sat2).
- rock, with talus erodibility 0.3, appears only in the tables and figures side by side with rock2
  (the figures are not shown here; `python3 plot_results.py rock4 all` draws them). After 4.3×10⁷ s
  the large plateau is cut into from its edge and
  breaks down (volume moved by collapse 1.3×10⁴ m³), and by 6.5×10⁷ s only a network of low ridges is
  left.

### Coarsening the grid (Δx = 4 m; the cliff is a step of 1 or 2 cells)

The same terrain with Δx = 4 m (8 m steps at the edge), H_c = 6 m (a step to a diagonal neighbour is
compared with H_c·√2 = 8.5 m) and talus erodibility 0.1 / 0.01.

| Case | Talus erodibility | Volume moved by collapse (m³) | Total talus (m³) (1.4×10⁷ → 8.6×10⁷ s) | Angle of the lower cliff (1.4×10⁷ / 4.3×10⁷ / 6.5×10⁷ s) | Retreat rate (m/s) |
|---|---|---|---|---|---|
| dx4 (no collapse) | – | – | – | 65° / 60° / 47° | 1.7×10⁻⁷ |
| dx4_rock | 0.1 | 7181 | 2325 → 965 | 43° / 38° / 31° | 1.7×10⁻⁷ |
| dx4_rock2 | 0.01 | 7241 | 3256 → 2989 | 43° / 35° / 31° | 1.7×10⁻⁷ |

- **When the cliff becomes a step of the grid, collapse and talus change the form.** The debris
  falling as the edge steps collapse forms a ring of talus 2 to 3 m thick around both plateaus (36 to
  44 m from the centre of the large plateau; its thickness is patchy along the steps of the grid), and the foot of the lower slope is covered by talus and
  becomes gentler (lower cliff 31 to 43°; 47 to 65° without collapse). With a talus erodibility of 0.01
  the talus hardly decreases (3256 → 2989 m³). The retreat rate of the upper cliff (edge of the cap
  rock) is the same as without collapse (1.7×10⁻⁷ m/s): the retreat is not controlled by the talus and
  is carried by dry erosion of the edge.
- Putting the two grid spacings together: the step rule, "step to the neighbouring cell > H_c", is a
  rule between cells, so it does not act on a fine grid where the cliff spans many cells, and talus
  accumulates only on a coarse grid where the cliff is a step of 1 or 2 cells (Δx ≳ cliff height /
  4). H_c becomes a calibration quantity depending on Δx, and the window version below removes this
  grid dependence of the critical height (the results still depend on the grid; next section).

### Making the critical height independent of the grid spacing (window version rf_rc)

A rule that measures the height of a free face as "the drop H_w within a disc of radius r_c" (`rf_rc`;
the largest drop to the cells within the disc and to points on the circle of radius r_c, read by
bilinear interpolation of the 4 surrounding cells; the default `rf_iso` = 2) and moves the excess of
H_w > H_c across edges steeper than the angle of repose of talus. H_c = 15 m and r_c = 8 m are given
for both Δx = 1 m and 4 m, with talus erodibility 0.1 and 0.01 (+ κ_s = 0.2).

![Talus with the window version](figs/talus_rc.png)

| Grid | Case | Collapse rule | Talus erodibility | Volume moved by collapse (m³) | Total talus (m³, final) | Angle of the upper cliff (1.4×10⁷ / 4.3×10⁷ / 6.5×10⁷ s) | Angle of the lower cliff (same) | Retreat rate (m/s) |
|---|---|---|---|---|---|---|---|---|
| Δx = 1 m | bench2 | none | – | – | – | 65° / 73° / 73° | 77° / 71° / 71° | 3.3×10⁻⁷ |
| Δx = 1 m | rock2 | step > 4 m | 0.1 | 772 | < 0.1 | 65° / 58° / 65° | 71° / 65° / 65° | 2.4×10⁻⁷ |
| Δx = 1 m | rc | disc 8 m, H_w > 15 m | 0.1 | 48544 | 289 | 52° / 52° / 47° | 77° / 77° / 77° | 2.1×10⁻⁷ |
| Δx = 1 m | rc2 | same | 0.01, κ_s 0.2 | 11741 | 558 | 58° / 52° / 52° | 60° / 65° / 65° | 1.3×10⁻⁷ |
| Δx = 4 m | dx4 | none | – | – | – | 65° / 58° / 58° | 65° / 60° / 47° | 1.7×10⁻⁷ |
| Δx = 4 m | dx4_rc | disc 8 m, H_w > 15 m | 0.1 | 1776 | 95 | 65° / 52° / 52° | 51° / 51° / 47° | 1.7×10⁻⁷ |
| Δx = 4 m | dx4_rc2 | same | 0.01, κ_s 0.2 | 1379 | 349 | 65° / 58° / 52° | 47° / 38° / 33° | 1.7×10⁻⁷ |

- **With the window version, collapse acts even with Δx = 1 m and rounds the edge of the cap rock into
  a shoulder.** The drop from the edge of the cap rock to the foot of the lower cliff (about 20 m)
  exceeds 15 m within the disc, so the edge cells keep collapsing (volume moved 49,000 m³, 60 times
  that of the step rule), and the edge becomes a convex shoulder whose drop within the disc stays
  within 15 m (in the section 19 → 12 m over a horizontal 7 m, 44 to 46°; 60 to 65° without collapse).
  The lower cliff is kept at 76 to 80° by the amplification at the base of the cliff, and no step
  remains. The retreat is slower than without collapse (2.1×10⁻⁷ m/s).
- **Talus remains only from the first collapse, around the outer edge of the plateau.** The debris of
  the initial 20 m face that collapses in the first 7×10⁶ s remains at the initial foot (39 to 42 m
  from the centre of the large plateau) as a ring up to 2 m thick; the debris of later collapses is
  eroded at the foot and hardly remains in front of the lower cliff. The total talus (rc 289 m³, rc2
  558 m³) is almost all this ring.
- **In rc2 (talus 0.01 times + κ_s = 0.2), the edge splits into two states, a shoulder that keeps
  collapsing and a step where collapse has stopped** (red line in the talus figure = z = 17 m at the
  end). In most directions collapse continues, and the edge becomes a rounded shoulder (in the section
  19 → 12 m over a horizontal 8 m, 42 to 43°) that shrinks slowly (the radius of z = 17 m at 8.6×10⁷ s,
  measured from the centre of the large plateau in 16 directions 22.5° apart, is 20.1 to 21.7 m in 12
  of them). From about 5×10⁷ s on, collapse stops on the diagonal at the upper right of the figure
  (45°), and the edge becomes the same steep step as without collapse (19 → 12 m over a horizontal
  3 m) with a step below it (top of the hard bed, 7 m wide at 8.6×10⁷ s), which retreats fast and
  cuts in to a radius of 13.6 m by 8.6×10⁷ s. The diagonal at the upper left (135°) has also begun to
  cut in, later (17.8 m). Once the step widens to about r_c, the foot of the lower cliff leaves the
  disc seen from the edge and collapse stops, so whether the drop in the disc just reaches H_c decides
  which state the edge takes. Even the disc measures the drop slightly smaller on the diagonals of a
  profile where a steep cliff lies below the shoulder, because there it reads the height of the foot
  of the cliff by interpolation (on an axisymmetric surface with this profile, about 1 % less than
  along the axes at the edge where the drop is close to H_c; on the axes the points on the circle lie
  on grid points and are not interpolated), and that difference stops collapse on the diagonals first
  (the other two diagonals also have slightly smaller radii, 20.1 and 21.0 m). The section (y = 50 m)
  passes through a shoulder that keeps collapsing, and the angles and the retreat rate in the table
  are averaged over the azimuth. Run with `rf_iso` = 1, which measures the drops to the cells of a
  square window scaled to the distance r_c (a run that is not a Makefile target; developer.md
  sec. 197.11), the same set-up stops collapse on all four diagonals, and the outline of the cap rock
  becomes a star that bulges along the grid axes (the radius of the cap rock at 8.6×10⁷ s is 22 m along
  the axes and 13 m on the diagonals).
- **With Δx = 4 m the window collapse acts only on the initial cliff.** The drop within the disc
  exceeds 15 m only at the edge of the initial cliff (gradient 2; below 15 m from 1.4×10⁷ s on, at most
  8 m at 8.6×10⁷ s). The moved volume is 1776 m³ for dx4_rc and 1379 m³ for dx4_rc2 (1/27 and 1/9 of rc
  and rc2), the talus is 95 and 349 m³, and the retreat rate is 1.7×10⁻⁷ m/s, the same as without
  collapse. With Δx = 1 m dry erosion keeps the lower cliff at 71 to 80°, so the drop in the disc at the
  edge of the cap rock keeps exceeding 15 m, but with Δx = 4 m the section made by dry erosion is gentle
  even without collapse (lower cliff 47 to 65°). The window version gives the critical gradient H_c/r_c
  independently of the grid, but whether collapse happens depends on how steep the section made by dry
  erosion is, which depends on the grid, so the amount and form of collapse change much with the grid.
- The window rule collapses faces whose drop within the disc exceeds H_c, so a steep step at the edge
  of the cap rock survives only where the step in front of it is about r_c wide and the foot of the lower
  cliff is outside the disc (the notch at the upper right of rc2). Collapse plus protection by talus alone
  cannot give "vertical cliffs + a retreat controlled by talus"; that needs another rule that makes the
  erosion of the cliff face wait for the removal of talus (the support scheme below).

### Making the erosion of the cliff face wait for the removal of talus (support scheme rf_fface)

The support scheme `rf_fface = 0` is added to the rc2 set-up (H_c = 15 m, r_c = 8 m, κ_s = 0.2): cells
whose drop steeper than the angle of repose ends at a foot covered by talus are not eroded by dry
erosion, and collapse becomes column collapse, "the column at the top of the face falls to the height
of its lower neighbour" (a column whose foot is a collapsing column waits, so the face retreats one
column at a time). Talus erodibility 0.01 / 0.1 / 0.3 (face / face2 / face3) shows whether the retreat
rate is controlled by the removal of talus. In addition, H_c = 8 m (face4 / face5; the 10 m upper cliff
above the step is also a target of column collapse) is compared.

| Case | H_c | Talus erodibility | Volume moved by collapse (m³) | Total talus (m³, final) | Area of the step (top of hard bed ±0.5 m) (m², 4.3×10⁷ / 8.6×10⁷ s) | Retreat rate of the edge (m/s) |
|---|---|---|---|---|---|---|
| bench2 (no collapse) | – | – | – | – | 70 / 32 | 3.3×10⁻⁷ |
| rc2 (window version) | 15 | 0.01 | 11741 | 558 | 73 / 135 | 1.3×10⁻⁷ |
| face | 15 | 0.01 | 13859 | 1328 | 783 / 535 | 3.1×10⁻⁷ |
| face2 | 15 | 0.1 | 13650 | 540 | 621 / 407 | 3.1×10⁻⁷ |
| face3 | 15 | 0.3 | 13341 | 44 | 415 / 292 | 3.1×10⁻⁷ |
| face4 | 8 | 0.01 | 102631 | 8849 | 683 / 1085 | 1.8×10⁻⁷ |
| face5 | 8 | 0.1 | 104151 | 4625 | 951 / 1092 | 2.8×10⁻⁷ |

- **A steep face at the edge and a wide step coexist (H_c = 15 m).** In the section (y = 50 m), the
  edge of the cap rock (19 → 12 m) is a face of 44 to 61° over a horizontal 4 to 7 m, and the step in
  front of it (top of the hard bed, z ≈ 10.5 to 12 m) widens from 2 m to 7 to 9 m while retreating in
  parallel (in the section of rc2 with the window version, the edge is a rounded shoulder with no step).
  The step area is 6 to 17 times that without collapse (4.3×10⁷ / 8.6×10⁷ s), and the azimuthally
  averaged "angle of the upper cliff" averages the step and the edge and comes out at 31 to 58°. The
  lower cliff (the hard bed and below) is 51 to 66° in the section (steeper with more erodible talus),
  with a gentle apron 1 to 2 m thick (not talus) 2 to 10 m wide at its foot (the azimuthally averaged
  "angle of the lower cliff" includes this apron and comes out at 31 to 55°).
- **However, the retreat of the edge is not controlled by the talus.** Raising the talus erodibility
  from 0.01 to 0.3 leaves the retreat rate of the edge at 3.1×10⁻⁷ m/s (almost the same as
  3.3×10⁻⁷ without collapse); only the total talus falls, 1328 → 44 m³. The drop from the edge of the
  cap rock to the step (about 8 m) is below H_c = 15 m, so column collapse acts only at first, while the
  disc reaches the lower slope (the ring of talus around the plateau), and afterwards the edge
  retreats by dry erosion (cap factor 0.05). No debris remains just below the edge (on the face of the
  step; Ht = 0 in the section), so the edge cells do not become "supported faces" and are not protected.
- **With H_c = 8 m, talus covers the lower slope and a steep edge retreats above it (face4 / face5).**
  The initial 20 m face collapses column by column in the first 7×10⁶ s, and about 9000 m³ of talus
  covers the lower slope (37 to 46 m from the centre of the large plateau) to a thickness of about 4.5 m,
  so the lower slope becomes 26 to 37°. The shape of that slope then hardly changes (in face5, erosion
  reduces the talus from 8700 to 4600 m³, but the slope keeps the same angle as in face4), the edge of the
  cap rock retreats as a steep face (19 → 12 m over a horizontal 4.5 to 6.5 m, 47 to 58°), and the step in
  front of the edge (z ≈ 10.5 to 12 m) widens to 7 m (face4) and 12 m (face5) by 8.6×10⁷ s. With talus
  erodibility 0.01 → 0.1 the retreat of the edge goes from 1.8 to 2.8×10⁻⁷ m/s, 1.5 times, a dependence
  on the talus (much weaker than proportional).
- Summary: instead of the rounded shoulder of the window version, the support scheme gives "a steep
  edge + a widening step". The retreat of the edge does not depend on the talus with H_c = 15 m and
  depends weakly on the talus erodibility with H_c = 8 m. In neither case does the edge become vertical;
  it is 44 to 61° in the section.

### Letting the talus control the retreat by collapse after undercutting (rf_uc)

A critical undercut `rf_uc = 0.5 m` is added to the face set-up (H_c = 15 m, support scheme,
κ_s = 0.2): the column at the top of a face falls when the bedrock of its foot, softer than the column
(larger strata factor), has lost 0.5 m to dry erosion since it was last buried by debris (independent
of H_c). The targets are the soft bed (1) below the cap rock (0.05) and the soft bed (1) below the
intermediate hard bed (0.02); steps between soft beds are not targets. Talus erodibility 0.1 / 0.3 / 1
(uc / uc2 / uc3) shows whether the retreat rate is controlled by the removal of talus.

| Case | Talus erodibility | Columns fallen by undercutting | Volume moved by collapse (m³) | Total talus (m³, final) | Area of the step (m², 4.3×10⁷ / 8.6×10⁷ s) | Retreat rate of the edge (m/s, R₀ = 30 / 12 m) |
|---|---|---|---|---|---|---|
| bench2 (no collapse) | – | – | – | – | 70 / 32 | 3.3×10⁻⁷ / 3.0×10⁻⁷ |
| face (no undercutting) | 0.01 | – | 13859 | 1328 | 783 / 535 | 3.1×10⁻⁷ / 2.4×10⁻⁷ |
| uc | 0.1 | 9105 | 42130 | 682 | 302 / 569 | 1.6×10⁻⁷ / 2.5×10⁻⁷ |
| uc2 | 0.3 | 14813 | 59255 | 105 | 275 / 279 | 1.9×10⁻⁷ / 2.8×10⁻⁷ |
| uc3 | 1 | 17704 | 85481 | 20 | 148 / 121 | 2.5×10⁻⁷ / 3.2×10⁻⁷ |

- **The retreat rate of the edge now depends on the talus erodibility (talus control).** The edge of
  the large plateau retreats at 1.6 → 1.9 → 2.5×10⁻⁷ m/s (erodibility 0.1 → 0.3 → 1), slower than the
  3.1 to 3.3×10⁻⁷ without collapse or undercutting, and the number of columns fallen by undercutting
  (9100 → 14800 → 17700) is also set by the rate of talus removal. The dependence is weaker than
  proportional (10 times the erodibility gives 1.6 times). One cycle is a series of "removal of talus →
  the bedrock of the foot loses u_c → the column falls", and of the time for one column (1 m) of
  retreat (6.3 → 5.3 → 4.0×10⁶ s), the part that undercuts the foot does not depend on the talus
  erodibility (even uc3, with the fastest removal of talus, takes 4.0×10⁶ s = 4000 updates).
- **However, the cliff does not become vertical, and the step is narrower.** The section (y = 50 m) is
  "a rounded top of the cap rock + a 35 to 45° bedrock slope of the soft bed + a step 1 to 3 m wide on
  the top of the hard bed + the lower slope", gentler than face (an edge of 47 to 61° and a step that
  widens to 9 m). The debris of a column does not stay on the slope of the soft bed below the cap rock
  (steeper than the angle of repose of 35°) and flows down to the foot, so the face of the soft bed is
  not supported by talus and is kept by dry erosion (the only talus in the section is what remains of
  the initial collapse at the foot). The ledger of undercutting is held by the one cell at the foot, so
  only one column falls at a time, and not enough debris to cover the face is released at once. The
  step area at 4.3×10⁷ s is 20 to 40 % of face (at 8.6×10⁷ s uc is about the same as face, but the step
  of face is mostly a gentle surface at z = 10.5 to 12 m, of which this measure (z = 10 ± 0.5 m) counts
  only a part).
- Summary: the support scheme gives "a steep edge + a widening step" and undercutting gives "retreat
  controlled by talus", but neither satisfies both at the same time, and the cliff is not vertical in
  either.

### Options 1 and 2 for both (tried by settings only): a thicker cap rock, slower removal of talus

Option 1 (uc_cap) changes the strata of uc2 (talus 0.3 times) to a cap rock 7 m thick (z ≥ 13 m,
factor 0.05) + a soft bed 3 m thick, aiming at the form of real mesas: "the cliff of the cap rock is
vertical and the soft bed below is a debris slope". Option 2 (uc_slow) lowers the talus erodibility of
uc (0.1 times) to 0.03 times and doubles the run (T_geo 1.7×10⁸ s) to see whether a state appears in
which debris accumulates at the foot and supports the face of the soft bed.

| Case | Cap thickness | Talus erodibility | Columns fallen by undercutting | Total talus (m³, final) | Area of the step (m², final) | Retreat rate of the edge (m/s, R₀ = 30 m) |
|---|---|---|---|---|---|---|
| uc2 | 3 m | 0.3 | 14813 | 105 | 279 | 1.9×10⁻⁷ |
| uc_cap (option 1) | 7 m | 0.3 | 15779 | 142 | 228 | 1.3×10⁻⁷ |
| uc | 3 m | 0.1 | 9105 | 682 | 569 | 1.6×10⁻⁷ |
| uc_slow (option 2) | 3 m | 0.03 (run doubled) | 9864 | 1703 | 863 | 1.3×10⁻⁷ |

- **The cliff does not become vertical in either.** In option 1 the cliff of the cap rock (13 → 19 m) is
  also a slope of 45 to 50° spread over a horizontal 5 to 6 m (54 to 59° in the lower part from 13 to
  17 m, a rounded shoulder above). A column fallen by undercutting falls only to the height of its lower
  neighbour, so the remaining bedrock becomes a step of the slope, which dry erosion with the cap factor
  0.05 rounds. The retreat of the edge is 1.3×10⁻⁷ m/s, slower than uc2 (1.9×10⁻⁷), and the step is
  230 m², a little narrower than uc2 (280 m²).
- In option 2, 1700 m³ of talus remains, but it accumulates only in a ring up to 3.5 m thick at the
  initial foot (on the plain 39 to 42 m from the centre of the large plateau) and does not stay on the
  slope of the soft bed just below the cap rock (steeper than the angle of repose; the talus at
  z ≥ 5 m is less than 10 m³). The face of the soft bed is not supported, and the section is a bedrock
  slope of about 35 to 40°, the same as uc. The retreat of the edge is 1.3×10⁻⁷ m/s, slower than uc
  (1.6×10⁻⁷), so talus control is kept. The step area spreads to 860 m² at the end (1.7×10⁸ s), but
  this is because the run is twice as long (at 8.6×10⁷ s it is 510 m², about the same as the 570 m² of
  uc), and almost no talus remains on the step either.
- The cause comes down to two points of the rules. (i) Column collapse lets a column fall only "to the
  height of its lower neighbour", so if the foot is partway down a slope, the remaining bedrock becomes
  a step of a ramp. (ii) Debris cannot stay on faces steeper than the angle of repose, so the debris of
  one column cannot cover the face and flows down to the foot. Settings alone cannot solve this.

## What this model cannot represent (differences from the real phenomenon)

- **No overhangs**: a raster holds only one elevation per cell, so the undercut below the cap rock and
  the overhanging cap rock itself cannot be represented. The cliff retreat in the main case is erosion
  of edge cells with a steep slope, and its rate is a calibration quantity depending on the strata
  factor and Δx. Collapse is approximated by rules on column heights (supplement 3).
- **The collapse rules are approximations**: none of the four rules (step, window, support,
  undercutting) satisfies "vertical cliffs" and "retreat controlled by talus" at the same time
  (key points at the start of supplement 3). Talus sticking to a steep face and covering it, or
  debris as high as the face falling at once, are not represented.
- **Direction difference left in the window measure**: the drop in the disc (the default `rf_iso` = 2)
  depends on direction by 0.5 % or less on a planar slope, but on a curved profile where a steep cliff
  lies below a shoulder, the disc reads the height of the foot of the cliff by interpolation on the
  diagonals and can measure about 1 % less than along the axes. In set-ups where the shape splits
  depending on whether collapse continues or stops right at H_c, this small difference stops collapse
  on the diagonals first, and the stopped step grows into a notch (rc2; supplement 3). With the square
  window measure `rf_iso` = 1, this split happens on all four diagonals and the cap rock becomes a star.
- **In the main case talus is only creep deposits at the foot**: the "talus" of the main case (no
  collapse) is soil carried to the foot by weak creep and does not protect the soft bed.
- **The hollow amplification governs steps and the shape of the cliff**: the amplification at the foot
  of the cliff (a hollow) keeps the cliff steep but erases steps, so the mesa stage is short, and
  "vertical cliffs" and "a wide bench" cannot coexist by the settings of the amplification alone
  (supplements 1 and 2).
- **Strata are horizontal only**: tilted beds and faults or joints (block size) cannot be represented.
- **Coefficients and time**: the coefficients of dry-slope erosion, the strata factors and the collapse
  parameters are not calibrated. Use the times for relative comparisons (the grid dependence of the
  rate in the deep stage is the same as in [badland](../../badland/en/README.md)).

## Notes

- **Soil and bedrock**: the whole plateau is given a 100 m soil, and the hardness of the rock is given
  by the factors of `spl_strata` (with the default `rf_bedrock = 0` of `f_rockfall`, bedrock without
  soil does not collapse).
- **H_c may depend on the grid**: H_c of the step rule is a threshold on the step between cells, so it
  depends on Δx (supplement 3). To use it independently of the grid, use the window version
  (`rf_rc`).
- **Prerequisites of the support scheme and undercutting**: the support scheme (`rf_fface`) requires
  the window version (`rf_rc > 0`), and undercutting (`rf_uc`) requires the support scheme and
  `spl_strata`.
- Budget: no surface flow, groundwater storage = cumulative rain, loss of surface volume = sediment that
  left the domain ÷ (1 − 0.4) can be checked for both main cases (analysis.txt). Collapse conserves
  volume.
- Verification: [test/splashstrata](../../../test/splashstrata/en/README.md) (strata factors),
  [test/splashsat](../../../test/splashsat/en/README.md) (saturated amplification),
  [test/rockfall](../../../test/rockfall/en/README.md) (rockfall and talus).

## Starting points for sensitivity experiments

- `spl_strata`: thickness and factor of the cap rock (retreat rate); position, thickness and factor of
  the intermediate hard bed (steps).
- `spl_cb`, `spl_ksat`: the amplification at the foot of the cliff (trade-off between the cliff angle and
  the step width). Lowering spl_cb lets the smooth retreat of the edge be seen for longer.
- `rf_hc`, `rf_rc`, `rf_ftalus`, `rf_fface`, `rf_uc`: the collapse rules and the protection by talus.
- `PLATEAUS` (positions and radii of the plateaus), `HP` (height) and `TANB` (slope of the edges) in
  make_terrain.py.

## References

- Glade, R. C., Anderson, R. S. and Tucker, G. E. (2017): Block-controlled hillslope form and
  persistence of topography in rocky landscapes. *Geology*, 45(4), 311–314. doi:10.1130/G38665.1
  (checked against the abstract)
