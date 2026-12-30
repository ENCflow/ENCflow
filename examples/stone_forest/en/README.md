# stone_forest — a plateau split into pillars and clefts by dissolution concentrated along joints (stone forest)

> English mirror of examples/stone_forest/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A **stone forest** such as Shilin in Yunnan is a limestone plateau that was dissolved along its
joints, leaving the rock between the joints standing as pillars. This example gives the joint
pattern as a **map of the soluble fraction** (`fn_dissol`; the joint lines are 6 times more
soluble) and watches a flat plateau split into pillars and clefts under the combination of
dissolution below the soil (`f_dissol`), bedrock collapse with talus (`f_rockfall`,
`rf_bedrock = 1`) and dissolution of the talus. The inputs are `param.txt` in this directory
and the generated `z.txt` and `joints.txt`. For the mechanisms and settings see
[limestone dissolution](../../../docs/en/users_guide/geomorph.md#limestone-dissolution-f_dissol)
and [rockfall and talus](../../../docs/en/users_guide/geomorph.md#rockfall-and-talus-f_rockfall).

**An honest caveat**: the arrangement of the pillars is set by the joint map that is given; the
model does not create it. What the model decides is how the clefts deepen, how the walls
collapse and fill the clefts, the dissolution of the talus, the upper limit of the pillar height
and the angle of the walls.

**Contents**

- [What happens in a real stone forest](#what-happens-in-a-real-stone-forest)
- [Mechanisms needed and how they are represented](#mechanisms-needed-and-how-they-are-represented)
- [Geometry and settings](#geometry-and-settings)
- [How to run](#how-to-run)
- [Results](#results)
- [What this model cannot represent (differences from the real phenomenon)](#what-this-model-cannot-represent-differences-from-the-real-phenomenon)
- [Starting points for sensitivity experiments](#starting-points-for-sensitivity-experiments)
- [Related](#related)

## What happens in a real stone forest

- A limestone plateau has an orthogonal network of joints. Under a soil cover, recharge that
  carries soil CO₂ concentrates along the joints and dissolves them (subcutaneous or subsoil
  dissolution). The joints become clefts (grikes, karren) and the rock between them pillars.
- When the soil is later stripped away (exhumation) the pillars appear at the surface. Their
  walls are joint faces, a few metres to 30 m high.
- The walls retreat by collapse and the fallen debris dissolves in the clefts.

## Mechanisms needed and how they are represented

| Phenomenon | Mechanism | Parameters |
|---|---|---|
| Dissolution concentrates along joints | Map of the soluble fraction (joint lines 6, else 1) | `fn_dissol = 'joints.txt'` |
| Dissolution below the soil | Diffuse dissolution proportional to infiltration (c_eq = 300 mg/L) | `f_dissol`, `dissol_src = 1` |
| Collapse of the pillar walls | Rockfall and talus (bedrock mode; critical height 8 m, disc of radius 4 m) | `f_rockfall`, `rf_bedrock`, `rf_hc`, `rf_rc` |
| Fallen debris dissolves in the clefts | Talus dissolution (a cell carrying talus dissolves the talus first) | (automatic) |
| Stripping of the soil | **Not represented** (the soil rides on the surface lowered by dissolution and sinks into the clefts) | — |

![Schematic of the mechanisms](figs/mechanism.png)

Schematic (does not use the results). (a) A real stone forest: on a soil-covered plateau, recharge that
carries soil CO₂ gathers in the joints and dissolves them below the soil (left); later the soil is
stripped and pillars whose walls are joint faces appear (right). (b) How ENCflow represents it (a section
across the joints; one column = one 2 m cell). Left: initial state. Joint cells have soluble fraction 6,
the others 1, under 1 m of soil. The rain of 0.228 mm/h is below the capacity of 40 mm/h, so all of it
soaks in. Middle: the state after 5 kyr computed from the dissolution formula alone,
w = k_d·f_sol·F·morfac (k_d = 1.2×10⁻⁴, F = infiltration = rain). The bedrock surface lowers by
0.24 m/kyr in cells of fraction 1 and by 1.44 m/kyr in joint cells, the surface by 0.9 times that, and the
soil thickens by the residue (0.1 times). Right: one cleft enlarged, showing the rule by which the part of
H_w, the largest drop to the cells and circle points of the disc (radius r_c = 4 m from the wall cell),
above H_c = 8 m collapses into talus in the cleft and
dissolution takes the talus first (amounts illustrative). The soil on the wall falls with it, counts as
talus and dissolves as talus (a simplification: the talus material is not distinguished).
(c) Rules and values. Collapse is judged on the drop of the surface z. The cleft in the surface deepens at
1.08 m/kyr (1.2 m/kyr in the bedrock surface) and reaches H_c after about 7.4 kyr, when collapse begins.
(d) A step to the neighbour stands up to H_c, so on a 2 m grid the wall angle is at most
atan(8/2) ≈ 76°. In the results, the levelling-off of the cleft depth in the surface (around 8 m) and the
largest step between neighbouring cells of the surface (8.0 m = 76°) correspond to H_c in (c) and to the
limit in (d).

## Geometry and settings

![Settings](figs/setup.png)

Settings drawn from the inputs (joints.txt, z.txt, param.txt), not from results. Left: joint map (joint
cells of soluble fraction 6 are 23.5 % of the domain; dashed = the section at y = 109 m, which runs
through the middle of the pillars between two joint lines of constant y, the same as in sections.png of
the results). Upper middle: initial section at y = 109 m (plateau z = 30 m, brown = soil 1 m, dark grey =
joint cells). Lower middle: rain of 0.228 mm/h against the infiltration capacity of
40 mm/h and the soil → conduit-layer exchange of 20 mm/h (log scale). The rain is two orders of magnitude
smaller than both, so all of it soaks in and the soil never saturates. Right: summary of the settings (the
same values as the table below).

| Item | Value |
|---|---|
| Domain and grid | 200 × 200 m, Δx = 2 m (100 × 100 cells), walls on all sides |
| Initial terrain | Flat plateau z = 30 m (relief of correlation length 10 m and standard deviation 0.1 m) |
| Joints | Lines of constant x every 14 m and of constant y every 18 m (each line jittered by ±1 cell), one cell wide, soluble fraction 6. Joint cells are 23.5 % of the domain |
| Soil and infiltration | Soil 1 m (sy 0.2), Green-Ampt 40 mm/h (all rain infiltrates, no runoff). The soil water leaks to the conduit layer at 20 mm/h |
| Rain | The annual mean rain 2000 mm/yr = 0.228 mm/h given steadily (quasi-steady forcing) |
| Dissolution | c_eq = 300 mg/L, ρ_r = 2500 → k_d = 1.2×10⁻⁴, proportional to infiltration, residue fraction 0.1 |
| Collapse | rf_hc = 8 m, rf_rc = 4 m (disc of radius 2 cells), talus repose 35°, relax 0.5, bedrock mode, cap 0.5 m per edge and update |
| Time | dt = 10 s, landform update every 10 min × morfac 1.2×10⁵. 60 days = 19.7 kyr of landform time. Output every 10 days. About 15 minutes (4 threads) |

## How to run

```
cd examples/stone_forest
make                                        # link to the executable and inputs (make_terrain.py writes z.txt and joints.txt)
make run                                    # main case (about 15 minutes)
python3 plot_setup.py                       # figs/mechanism.png, setup.png (does not use the results)
python3 plot_results.py | tee analysis.txt  # figs/maps, sections, stats.png and the tables
```

With the argument `en` the figures are drawn with English labels into en/figs/
(`python3 plot_setup.py en`, `python3 plot_results.py en`).

## Results

![Joint map and the final surface, bedrock surface and soil thickness](figs/maps.png)

Top left: joint map (input). Top right: hillshade of the final surface. Bottom left: final
bedrock surface z − sd (pillars and clefts). Bottom right: final soil thickness (in the clefts,
sunk soil and the residue of the talus; in the middle of the pillars, the initial soil and the
residue of dissolution).

![Evolution of an x-section](figs/sections.png)

Evolution of the x-section at y = 109 m, a row through the middle of the pillars (dashed: final
bedrock surface).

![Time series of the cleft depth, the number of pillars and the talus volume](figs/stats.png)

Cleft depth (median of the non-joint cells minus median of the joint cells; solid = bedrock
surface, dashed = surface, dotted = critical height H_c), number of pillars (connected regions of
the bedrock surface above plateau − 5 m) and talus volume through time.

Tables (`plot_results.py`; landform time 19,713 years):

| Item | Value |
|---|---|
| Dissolved rock (ledger) | 410 941 m³ (of which 117 032 m³ = 28 % dissolved as talus) |
| Rock moved by collapse (ledger; bulk) | 123 159 m³. Final talus 1 m³ (it dissolves away) |
| Loss of surface volume | Σ(z₀ − z)Δx² = 369 847 m³ = dissolution × (1 − 0.1) (all digits agree) |
| Plateau (median of non-joint cells) | 30.0 → 22.7 m (370 mm/kyr; dissolution alone gives 0.9 × 240 = 216 mm/kyr, the rest is collapse of the pillar edges) |
| Denudation of joint cells / non-joint cells | 15.2 m / 7.3 m (ratio 2.1; smaller than the prescribed ratio 6 because collapse fills the clefts) |
| Cleft depth (bedrock surface) | 0 → 7.9 m (6.6 kyr) → 10.0 m (9.9 kyr) → 11.7 m (20 kyr) |
| Cleft depth (surface) | 7.1 m (6.6 kyr) → 8.6 m (9.9 kyr) → 7.9 m (20 kyr) |
| Lowering of the surface by distance from the joint cells (20 kyr) | joints 15.2 m, 1 cell 8.1 m, 2 cells 6.4 m, 3 cells or more (outside the collapse disc; 18 % of the non-joint cells) 4.3 m |
| Number of pillars | 180 (constant after 6.6 kyr) |
| Wall step (largest difference to an axis neighbour) | surface 8.0 m (76°), bedrock surface 11.9 m (80°) |

- **The clefts deepen and the pillars stand (to about 10 kyr)**: the joint cells dissolve six
  times faster and the cleft depth grows at about 1.2 m/kyr. At 6.6 kyr the clefts reach about
  8 m and the plateau is split into 180 pillars.
- **Collapse holds the cleft depth in the surface at H_c (after 10 kyr)**: once the cleft walls
  (both sides of the one-cell-wide clefts) exceed the critical height of 8 m they collapse, the
  debris dissolves in the clefts (28 % of all dissolution is talus) and its residue stays there.
  **The cleft depth in the surface levels off around H_c, from 8.6 m at 9.9 kyr to 7.9 m at
  20 kyr**, and the clefts and the pillar edges go down together (sections). The bedrock of the
  joint cells keeps dissolving below the soil and residue gathered in the clefts (3.8 m at
  20 kyr), so the cleft in the bedrock surface is deeper by that amount and deepens slowly after
  10 kyr, at about 0.2 m/kyr (10.0 → 11.7 m).
- **The middle of the pillar tops stays high**: the two edge cells of a pillar, whose collapse
  disc (radius 2 cells = r_c) reaches the cleft, collapse so as to keep their drop to the cleft
  within H_c and go down with the cleft (surface lowering of 8.1 m and 6.4 m at 20 kyr). The
  middle of the pillar, outside the disc (3 cells or more from the cleft), lowers by
  dissolution alone (4.3 m = 0.24 m/kyr × 0.9 × 19.7 kyr) and keeps its soil (1.5 m: the initial
  1 m and the residue), so the pillars become stepped, their middle about 4 m above the edges
  (sections; narrow pillars lie inside the disc up to their middle and are lower).
- **Wall angle**: the largest step between neighbouring cells of the surface is 8.0 m, the
  limit atan(8/2) = 76° on a 2 m grid where collapse allows a step up to H_c. Collapse is judged
  on the drop of the surface z, so as soil gathers in a cleft the bedrock wall grows taller by
  that amount, and the largest step of the bedrock surface is 11.9 m (80°).

## What this model cannot represent (differences from the real phenomenon)

- **The pillar arrangement is an input**: the joint positions and the solubility multiplier are
  given in preprocessing. The model has no mechanism by which dissolution concentrates
  spontaneously along flow paths (transport of dissolved load with rate-limited dissolution).
- **No stripping of the soil**: the soil rides on the surface lowered by dissolution; at the
  pillar edges it falls into the clefts with the collapse, and 1.5 m of soil (the initial 1 m and
  the residue) remains in the middle of the pillars. In real stone forests the soil is stripped
  and the pillars are exposed (dry-slope erosion or bed load could represent this, but this
  example does not move the soil).
- **The clefts are one cell wide**: the joints were given one cell wide, so the clefts start 2 m
  wide and widen by collapse. Real cleft widths follow the opening of the joints and the lateral
  spread of dissolution.
- **The step on the pillar tops is set by the radius of the collapse disc**: the width of the step by
  which the middle of a pillar stays above its edges (the two edge cells) is set by the radius
  r_c = 4 m of the disc that measures the free-face height. It does not represent the shape of
  real pillar tops. If the measure is the window (`rf_iso = 1`, which looks as far as the corner
  cells beyond r_c), the two edge cells read deep parts of the cleft floor (such as where clefts
  cross) diagonally, and their lowering at 20 kyr is 0.4 to 0.7 m larger (8.5 m and 7.1 m).
- **The coefficients are not calibrated**: the multiplier 6 is a provisional value expressing
  that joint zones dissolve faster. The 20 kyr of this example is short against the formation time
  of stone forests (hundreds of kyr); it is set to show the levelling-off of the cleft depth in the
  surface.

## Starting points for sensitivity experiments

- `FSOL_JOINT` (joint multiplier) and `SPACING_X/Y` (pillar width) in `make_terrain.py`: how fast the clefts deepen and how thick the pillars are.
- `rf_hc` (critical height): upper limit of the cleft depth in the surface (the pillar height). `rf_rc`: width of the pillar edges that go down with the cleft (disc radius ⌈r_c/Δx⌉ cells; 0 means only the step to the neighbouring cell).
- `dissol_fres` (residue fraction): how much residue fills the clefts. With 0 the clefts no longer fill by the dissolution of the talus.
- `tt_c` and `morfac`: landform time (more than 10 kyr to see the levelling-off of the cleft depth in the surface).

## Related

- [Erosion of slopes and landforms over long times](../../../docs/en/users_guide/landscape.md) (primer: how cliffs retreat and how limestone dissolves)
- [examples/karst](../../karst/en/README.md) — doline fields; [examples/tower_karst](../../tower_karst/en/README.md) — towers and base level
- [docs/en/users_guide/geomorph.md](../../../docs/en/users_guide/geomorph.md) "Limestone dissolution", "Rockfall and talus"
- [test/dissol](../../../test/dissol/) (configuration H = multiplier of the soluble fraction), [test/rockfall](../../../test/rockfall/) (talus dissolution)

## References

- Ford, D. and Williams, P. (2007): *Karst Hydrogeology and Geomorphology*. John Wiley & Sons, Chichester.
- Knez, M. and Slabe, T. (2001): The lithology, shape and rock relief of the pillars in the Naigu stone forest (Lunan karst, Yunnan, China). *Acta Carsologica*, 30(1), 13–24.
