# Where drifting objects go (fn_drifters)

> English mirror of docs/users_guide/drifters.md. The Japanese file is the master copy.

[Back to the user's guide index](../users_guide.md)

Answers, with a probability map, where ships, cars and containers that a tsunami, storm surge or flood sweeps away tend to go. Instead of
following the objects one by one, it carries the expected number in each cell with the flow, spreads it, and stops it in shallow water. With
one ship, the result is the probability that the ship is in each cell. With several hundred ships, it is the expected number of ships per
cell. ENCflow alone does the computation; Python is not needed.

If `fn_drifters` is not given, neither the results nor the cost of the computation change.

**Contents**

- [What is computed](#what-is-computed)
- [Enabling and settings](#enabling-and-settings)
- [Choosing the settings](#choosing-the-settings)
- [Output and checks](#output-and-checks)
- [Reading the results](#reading-the-results)
- [Combinations and constraints](#combinations-and-constraints)
- [Tests and examples](#tests-and-examples)
- [What it cannot do and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)

## What is computed

The destination of one ship cannot be named as a single point. Even in basin experiments repeated under the same conditions, drifting objects
end in different places each time. The destination is therefore given as a probability distribution (for the reasons and the literature, see
[where drifting objects go, explained](drift_prediction.md)).

Objects with the same starting point and draft form one **group**, and each group is computed separately. The number of a group is always
divided into the following five parts, whose sum stays equal to the initial number.

![The five parts of the number of drifting objects, and what happens at a shallow shore, in a thin overflow and in a backwash](../../figs/drifters_scheme_en.svg)

| Part | Meaning |
|---|---|
| waiting | Has not started to move yet (moored, on dry land, or before the starting time) |
| floating | Carried at the depth-averaged velocity, and spreading |
| stranded | At rest, because the water became shallower than the draft. Drifts again when the depth returns to the draft or more |
| left | Went out of the computational domain, into the sea of the sea mask, into a prescribed-stage cell, or into a dam capture zone. Does not return |
| arrived | Reached a zone that was set as the end of the drift. Does not return |

- **Motion**: The objects move at the same speed as the water. The lag behind the water, the heading and the size are not computed.
- **Spread**: What cannot be known about the destination of one ship is represented by diffusion. The coefficient is
  $`K = \alpha\,u_* h + K_0`$ ($`u_*`$ is the friction velocity, $`h`$ the water depth, $`\alpha`$ is `df_disp`, and $`K_0`$ is `df_diff`).
  This one coefficient has to stand not only for the eddies that the grid does not resolve, but also for differences in heading and size and
  for the small errors of the computed flow.
- **Shallow water**: The objects pass the edge between two cells only where the depth of the water crossing it is at least the draft (the higher
  of the two water surfaces minus the higher of the ground levels and the levee crest). At a shallow shore they stop in front of it (still
  floating, and free to move along the shore), and they do not cross a thin overflow of a levee or a quay. If the crossing depth is enough, they
  also enter a shallow cell below a step. If the depth of the cell they are in is less than the draft, they are stranded there (both below a step
  and when the water draws down).

The equations, the way they are solved and the basis of the coefficient are in
[the explanation, §5.1](drift_prediction.md#51-where-drifting-objects-go-as-probabilities-computational-core).

**When to use this and when to use a similar function**

| What you want to know | Function |
|---|---|
| Probability of the destinations of ships, cars and containers, and of reaching a place where they cause trouble | This chapter |
| Heading of each ship, tension of mooring lines, contact, sliding along the bed | BMI sample [`drift_ships.py`](../../../bmi/README.en.md#sample-for-drifting-and-moored-ships) (needs Python) |
| Amount of debris from destroyed houses, and where it piles up | [Building destruction and debris](bldgdebris.md) |
| Production of driftwood, capture at bridges and other structures, backwater | [Driftwood](driftwood.md) |

## Enabling and settings

Write `fn_drifters` in `&list_sysparam`, and the starting point and the draft in `&list_drifters`. For one ship, this is enough.

```
&list_sysparam
  fn_drifters = '-'          ! read &list_drifters in the same file
/
&list_drifters
  df_x = 1250.0              ! centre of the starting circle (m)
  df_y = 830.0
  df_radius = 20.0           ! radius of the area in which the starting point is unknown (m)
  df_draft = 1.5             ! draft (m)
/
```

It is best to **set three groups with different spreads side by side**. Little evidence supports the coefficient of the spread, so one map
alone should not decide the conclusion.

```
&list_drifters
  df_x = 3*1250.0            ! three groups at the same starting point
  df_y = 3*830.0
  df_radius = 3*20.0
  df_draft = 3*1.5
  df_disp = 20, 2, 50        ! coefficient of the spread. 20 is the default
/
```

**Different objects can also be set side by side.** Groups do not affect each other, so one computation of the flow can follow many kinds of
objects at once (the values only show how to write them).

```
&list_drifters
  ! group 1: a ship that stays moored until the flow exceeds 2 m/s
  df_x(1) = 1250.0, df_y(1) = 830.0, df_radius(1) = 5.0, df_draft(1) = 1.5
  df_vstart(1) = 2.0
  ! group 2: 12 ships somewhere in an anchorage. The result is the expected number of ships per cell
  df_x(2) = 1400.0, df_y(2) = 860.0, df_radius(2) = 60.0, df_draft(2) = 2.0
  df_count(2) = 12
  ! group 3: cars in a parking lot, placed with a raster of the number per cell
  fn_dfn(3) = 'cars.txt', df_draft(3) = 0.6
  ! group 4: probability that the ship of group 1 ever reaches zone 1 (a fairway)
  df_x(4) = 1250.0, df_y(4) = 830.0, df_radius(4) = 5.0, df_draft(4) = 1.5
  df_vstart(4) = 2.0
  df_absorb(4) = 1
  ! raster of the zone numbers (0 = outside of the zones)
  fn_dfzone = 'zone.txt'
/
```

| Parameter | Default | Meaning |
|---|---|---|
| f_drifters | 1 | 0 disables temporarily while keeping the file |
| df_x(n), df_y(n) | — | Centre of the starting circle of group n (m). [Absolute coordinates](coordinates.md) with georeferencing, otherwise coordinates from the south-west corner of the domain |
| df_radius(n) | 0 | Radius of the circle (m). The number is placed uniformly in the circle. With 0, all of it is placed in the cell of the centre |
| df_count(n) | 1 | Number placed in the circle. With 1, the result is the probability of that one object |
| fn_dfn(n) | — | Instead of the circle, places a distribution of the number per cell (same matrix format as the terrain). The sum is the number of the group. Cannot be combined with the circle or df_count |
| df_draft(n) | (required) | Draft (m). The objects stop where the water is shallower than this, and float and move where it is at least this deep |
| df_tstart(n) | — | Time when they start to move (s, same time axis as `t0` and `tt`). From the beginning if omitted |
| df_vstart(n) | — | Flow speed at which they start to move (m/s), for example the speed at which moorings break. The speed is not checked if omitted |
| df_disp(n) | 20 | Coefficient of the spread $`\alpha`$ (multiple of friction velocity × depth). With 0 they only move with the water |
| df_diff(n) | 0 | Constant part $`K_0`$ of the coefficient of the spread (m²/s) |
| fn_dfzone | — | Distribution of the zone numbers (integers 0 to 999; 0 = outside of the zones) |
| df_absorb(n) | 0 | Number of the zone where the drift ends on arrival. 0 means none |
| f_df_out | 1 | 1 = write the maps (Pf, Ps, Pt), 0 = write only `drifters.csv` |

- Number the groups from 1 without gaps (up to 1000). A value that is omitted takes the default of the table, not the value of group 1.
- The starting point cannot be on a cell that is not computed or in the sea of the sea mask. If part of the circle is there, the number is
  spread over the rest of the circle, and the share is shown on the screen.
- Settings such as no starting point, no draft, or both a circle and a distribution stop the run at the start with the reason.
- The [sample input](../../../examples/List_samples/en/list_drifters.txt) shows every item.

## Choosing the settings

### Draft

- For a **ship**, use the draft of its specifications. It depends on whether the ship is loaded or empty.
- For **containers and other boxes**, assume that they float upright and estimate mass ÷ (density of water × length × width).
- For a **car**, a guide value is the depth to which the body sinks by the same formula, plus the clearance under the floor. This holds before
  water enters the car; it changes afterwards.

The estimates for boxes and cars are guide values of this guide that come from the balance of forces alone. They have not been checked with real
cars or containers. In places with shallow water or much overflow, the draft changes the destination. Set two groups side by side, one with a
small and one with a large draft, and look at the range.

### Radius of the starting point

`df_radius` is not the size of the ship but **the area in which its initial position is unknown**: a few metres for a ship moored at a quay, or
the size of the anchorage for a ship somewhere in it. Near a place where the flow divides, a small difference in the starting point changes the
destination, so do not make it too small. If the type of ship or the time of day decides the place, give a distribution with `fn_dfn`.

### Coefficient of the spread

The default `df_disp` = 20 is a guide value chosen from [one experiment](../../../examples/drifting_ships/en/README.md) with ships floating in a
1:100 model of a bay. It has not been checked at full size. **Set 2, 20 and 50 side by side and look at the range of the results.** If the three
lead to different conclusions, the answer cannot be decided.

Table 1. Standard deviation of the spread (m) after 1 km in a straight flow. Estimate of this guide with $`\sqrt{2 K X / U}`$ (roughness
coefficient 0.025; does not depend on the flow speed)

| Depth | df_disp = 2 | 20 (default) | 50 |
|---|---|---|---|
| 2 m | 24 | 75 | 118 |
| 5 m | 35 | 109 | 173 |
| 10 m | 46 | 146 | 231 |

The spread grows with the square root of the distance: after 4 km it is twice the values of the table. The fan of ±22.5° that was found in the
surveys of the 2011 tsunami corresponds to a standard deviation of about 207 m at 1 km
([explanation, §3](drift_prediction.md#3-size-and-shape-of-the-spread)). The spread due to turbulence measured in basins and channels is 0.001 to
2 times friction velocity × depth. The default is larger because this coefficient also has to stand for differences in heading and size and for
the small errors of the computed flow.

A larger spread makes errors less visible, but the map comes closer to "it can go anywhere", which is of no use. It does not make up for a computed
flow that is far off.

### Conditions for starting to move

- With both `df_tstart` and `df_vstart`, the objects start to move in the cells where the time has passed, the flow speed is exceeded and the depth
  is at least the draft. The flow speed is checked only when they start. Whether stranded ships float again is decided by the depth alone.
- This function does not compute when mooring lines break. Set groups with different flow speeds side by side, or compute the tension with the BMI
  sample.

### Zones and ending the drift on arrival

If `fn_dfzone` is a distribution in which places where drifting objects cause trouble are numbered (fairways, water intakes, bridges, the front of
gates), the number in each zone comes out as a time series.

- With the zones alone, the values of `drifters.csv` are the numbers that are **in the zone at that time**. What only passed through does not
  remain.
- With a zone number in `df_absorb`, what arrives is taken out there and counted. The final value is the **probability of ever arriving**.
- Ships that arrive disappear and do not drift on. For two or more zones, set the group with the same starting point side by side, one for each
  zone.
- If the starting point is inside the zone where the drift of that group ends, the part inside is counted as arrived when it starts to move.
- Do not put a zone on prescribed-stage cells or on the sea cells of the sea mask. What reaches them is counted as "left" before it can arrive, so
  it is neither in the number of the zone nor in the number that arrived (a warning appears at the start if a zone overlaps them).

### Time step and cost of the computation

The spread is solved explicitly, so a larger coefficient needs a smaller time step.

- If `df_diff` is too large, the run stops at the start and shows the limit that can be used.
- The part due to `df_disp` changes with the flow. The coefficient is reduced only in the cells that exceed the limit, and a warning appears on the
  screen. If there are many warnings, make `dt` smaller and check that the result does not change. In the example of the bay model
  ([drifting_ships](../../../examples/drifting_ships/en/README.md#probability-maps-with-encflow-alone)), halving `dt` raised the probability of going
  out to sea by up to 9 points with a coefficient of 50 and up to 2 points with 20.
- The cost grows almost in proportion to the number of groups. With groups spread over the whole water area, the computing time rose by about
  20 % for one group and to 2.2 times for nine (a tank of 40,000 cells; for one group in a basin of 800,000 cells, also about 20 %). Only the area
  where the objects are is computed, so the cost is smaller while that area is small.
- To compute many times with ships placed in different places, save the state of the warm-up before the water starts to move, and add
  `fn_drifters` when you [restart](restart.md) from it.

### Conditions of the flow

The spread of this function does not represent the differences caused by the source of the tsunami, the tide, whether buildings stand, or the size of
the grid. Compute the flow separately for each condition and set the maps side by side
([explanation, §6](drift_prediction.md#6-how-to-use-it)).

## Output and checks

| File | Content |
|---|---|
| `Pf<group>_0001`… | Expected number per cell: all of waiting, floating and stranded. With one ship, the probability that it is in that cell at that time |
| `Ps<group>_0001`… | The part of it that is at rest (waiting and stranded) |
| `Pt<group>_9999` | Expected time spent in the cell (number × seconds). Large where the objects often pass and where they stay long |
| `drifters.csv` | Time series of the parts of each group and of the number in each zone (at the interval `dt_recrd`) |

- The numbers of the files mean the same as in the other distributions ([input and output formats](io.md)). `Pf1_0000` is the initial state and
  `Pf1_9998` the state of the last step.
- Bil (`f_output_mode` = 2) or GeoTIFF (4) is recommended. The default text has four decimals, so probabilities below 0.00005 per cell become 0.

**Columns of drifters.csv**

| Column | Meaning |
|---|---|
| time_s, group | Time (s) and number of the group |
| floating, stranded, waiting | Numbers that are floating, stranded and waiting |
| left, arrived | Numbers that left and arrived (totals from the beginning of the computation) |
| zone0, zone1, … | Number in each zone (if `fn_dfzone` is given). zone0 is outside of the zones. For a zone where the drift ends, it includes the number that arrived |

**On the screen**: At the start, the number of zones, the settings of each group, the position and the number of cells of the starting point, and the
share that is afloat at the start are shown. If the share afloat is not 100 %, the starting point overlaps a shore or shallow water. At the end, the
parts and the shares by zone are shown. The lines of group 1 in the example
[drifting_ships](../../../examples/drifting_ships/en/README.md) are:

```
drifters: 3 zone(s) (numbers up to 3, 28371 cells)
drifters: group 1: draft 0.010 m, spread K = 20.000 u* h, ends on arrival in zone 1
drifters: group 1 starts at (6.39, 2.15), radius 0.300 m (208 cells), count 1.000
drifters: group 1: 100.0 % is afloat at the start (water depth >= draft)
drifters: group 1 at the end: floating 66.2 %, stranded 5.0 %, waiting 0.0 %, left 0.0 %, arrived 28.9 %
drifters: group 1 at the end: outside of the zones 0.0 %, zone 1 28.9 %, zone 2 59.1 %, zone 3 12.0 %
```

**Restart**: The state is saved in `drifters.dat`. A restarted computation continues from the saved distribution and does not use the settings of the
starting point and the number of objects. `df_tstart` acts only on groups that were still waiting for that time when the state was saved. The run
stops if the number of groups differs, or if the zone of `df_absorb` is changed after some of the group has arrived. `Pt` counts from the time of the
restart. If the saved computation had no drifting objects, they are placed at the starting point at the time of the restart (when a computation
without drifting objects saves its state, an old `drifters.dat` in the same place is deleted).

## Reading the results

- **Read the share of a zone, not the probability of one cell.** The value per cell changes with the size of the cell. With half the grid spacing it
  becomes about 1/4. If no zone can be chosen, add up the cells from the highest probability and draw the area where the sum reaches 50 % or 90 %;
  this gives a map that does not depend on the grid.
- **Do not read 0 as "it does not come here".** Where the computed flow is wrong, a place that many ships really reach can show 0.
- **The probability holds under the assumptions that were made**: for this flow, this area of starting points and this coefficient of the spread. It
  is not the frequency with which it really happens.
- **In a distribution with two separate peaks, the mean position has no meaning.** Between the part that goes out to sea and the part that goes inland
  is a place that almost nothing reaches.
- **Look at the final `Ps` to see where ships tend to run aground.** If the run ends before the water has drawn down completely, the part that would
  be stranded later is missing.

## Combinations and constraints

- Only the ENC grid can be used (with the STG grid the run stops at the start). It cannot be combined with [nesting](nest.md) or with a `morfac` other
  than 1.
- **Drifting objects do not change the flow.** The effect of a group of stopped ships that dams up the flow has to be given separately, for example
  with the [drag of building groups](geoinfo.md).
- **Do not make the water inside a harbour part of the sea mask.** The sea cells of the sea mask for the [tide](tide.md) only prescribe the water
  level: ships cannot be placed there, and ships that drift in count as "left". Make only the offshore end the sea.
- **Levees and walls**: The height of the terrain and the crests of river levees (virtual walls) and of coastal dikes are used to decide the depth of
  the water that crosses an edge.
- **Structures**: Pumps, culverts and diversions carry only water. The drifting objects stay on the intake side. What enters a dam capture zone counts
  as "left".
- **Sediment**: The depth is that of the mixture including the sediment (objects also float in a [debris flow](geomorph.md)).
- The results are identical bit by bit for any number of MPI ranks and threads.

## Tests and examples

- [test/drifters](../../../test/drifters/en/README.md): Compares the spread in a uniform flow, the distribution in a still pool, stranding and
  refloating on a tidal flat, the time of arrival in a zone, a thin overflow, and the probabilities at a fork with analytical solutions, hand
  calculations and the ratio of discharges.
- [examples/drifting_ships](../../../examples/drifting_ships/en/README.md#probability-maps-with-encflow-alone): Comparison with an experiment (scale
  1:100) in which model ships floating in a bay were carried by a tsunami. In the shallow case, where the water draws down, the order of the three
  starting points by the share that goes out to sea agrees with the experiment (49, 29 and 3 % computed; 60, 14 and 0 % in the experiment). In the deep
  case, too little goes out to sea from the starting point where most ships do (48 % computed, 93 % in the experiment). With coefficients of the spread
  from 2 to 50, this share changes from 2 to 69 %.

## What it cannot do and the limits of accuracy

- **It has not been checked at full size.** The only experiment used for comparison is one 1:100 model of a bay.
- **Errors of the computed flow do not show on the map.** In the deep case of the model bay, 93 % of the ships that start in the circle on the side away
  from the breakwater went out to sea in the experiment, but 48 % do in the computation with the default spread. On the 4 cm grid, the flow along the
  side wall towards the sea comes out too weak
  ([reason](../../../examples/drifting_ships/en/README.md#why-too-few-ships-go-out-to-sea-in-case-1)).
- **The lag behind the water and the momentum of the objects are not included.** They move at exactly the speed of the water, both where the flow gets
  faster and where it gets slower. The heavier the object, the more its real motion differs
  ([guide values of the lag](bldgdebris_models.md#6-how-fast-debris-is-carried-and-its-lag-behind-the-water)).
- **The difference between the flow near the surface and the depth-averaged flow is not included.** The objects move at the depth-averaged velocity,
  so they move more slowly than in reality where the water near the surface runs faster. The fresh water that flows over a [salt wedge](salt.md) in a
  river mouth is one example.
- **Sliding along the bed and running up onto shallow ground by momentum are not included.** The objects do not pass an edge where the crossing depth
  is less than the draft, and stop where they are when the depth there falls below the draft.
- **Size and heading are not included.** Objects pass channels and gaps under bridges that are narrower than the ship, if the water is deep enough.
- **Contact and jamming between the objects are not included.** Where they cover more than about 10 % of the water surface, the result can depend on
  their number ([explanation, §1.3](drift_prediction.md#13-probability-share-and-density)).
- **Wind, sinking, capsizing and flooding are not treated.**
