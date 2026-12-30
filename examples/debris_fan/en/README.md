# debris_fan — a debris flow from a slope failure down a valley to a residential area on the fan (dependence on the grid spacing and orientation)

> English mirror of examples/debris_fan/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This example computes, on a schematic terrain, a disaster like the 1997 debris flow of the
Harihara River in Izumi, Kagoshima: a steep valley wall fails on a large scale, the failed
material becomes a debris flow that runs down the valley, and it reaches a residential area on
the fan at the valley mouth. The aim is to see how much a debris-flow computation depends on
**the grid spacing and on the direction in which the valley runs relative to the grid**. The
same terrain and the same failure are computed with grid spacings of 40, 20, 10, 5 and 2.5 m
and with the valley at 0°, 22.5° and 45° to the grid, and the arrival time of the front, the
volume, extent and runout of the deposits in the valley and on the fan, the maximum flow depth
and the flow reaching the houses are compared. To see what happens on the coarse grids used in
wide-area analyses (down to 40 m, coarser than the valley floor), the ENC eight neighbours are
set side by side with four neighbours, in which the exchange with the diagonal neighbours is
switched off. The terrain, the size of the failure and the water content are
schematic values chosen to make the phenomena visible, and do not reproduce the Harihara River.

**What this example shows (eight and four neighbours of the ENC grid)**

- **Flow down oblique valleys even on coarse grids**: even on a 40 m grid, coarser than the valley floor
  (30 m wide), the debris flow reaches the fan with eight neighbours whatever the valley orientation (the
  amount comes out large, 1.07-1.34 times the reference, because the material that stops in the valley is not
  resolved). With four neighbours, when the valley runs obliquely to the grid, the debris flow stops in the
  valley at 20 m and coarser, and at 40 m with 22.5° and 45° almost all of the 100,000 m³ stays in the valley.
- **Little influenced by the valley orientation and the grid spacing**: on the 5 m grid, the map difference
  due to the valley orientation with eight neighbours is less than half that with four (9 % and 22 %). With
  eight neighbours, the sediment reaching the fan, the extent and runout of the deposit, the arrival time and
  the lateral spreading agree within ±8 % of the reference over grids of 10-2.5 m and the three orientations
  (at 20 m the sediment reaching the fan is 10 % more).
- **Four neighbours approach from below**: the coarser the grid, the less sediment four neighbours deliver to
  the fan (0.73-0.94 times the reference at 10 m, 0.87-0.99 times at 5 m); on the 2.5 m grid the sediment
  reaching the fan, the deposit area and the lateral spreading agree with eight neighbours within 3 %.

**Contents**

- [What happens in a real debris-flow disaster](#what-happens-in-a-real-debris-flow-disaster)
- [Mechanisms needed for the reproduction](#mechanisms-needed-for-the-reproduction)
- [Geometry and settings](#geometry-and-settings)
- [How to run](#how-to-run)
- [Results](#results)
- [What this model cannot represent (differences from real phenomena)](#what-this-model-cannot-represent-differences-from-real-phenomena)
- [Notes](#notes)
- [Starting points for sensitivity tests](#starting-points-for-sensitivity-tests)

## What happens in a real debris-flow disaster

- **The Harihara River debris flow (10 July 1997)**: on the Harihara River in Sakai-machi,
  Izumi, the slope on the north bank failed on a large scale (failed volume about
  160,000 m³), and the material, saturated with water by heavy rain, turned into a debris flow
  right after the failure and struck the settlement downstream. The disaster left 21 dead and
  13 injured (material of the Ministry of Land, Infrastructure, Transport and Tourism; report of
  the Geological Survey of Japan).
- **Slopes on which debris flows run and stop**: as a guide in erosion and sediment control
  and in forest conservation, debris flows start and run in valleys with bed slopes of about 15°
  or more (20° or more with many boulders), begin to deposit where the slope becomes gentler
  than 10°, and can run down to about 2° (documents of the Forestry Agency and Tottori
  Prefecture). The fan spreading from the valley mouth is exactly where they deposit, and it is
  also where houses and roads gather.
- **Stony debris flows**: a debris flow rich in boulders runs down the valley without stopping
  while it is fast, deposits suddenly when the slope eases and it slows, and leaves a
  tongue- or fan-shaped deposit on the fan (Takahashi 2007).
- **The computational grid**: debris flows are computed on the grid of a digital elevation
  model (DEM) of, say, 5 m or 10 m. When the grid is coarse compared with the width of the
  valley the shape of the valley breaks down, and when the valley runs obliquely to the grid
  axes the flow can be pulled toward the grid axes (in the supplement of the example
  [ashfall_lahar](../../ashfall_lahar/en/README.md), the dependence on the valley orientation
  with four neighbours is about three times that with eight). Real valleys cannot choose their
  orientation to the grid, and a wide area has to be computed on a coarse grid, so knowing how
  much the results depend on the choice of grid is a prerequisite for using the computation in
  hazard assessment.

How failed soil turns into a debris flow, runs and stops is explained from the beginning in the primer
[Slope failures and debris flows](../../../docs/en/users_guide/debris_flow.md).

## Mechanisms needed for the reproduction

![From the collapse to the fan](figs/mechanism.png)

(a) Volumes (values of make_init.py): the 100,000 m³ collapse mass is 60,000 m³ of solid and 40,000 m³ of pore
water; with 33,000 m³ of water placed on the collapse it is released as a debris flow of concentration 0.45. If all
the solid deposits with porosity 0.4, 40,000 m³ of water goes into the pores, and the remaining 33,000 m³ becomes
the trailing thin mud. (b) The collapsed mass crosses the valley floor and runs up the far wall, and part of it
stays at the foot of that wall. (c) Down the valley it runs on inertia without depositing, and on the fan it
spreads, slows down and deposits. The time ranges are those of the results below (reference case). A schematic;
the shapes are not computed results.

| Real phenomenon | How ENCflow represents it | Settings |
|---|---|---|
| The slope fails and fluidizes | Give the distribution of the failure depth and fluidize it at the start of the computation (move the solid (1 − λ)D into the flowing sediment and the pore water λD into the flowing water) | `fn_dbinit`, `db_reltime = 0`, `db_relsat = 1` |
| The failed mass takes in water and becomes a debris flow | Place the water still missing for a debris-flow concentration of 0.45 as the initial water depth over the failure (given as a scenario) | `f_htype = 1`, `fn_hinit` |
| Flow resistance dominated by collisions of boulders | The stony-type constitutive law of Takahashi and Nakagawa (1991) (yield tanα′ = 0.45 and a dilatant term) | `f_dbres = 3`, `db_d50` |
| It does not stop in the steep valley and deposits when it slows | Erosion and deposition of Takahashi and Nakagawa (1991) (approach to the equilibrium concentration; while fast it runs on its inertia without depositing) | `f_dbed = 3`, `db_delte`, `db_deltd` |
| Material that has stopped becomes terrain | Fix material that has stopped at low speed into the terrain | `f_dbstop = 1` |
| The deposit holds water | Fill the pores of the layer added by deposition with the water of the local flow | `f_dbwet = 1` |
| Gravity on steep slopes | Gravity correction for the slope inclination (friction and the resistance laws of mixture flows also along the slope) | `f_gravity_correction = 2` (default) |
| Valley orientation and grid | Give the terrain, failure depth and initial water depth by formulas in coordinates along the valley and take their values at the cell centres of each grid (no interpolation) | `make_init.py` |
| Flow in diagonal directions | The eight neighbours of the ENC grid (the diagonal edges also carry flow; the four-neighbour control sets the diagonal passage widths to 0) | `p_diagratio` |

![Where the Takahashi–Nakagawa laws act](figs/laws.png)

The Takahashi–Nakagawa (1991) laws evaluated with this example's values (not computed results). (a) The resistance
law switches with concentration and flow depth. Most of the flow down the valley is in the stony form with the
dilatant term; where the depth exceeds 30 times the grain size (9 m) it becomes the Manning law (the mud-flow rule
of the original paper; the yield term remains). Only the collapse mass just after release and the front passing the
upper valley are deeper than 9 m. (b) While the speed exceeds p v_c (which grows with depth to the 1.5 power) there is
no deposition: the fast, deep valley flow does not deposit, and deposition starts on the fan as the flow thins and
slows. (c) Downstream of the collapse the equilibrium concentration is below the flow's 0.45, so the flow deposits
once it slows.

## Geometry and settings

![Setup](figs/setup.png)

Top: the schematic terrain (coordinates s, n along the valley). Red = failure area, blue dots =
houses. Middle left: long profile of the valley floor and the fan axis (numbers are slopes).
Middle right: cross-section through the centre of the failure. Bottom: ground elevation on the
20 m grid with the valley at 0°, 22.5° and 45° (red = failure area). The same terrain is laid
on the grid rotated.

- **Domain**: a rectangle 1,840 m along the valley (valley 1,000 m + fan 800 m + a 40 m sink
  strip at the downstream end) by 800 m across. Outside this rectangle is outside the domain,
  and the strip at the downstream end is a sea mask (a sink at elevation 0 m). When the valley
  is rotated relative to the grid, the edges of the rectangle become staircases on the grid.
- **Valley**: floor width 30 m, walls 35° (slope 0.7), 160 m from the floor to the ridges. The
  slope of the floor eases linearly from 0.32 (17.7°) at the upstream end to 0.18 (10.2°) at
  the valley mouth (10° or more, where debris flows run). The ridges are lowered from 300 m
  above the mouth to 40 m at the mouth, so that the foot of the mountain-front scarp (35°) lies
  within 50 m of the line of the mouth.
- **Fan**: a cone centred on the valley mouth (the fan apex, elevation 91 m). The radial slope
  eases from 0.18 (10.2°) to 0.035 (2.0°) at a radius of 800 m (the deposition range).
- **Failure**: an ellipse on the north valley wall at s = 250 m, 4-115 m above the valley floor
  (80 m along the valley × 160 m horizontally across the slope). The depth is a paraboloid with
  a maximum of about 20 m at the centre, normalized on each grid so that the volume is
  100,000 m³ (the same volume on coarse grids). The soil depth is set to the failure depth;
  below it and outside the failure is non-erodible bedrock (deposited material can be eroded).
- **Water**: the failed mass is taken to be saturated (40,000 m³ of pore water), and to take in
  a further 33,000 m³ of stream water and groundwater and flow out as a debris flow with a
  concentration of 0.45 (60,000 m³ of solid, 73,000 m³ of water).
- **Residential area**: the positions of 173 houses at 30 m spacing in a sector 100-400 m from
  the apex and ±60° from the valley axis (`houses.txt`). They are not used in the computation
  (the houses do not obstruct the flow); the plots read the maximum flow depth and the deposit
  thickness at them.
- **Debris-flow model**: the stony type of Takahashi and Nakagawa (1991). Representative grain
  size 0.3 m (the boulders at the front), internal friction angle 35°, porosity of the deposit
  0.4, erosion and deposition coefficients δe = 0.0001 and δd = 0.5 (the values that paper
  applied to the Horadani).
- **Time step and output**: dt = 0.01Δx (0.4 s at 40 m, 0.025 s at 2.5 m; the maximum Courant
  number is 0.29-0.33 on every grid). The computation runs for 10 minutes, with distribution
  output every 5 seconds (bil).

| Grid spacing | Valley orientation | Neighbours | Grid size (0° / 22.5° / 45°) | Cells across the valley floor (30 m) |
|---|---|---|---|---:|
| 40 m | 0°, 22.5°, 45° | 8 and 4 | 48 × 22 / 53 × 39 / 49 × 49 | 0.75 |
| 20 m | 0°, 22.5°, 45° | 8 and 4 | 94 × 42 / 103 × 75 / 96 × 96 | 1.5 |
| 10 m | 0°, 22.5°, 45° | 8 and 4 | 186 × 82 / 203 × 147 / 189 × 189 | 3 |
| 5 m | 0°, 22.5°, 45° | 8 and 4 | 370 × 162 / 404 × 291 / 376 × 376 | 6 |
| 2.5 m | 0° | 8 and 4 | 738 × 322 | 12 |

Eight neighbours is the ENC default (`p_diagratio` = the value that makes the eight passage
widths equal); four neighbours is `p_diagratio = 0`. `param.txt` (5 m, 0°, eight neighbours) is
the annotated template; `make_init.py` writes the other 25 cases'
`param_dx<grid>_r<orientation>[_4nb].txt` by replacing only the lines for the grid, the time
step and the input and output. Every case computes the same rectangle (230,000 cells at 2.5 m);
only the grid spacing and orientation and the number of neighbours differ. At 2.5 m only the
valley at 0° is computed: the eight-neighbour case is the reference for the comparison, and the
four-neighbour case checks where four neighbours go as the grid is refined (for eight neighbours,
2.5 m confirms that 5 m is fine enough, with differences of a few % between 5 m and 2.5 m).

## How to run

```bash
cd examples/debris_fan
make                     # links and the inputs and settings of all 26 cases (make_init.py)
make run                 # compute all 26 cases in turn (about 35 minutes with 4 threads; mostly the two 2.5 m cases)
python3 plot_results.py  # figs/*.png and tables (with the argument en, the English version in en/figs/; the explanatory figures setup, grid, mechanism, laws need no results)
```

`make quick` computes only the 18 cases at 40, 20 and 10 m (a few minutes). For a single case,
`./encflow param.txt` (5 m, 0°; about two minutes). The output of all cases is about
2.5 GB (0.9 GB for the two 2.5 m cases; `make clean` removes it).

## Results

### How the debris flow behaves

The numbers in this section are those of the reference (eight neighbours, 2.5 m, 0°). The
figure shows the 5 m grid, comparing eight and four neighbours and the valley orientations
(the map of the 2.5 m reference is not shown).

![Deposits on the 5 m grid](figs/maps_5m.png)

The whole valley and fan on the 5 m grid. Colour = deposit thickness at 10 minutes, blue line =
maximum flow depth of 1 m, magenta line = edge of the mud still moving at 10 minutes (0.1 m
bulk thickness), black dots = houses. Left: ENC eight neighbours; right: four neighbours. From
the top, the valley at 0°, 22.5° and 45° (drawn back in the coordinates along the valley).

- **Right after the failure (0-20 s)**: the failed mass drops into the valley, crosses the
  valley floor with its momentum and runs up the opposite (south) slope to 43 m above the
  floor (the extent of a maximum flow depth of 0.1 m or more). About 25,000 m³ (bulk volume) stops
  there and remains at the foot of the slope opposite the scar (up to 36 m above the floor), up to
  16.0 m thick.
- **Down the valley (20-50 s)**: the rest of the material (45,000 m³ of solid) runs down the
  valley as a dense debris flow. On the valley floor the maximum velocity is 23 m/s and the
  maximum flow depth 9-13 m in the middle of the valley and 5-6 m just above the apex; the front
  reaches the fan apex at 48 s and the edge of the residential area (100 m from the apex) at 61 s.
  While the front passes, it runs down the steep valley on its inertia without depositing. The only
  deposits in the valley are the one opposite the scar and 2,700 m³ (up to 1.7 m thick) that the
  trailing flow leaves on the valley floor in the last 170 m above the outlet from 1.5 minutes on.
- **Deposition on the fan (1-10 min)**: it spreads from the apex, slows and leaves a
  tongue-shaped deposit on the fan. The deposit on the fan grows to 13,000 m³ at 2 minutes,
  35,000 m³ at 5 minutes and 45,000 m³ at 10 minutes (bulk volume); at 10 minutes the deposit
  reaches 275 m from the apex, the area thicker than 0.1 m is 58,000 m² and the greatest
  thickness is 2.6 m.
- **Trailing mud**: when a debris flow with a concentration of 0.45 becomes a deposit with a
  porosity of 0.4, water is left over, and it spreads over the fan on top of the deposit as a
  thin mudflow (concentration 0.4 or less). At 10 minutes, 19,000 m³ of material on the fan and
  8,000 m³ in the valley (bulk volume) are still moving, reaching about 390 m from the apex
  (the magenta line in the figure). All comparisons use the values at 10 minutes, and the
  deposit indicators do not include moving material (only the amount of sediment that reached
  the fan counts deposit + moving).
- **Residential area**: of the 173 houses, 40 are reached by flow with a maximum depth of 1 m
  or more (92 by 0.5 m or more), 28 are buried 0.5 m or deeper, and the 7 houses nearest the
  apex receive a maximum force of 10 m³/s² (10 kN/m per unit width) or more.

### Valley orientation and grid coarseness: ENC eight neighbours and four neighbours

![Deposits on the 20 m grid](figs/maps_20m.png)

![Deposits on the 40 m grid](figs/maps_40m.png)

The 20 m grid (top) and the 40 m grid (bottom), read in the same way as the 5 m figure.

Sediment that reached the fan (deposit + moving; 1,000 m³; reference 64.0 thousand m³):

| Grid | Eight neighbours (0° / 22.5° / 45°) | Four neighbours (0° / 22.5° / 45°) |
|---|---|---|
| 40 m | 68.8 / 74.5 / 86.0 | 54.1 / **0.3** / **0.7** |
| 20 m | 71.0 / 72.5 / 70.8 | 52.1 / 44.5 / **15.6** |
| 10 m | 65.0 / 63.9 / 62.8 | 60.7 / 58.4 / 46.9 |
| 5 m | 65.5 / 63.8 / 63.8 | 63.7 / 61.8 / 55.9 |
| 2.5 m | 64.0 (0° only) | 62.6 (0° only) |

![Valley floor and grid cells](figs/grid.png)

The valley floor (between the dashes, 30 m wide) and the grid cells (colour = height above the floor at the same s).
Blue dots are cells whose centres lie on the floor; black lines are axis edges between them (eight and four
neighbours), orange dashes diagonal edges (eight neighbours only), and purple lines the detours that four-neighbour
flow takes where cells touch only at corners. At 40 m and 0° no cell centre lies on the floor, and the valley is two
rows 3.5 m above it. Drawn from the grids of make_init.py.

- **With four neighbours, the debris flow cannot run down an oblique valley on coarse grids**:
  when the valley runs obliquely to the grid, the cells of the valley floor (cells whose centres
  lie on the floor) line up in steps. On the 40 m grid, where the floor (30 m wide) is less than
  one cell, some of them touch only at their corners (at 45° all of them; at 22.5° the pairs of
  cells joined along an axis are linked either at a corner or across a cell outside the floor).
  With four neighbours no flow passes through a corner, so the flow has to pass through a cell at
  the foot of the valley wall that is higher than the floor (2.7 m at 45°, 5-7 m at 22.5°). At
  20 m with 45° the floor cells are joined by axis edges, but the four-neighbour path is a
  staircase that alternates between edges at 45° to the valley, with no edge along the valley as
  with eight neighbours. In both cases the debris flow stops partway and fills the valley. At 40 m
  with 22.5° and 45° almost all of the 100,000 m³ stays in the valley and does not reach the
  fan, and even at 20 m with 45° three quarters of the 100,000 m³ stay in the valley. With the valley along a grid
  axis (0°), four neighbours also reach the fan (0.85 times the reference at 40 m).
- **With eight neighbours the sediment reaches the fan even on grids coarser than the valley
  floor**: the diagonal edges connect the cells of the valley floor directly, so even at 40 m,
  where the floor is less than one cell, the debris flow reaches the fan in every orientation, and the
  runout is 0.91-0.97 times the reference. The amount, however, comes out large: 1.08-1.34 times the
  reference reaches the fan, and the deposit area is 1.04-1.18 times. The cross-section of the valley is
  not resolved, so the material that stops opposite the scar comes out at only 0.08-0.48 times the
  reference, and that much more reaches the fan (at 20 m, too, the deposit in the valley is 0.64-0.76
  times and the sediment reaching the fan 1.11-1.13 times).
- **At 5 m the two differ little**: at 5 m, where the floor is six cells wide, four neighbours
  also deliver 0.87-1.00 times the reference to the fan. With four neighbours, however,
  4,000-5,000 m³ of material remains on the valley floor just above the mouth
  (s = 600-1,000 m) in every orientation (up to 1.6-1.7 m thick; 200-500 m³ with eight
  neighbours), and the deposit on the fan spreads less sideways (the part extending along the
  mountain front toward ±45° from the valley axis is small).

![Overlay](figs/overlay.png)

The lines of a 0.5 m deposit (solid) and a 1 m maximum flow depth (dashed) on the fan, overlaid.
Top: eight neighbours; bottom: four neighbours. From the left, the three orientations on the 40,
20 and 5 m grids; the rightmost panel, the grid spacings with the valley at 0°.

![Dependence on the grid spacing](figs/dependence.png)

(a) Map difference due to the valley orientation (relative L1 difference from 0°, mean of 22.5°
and 45°). (b)-(h) Main indicators (filled = eight neighbours, open = four neighbours, symbol =
valley orientation, line = median of the three orientations (0° only at 2.5 m), black line and
grey band = the reference and ±10 % of it). (d) is the lateral spreading of the fan deposit
(standard deviation of the direction seen from the apex); its values for four neighbours at 40 m in
oblique valleys, where there is almost no deposit on the fan, have no meaning.

Map difference due to the valley orientation (relative L1 difference of the deposit thickness /
maximum flow depth on the fan, mean of 22.5° and 45°; %):

| | 40 m | 20 m | 10 m | 5 m |
|---|---:|---:|---:|---:|
| Eight neighbours | 48 / 39 | 21 / 17 | 15 / 13 | 9 / 6 |
| Four neighbours | 100 / 97 | 79 / 47 | 37 / 25 | 22 / 15 |

Range of the main indicators relative to the reference (minimum-maximum over the three
orientations):

| Indicator | 8 neighbours 40 m | 8 neighbours 20 m | 8 neighbours 10 m | 8 neighbours 5 m | 4 neighbours 40 m | 4 neighbours 20 m | 4 neighbours 10 m | 4 neighbours 5 m |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sediment reaching the fan | 1.08-1.34 | 1.11-1.13 | 0.98-1.02 | 1.00-1.02 | 0.01-0.85 | 0.24-0.81 | 0.73-0.95 | 0.87-1.00 |
| Deposit area (≥ 0.1 m) | 1.04-1.18 | 0.98-1.01 | 0.96-0.98 | 1.00-1.02 | 0.00-0.66 | 0.09-0.78 | 0.81-0.87 | 0.93-0.98 |
| Runout of the deposit | 0.91-0.97 | 0.92-0.94 | 0.90-0.93 | 0.96-0.97 | 0.00-0.83 | 0.47-0.92 | 0.84-0.89 | 0.90-0.97 |
| Area of maximum flow depth ≥ 1 m | 0.80-1.06 | 1.08-1.22 | 1.09-1.15 | 1.00-1.01 | 0.04-0.66 | 0.68-0.80 | 0.93-0.97 | 0.91-0.95 |
| Area of maximum force ≥ 10 | 0.64-1.50 | 1.10-1.23 | 1.00-1.08 | 0.95-1.07 | 0.43-0.86 | 0.16-0.80 | 0.54-0.99 | 0.83-1.11 |
| Houses with flow depth ≥ 1 m | 0.55-0.85 | 0.97-1.15 | 1.02-1.12 | 0.93-0.97 | 0.00-0.65 | 0.53-0.75 | 0.90-0.95 | 0.88-0.93 |
| Arrival at the apex | 0.96-1.46 | 1.00-1.06 | 1.02-1.06 | 1.01-1.02 | 1.79-2.77 | 0.92-2.15 | 0.92-1.32 | 0.97-1.12 |
| Lateral spreading of the deposit | 0.93-1.00 | 0.96-1.01 | 0.99-1.05 | 1.00-1.03 | 0.94-1.96 | 0.79-0.96 | 0.92-0.98 | 0.92-0.96 |

(The lateral spreading of the deposit is the standard deviation of the direction of the fan deposit seen from the
apex. For four neighbours at 40 m with 22.5° and 45° there is almost no deposit on the fan, so this ratio has no
meaning.)

- **Eight neighbours at 10 m or finer (three or more cells across the floor)**: every indicator,
  in every orientation, stays within ±15 % of the reference, and within ±8 % at 5 m (the area of a
  maximum flow depth of 1 m or more at 10 m, 1.09-1.15 times, and the house count, which is discrete,
  deviate most). The map difference due to the valley orientation is 9 % at 5 m and 15 % at 10 m and
  shrinks as the grid is refined (the orientation difference is a discretization error that converges
  with the grid).
- **Eight neighbours at 20 m (1.5 cells across the floor)**: the extent and runout of the deposit,
  the arrival time at the apex and the lateral spreading are within ±8 % of the reference, but the
  sediment reaching the fan is 10 % more (1.11-1.13 times), and the indicators of flow intensity also
  come out large (area of a maximum flow depth of 1 m or more 1.08-1.22 times, force 1.10-1.23 times,
  houses 0.97-1.15 times). The deposit opposite the scar (the deposit in the valley) comes out at only
  0.64-0.76 times the reference because the cross-section of the valley is not resolved, and that
  material reaches the fan instead.
- **Eight neighbours at 40 m (0.75 cells across the floor)**: the sediment reaching the fan (1.08-1.34
  times) and the deposit area (1.04-1.18 times) come out large and change much with the valley
  orientation (largest at 45°); the runout stays at 0.91-0.97 times. The indicators of flow intensity
  break down: the area of a maximum flow depth of 1 m or more is 0.80-1.06 times the reference, the
  force 0.64-1.50 times and the houses reached by flow 1 m deep or more 0.55-0.85 times, all changing
  much with the valley orientation (the deep, fast flow is averaged over coarse cells). At 0° the front
  reaches the apex 1.5 times later (the valley floor falls on a cell boundary, so the valley is
  represented by two rows of cells 3.5 m above the floor (80 m wide); the flow spreads to about twice the
  width and becomes shallower and slower, with a maximum speed of 18 m/s in the valley against 22 m/s
  at 5 m).
- **Four neighbours**: even at 5 m the map difference due to the valley orientation is more than twice
  that with eight neighbours (22 % and 9 %), and the arrival time at the apex shifts by 7 seconds with
  the orientation (0.97-1.12 times). At 10 m the sediment reaching the fan is 0.73-0.95 times the
  reference, and at 20 m and coarser the flow stops in oblique valleys, as shown above.

![Front and deposit distribution](figs/series.png)

Top: eight neighbours; bottom: four neighbours. Left: position of the front (flow depth 0.5 m or
more). Middle: distribution of the deposit along the valley and the fan (integrated across the
valley, and along arcs centred on the apex on the fan). Right: deposit on the fan by direction
seen from the apex. Colour = grid spacing, line style = valley orientation.

- With eight neighbours the front positions of the 10 cases other than 40 m nearly coincide on
  one line and reach the apex at 48-51 seconds. On the fan, at 10 m and finer there is more
  deposit along the mountain front, at ±45° from the valley axis, in every orientation of the valley. At
  20 m the shape changes with the orientation, and at 40 m with 45° the deposit gathers around the valley
  axis. Of the two peaks of the deposit along the path (opposite the scar and on the fan), the one opposite the scar
  comes out low at 20 m and 40 m (the deposit in the valley above).
- With four neighbours the front stops partway down oblique valleys on coarse grids, and a peak in
  the valley appears in the distribution of the deposit along the path.

### Lateral spreading: eight and four neighbours agree as the grid is refined

The lateral spreading of the fan deposit (standard deviation of the direction of the fan deposit seen
from the apex) is larger with eight neighbours than with four on coarse grids, and the two agree as the
grid is refined.

| Valley at 0° | 20 m | 10 m | 5 m | 2.5 m |
|---|---:|---:|---:|---:|
| Eight neighbours | 34.3° | 35.8° | 35.1° | 34.1° |
| Four neighbours | 26.9° | 31.4° | 31.4° | 32.7° |

- **They agree at 2.5 m**: at 2.5 m the spreading is 34.1° with eight neighbours and 32.7° with four,
  and the sediment reaching the fan (four neighbours 0.98 times eight), the deposit area (0.98 times) and
  the material left in the valley (1.05 times) agree as well. The times at which the front reaches the
  apex with the valley at 0° are also close, 44-47 seconds with four neighbours and 48-49 seconds with
  eight over 20-2.5 m.
- **On coarse grids eight neighbours are a little wider and four neighbours narrower**: with the valley
  at 0° on 5-20 m, eight neighbours spread 0.2-1.7° wider than at 2.5 m, and four neighbours 1.3-5.8°
  narrower. The excess with eight neighbours comes from the transfer of the passage width of blocked
  openings (`f_opening_dynamic`, default 3); without the transfer (0) the spreading on 5-20 m is
  31.8-32.8° (developer.md §130.11). The narrowness with four neighbours we take to be a bias of carrying
  flow in a diagonal direction split over two axis-direction edges when there are no diagonal edges (the
  yield rest check and the gravity correction on steep slopes are formulated independently of the grid
  orientation; see "Why the dependence is small, and what remains" below; not separated out further).
- **Not numerical diffusion of the flowing sediment**: the spreading with eight neighbours is not
  proportional to the grid spacing (narrower at 20 m than at 10 m). The numerical diffusion by which the
  diagonal edges spread the flowing sediment (the scalar hs) sideways is kept small by the default settings
  (link-wise MUSCL, `f_scalar_scheme = 3`, and the rearranged discharge that carries the sediment,
  `f_scalar_flux`; [explanation](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-flux)), but it
  remains where the flow spreads radially, as on the fan. In a run in which it is made large on purpose (no
  rearrangement and first-order upwind, `f_scalar_scheme = 1`, which gives a cross-flow numerical diffusion
  Dy ≈ 0.29uΔy), the spreading at 5 m and 0° hardly changes (from 35.1° to 35.0°). What changes is the
  sharpness of the concentration: the greatest deposit thickness drops by 21 %. The advection of momentum
  is the momentum-conservative MUSCL (the default), and neither uses a diffusion term (eddy viscosity)
  (`f_diffusion_term = 0`).
- **The solution of the equations and real debris flows**: the spreading of the solution of this model's
  equations (depth-integrated shallow water + the Takahashi-Nakagawa constitutive law) appears to be about
  33-34°, where the two agree at 2.5 m (not checked on still finer grids). Whether the solution of the
  equations reproduces the sideways spreading of real debris flows (lateral levees, boulder fronts and so
  on) is another matter, and this example has not compared it with observations.

### Guide for wide-area analyses

For the valley of this example (floor 30 m, flow about 50 m wide) the results were as follows. For
valleys of other sizes, read the grid spacing as the number of cells across the valley floor.

| What you want to know | Eight neighbours (ENC default) | Four neighbours |
|---|---|---|
| How far the material reaches and how much it deposits (sediment reaching the fan, deposit extent, runout) | 0.90-1.02 times the reference at 3 cells or more across the floor (10 m and finer). At 1.5 cells (20 m) the sediment reaching the fan is 10 % more, and on a grid coarser than the valley floor (40 m, 0.75 cells across the floor) 0.91-1.34 times (the material that stops in the valley comes out small, and that much more reaches the fan) | in an oblique valley the flow stops in the valley at 1.5 cells or fewer across the floor (20 m and coarser); 0.73-0.95 times at 3 cells (10 m), 0.87-1.00 times at 6 cells (5 m) |
| Flow intensity (maximum flow depth, force, flow reaching the houses) | 0.93-1.15 times at 3 cells or more across the floor (10 m and finer; 0.93-1.07 times at 5 m). At 1.5 cells (20 m) it comes out large, 0.97-1.23 times | 0.83-1.11 times even at 6 cells across the floor (5 m) |
| Arrival time | ±6 % at 1.5 cells or more across the floor | 0.97-1.12 times even at 6 cells across the floor (5 m) |

Computing time per case (a guide with 4 threads): 0.5 s at 40 m, 2 s at 20 m, 14 s at 10 m, a minute
and a half to two minutes at 5 m and 10-13 minutes at 2.5 m. The cost is roughly inversely proportional
to the cube of the grid spacing (the number of cells to the square, the number of time steps to the first
power). To estimate the runout of debris flows over a wide area on a coarse grid, use eight neighbours
(the default); for the area where the flow depth and force are used to read damage to houses, recompute on
a grid that resolves the valley floor with three or more cells, as a guide. On grids with two cells or
fewer across the floor, the sediment reaching the fan comes out 8-34 % large (the material that stops in
the valley is not resolved).

### Why the dependence is small, and what remains

- **The ENC eight neighbours**: each cell exchanges flow with its neighbours through eight edges,
  and with the default distribution the eight passage widths are equal
  ([Explanation of the ENC grid](../../../docs/en/users_guide/encgrid.md) §2). Even in a valley that
  runs obliquely, the cells of the valley floor are connected directly by diagonal edges, so the
  flow is not forced along a staircase path.
- **Slope for erosion and deposition**: the erosion and deposition of Takahashi and Nakagawa
  (`f_dbed = 3`) use the slope of the flow surface in the direction of the velocity (the slopes along
  each axis projected onto the velocity direction). Since the direction of the slope is not rounded to
  eight directions, it does not depend on the valley orientation.
- **Stopping under yield**: whether the flow stops under the Coulomb-type yield is judged by the
  flow speed, not by the component normal to the edge (developer.md §28.11), and whether material at
  rest starts to move is judged by the magnitude of the drive combining the normal and tangential
  directions of the edge (§28.16). The uniform-slope check
  [test/dbonset](../../../test/dbonset/en/README.md) confirms that the slope at which the material starts
  to move and the speed and direction of sliding do not depend on the direction of the slope or on the
  number of neighbours.
- **What remains**: the deposit opposite the scar (it comes out small, and that much more reaches
  the fan) and the flow intensity, because the cross-section of the valley is not resolved on coarse
  grids (two cells or fewer across the floor); the shape of the corners of the mountain front at the apex
  (staircases on the grid); the number of houses (a discrete count); and the excess lateral spreading
  caused by the transfer of blocked openings with eight neighbours (up to 1.7° on 5-20 m with the valley
  at 0°). All of them shrink as the grid is refined.
- **Gravity correction on steep slopes**: the effective gravity g cos²θ of the gravity correction for
  steep slopes (`f_gravity_correction`) is taken from the magnitude of the ground slope, not from the
  slope in the normal direction of each edge (developer.md §91). Taken from the slope in the normal
  direction of each edge, the effective gravity comes out large on edges oblique to the slope, a direction
  dependence that remains as the grid is refined (in the speed of sliding on a uniform slope of 0.38-0.45,
  eight neighbours 3-5 % fast and four neighbours 0-9 % fast; test/dbonset).

## What this model cannot represent (differences from real phenomena)

- **Initiation of the failure**: the location, extent, depth and time of the failure are given. To
  predict rain → rising groundwater → failure, combine the slope-stability judgment `f_slide` with
  the groundwater computation ([Sediment and landform change](../../../docs/en/users_guide/geomorph.md)).
- **Water content**: the amount of water the failed mass takes in (concentration 0.45) is a scenario.
  The concentration changes the flow and the runout considerably (see the starting points for
  sensitivity tests).
- **Grain size**: there is a single grain size (0.3 m). Sorting, such as boulders gathering at the
  front or fines turning into a mudflow that runs ahead, is not represented. The mixed-size bed of
  ENCflow (`f_bedmix`; [mixed grain sizes](../../../docs/en/users_guide/geomorph.md#mixed-grain-sizes-f_bedmix))
  can be combined with the debris flow model of this example (`f_debris`), but it only carries the class
  composition of the solids of the flow passively, and the debris-flow formulas keep the representative
  size `db_d50`. Sorting inside the flow is not represented, and the way the flow moves and its runout
  do not change ([the mass-flow page](../../../docs/en/users_guide/massflow.md#coupling-with-mixed-grain-sizes-f_bedmix)).
- **Houses**: the houses neither obstruct the flow nor break. To include their occupation or
  destruction, add the building porosity `fn_gv` or the house destruction `fn_bldgdebris` (examples
  [levee_breach](../../levee_breach/en/README.md) and [tsunami_town](../../tsunami_town/en/README.md)).
- **Deposits on steep slopes**: material that ran up the opposite slope (35°) and stopped stays on
  the slope (the collapse of a deposit steeper than its angle of repose is not computed).
- **Force**: the maximum force F9999 is (ρm/ρw)(h + hs)V² (per unit width, normalized by the density
  of clear water), not the impact force of boulders.
- **Vertical structure**: the bulge at the front, the concentration of boulders and three-dimensional
  flow are not represented (a single depth-integrated mixture layer).
- **Erosion and sediment control structures**: no check dams or other countermeasures are placed
  (for how to place them, see [sabo facilities](../../../docs/en/users_guide/geomorph_applications.md#6-sabo-facilities-sediment-retarding-basins-check-dams) on the
  applications page of sediment and landform change and the example
  [ashfall_lahar](../../ashfall_lahar/en/README.md)).

## Notes

- **Margin in the soil depth over the failure**: the soil depth over the failure is 5 cm thicker than
  the failure depth (`SD_MARGIN` in `make_init.py`). Within one landform update the erosion acts before
  the fluidization, so the water over the failure erodes the soil by a few millimetres in the first
  steps, and the failure depth would be cut by the soil depth (with a warning); the margin avoids this.
  The extra 5 cm (about 500 m³) is eroded as soil at the bottom of the scar and joins the flow (this
  is why "left in the scar" in the tables is negative; on finer grids a little material stays in the
  scar, so the negative value is smaller).
- **Time step**: dt = 0.01Δx. Halving dt changes the indicators of the ratio-range table by 3 % or less
  at 10 m and 20 m and by 4 % or less at 40 m with eight neighbours (the deposit in the valley by 3 % at
  20 m and by 11 % and 5 % at 40 m with 0° and 22.5°; at 40 m with 45° the deposit in the valley is small,
  2,200 m³, and changes by 39 %), and by 4 % or less at 10 m and 20 m and 5 % or less at 40 m with 0° with
  four neighbours (only the runout of the deposit changes by one cell, 14 %), which we confirmed to be well
  below the effect of the grid (the oblique valleys at 40 m with four neighbours are not compared, since
  hardly any material reaches the fan).
- **Conservation**: the solid ledger (Σhs + (1 − λ)Σ(z − z0)) closes within ±0.05 m³ in 25 cases
  (against 60,000 m³ of solid; rounding of the single-precision output), and no material leaves from
  the downstream end. Only at 40 m with 22.5° and four neighbours, thin muddy water (sediment
  concentration about 1 %) that runs down over the debris flow stopped in the valley reaches the sink at the
  downstream end at about 490 seconds, and 10 m³ (0.02 % of the solid) leaves by 10 minutes (the
  solid ledger of -10 m³ in the table). For the water, the S column of `Log.txt` shows that the 33,264 m³ at the start
  (33,333 m³ of water over the failure; rounding of the four-digit display) changes by the 40,000 m³
  of pore water added by the failure and the water that enters the pores of the deposit (about
  10,500 m³ by 1 minute at 5 m and 0°).
- **Time of the front position**: the front is read from the output every 5 seconds and interpolated
  linearly between outputs.
- **Map difference for the orientation comparison**: the fields of each case are interpolated
  bilinearly onto a common 5 m grid along the valley and compared. Volumes, areas and distances are
  counted on the cells of each case's own grid (no interpolation).

## Starting points for sensitivity tests

- `C0` (`make_init.py`; 0.45): concentration of the debris flow that flows out. The smaller it is (the
  more water), the farther it flows and the more trailing mud there is. At 0.50 it deposits thickly
  near the apex.
- `db_d50` (`param.txt`; 0.3 m): in the Takahashi-Nakagawa law, the smaller the grain size, the more
  suddenly it deposits at low speed. With 0.1 m most of the material stops in the scar and the valley
  just below it (at 5 m and 0°, 11,000 m³ in the scar and 67,000 m³ in the valley), and 30 % of the amount
  with 0.3 m (20,000 m³) reaches the fan.
- `f_opening_dynamic` (add it to `&list_enc` in `param.txt`; default 3): the transfer of the passage width
  of blocked openings. Without the transfer (0), the blocked diagonal passage width of the rows next to the
  valley walls is not given back; the sediment reaching the fan drops by 8-11 % at 5 m, and at 40 m the debris
  flow cannot run down the valley (only 0.8-8.1 thousand m³ reaches the fan). In this valley, with a flat
  floor and steep walls, keep 3 ([Passage-width adjustment](../../../docs/en/users_guide/passage_width.md)
  §7, developer.md §130.11).
- `V0`, `S_C`, `N_C`, `A_S`, `A_N` (`make_init.py`): volume, location and size of the failure.
- `S_TOP`, `S_APX`, `S_END` (`make_init.py`): slopes of the valley and the fan.
- `DXS`, `THETAS` (`make_init.py`): combinations of grid spacing and valley orientation.

## References

- Takahashi, T. and Nakagawa, H. (1991): Prediction of stony debris flow induced by severe rainfall.
  *Journal of the Japan Society of Erosion Control Engineering (Shin-Sabo)*, 44(3), 12–19 (in
  Japanese). (Erosion, deposition and resistance; δe and δd are the values that paper applied to the
  Horadani.)
- Takahashi, T. (2007): *Debris Flow: Mechanics, Prediction and Countermeasures*. Taylor & Francis,
  Leiden.
- Ministry of Land, Infrastructure, Transport and Tourism: material on sediment-disaster cases (Harihara
  River, Izumi; failed volume about 160,000 m³, 21 dead and 13 injured).
  https://www.mlit.go.jp/common/001019680.pdf
- Geological Survey of Japan (1997): report on the Harihara River debris-flow disaster in Izumi in
  Chishitsu News (failure of the north-bank slope; a debris flow from the failure of a saturated slope).
  https://www.gsj.jp/data/chishitsunews/97_09_07.pdf
- Forestry Agency: the debris-flow section of the commentary on the technical standards for forest
  conservation (initiation and runout at bed slopes of 15° or more, deposition beginning below 10°).
  https://www.rinya.maff.go.jp/j/sekou/kizyun/attach/pdf/gijutu_kijun-30.pdf
- Tottori Prefecture: document on sediment disasters (debris flows mostly start at 15° or more and may
  run down to about 2°). https://www.pref.tottori.lg.jp/secure/1137670/1-7.pdf

The documents of the Ministry, the Geological Survey, the Forestry Agency and Tottori Prefecture were
checked through excerpts from a web search; their full texts have not been compared.
