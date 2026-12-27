# reservoir_sediment (part 1) — 20 years of sedimentation in a reservoir

English mirror of examples/reservoir_sediment/sedimentation.md

[日本語](../sedimentation.md) | [entry page of the example](README.md) | Part 2: [flushing with the gate open](flushing.md)

A dam reservoir traps the sediment carried from upstream, and the volume available to store water shrinks year by year
(reservoir sedimentation). Coarse gravel builds a delta at the upstream end of the reservoir, while fine silt is carried
deep into the reservoir before it settles. This page computes 20 years of sedimentation in a reservoir modelled on a
dam with a flushing gate on a steep river, and compares the result with the deposit shapes observed in Japanese dams and
with theoretical values derived from the model's own equations.

It looks at how the deposits build up (the shape and advance of the delta, the loss of storage capacity, the rise of the
river bed upstream of the reservoir), at a reservoir operated at a lower water level, an inflow rich in fines and the trap
efficiency of the suspended load (turbidity) against settling theory, and checks the grid spacing. The state after 20 years
is saved and becomes the initial condition of the flushing in [part 2](flushing.md).

The values are schematic, chosen to make the phenomena easy to see; this is not a reproduction of any particular dam.

**Contents**

- [What happens in real reservoirs](#what-happens-in-real-reservoirs)
- [Mechanisms needed](#mechanisms-needed)
- [Settings](#settings)
- [How 20 years of deposits build up (base case)](#how-20-years-of-deposits-build-up-base-case)
- [Loss of capacity, and the effect of the operating level and of fines](#loss-of-capacity-and-the-effect-of-the-operating-level-and-of-fines)
- [Trap efficiency of the turbidity and settling theory](#trap-efficiency-of-the-turbidity-and-settling-theory)
- [Check of the grid spacing](#check-of-the-grid-spacing)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)

## What happens in real reservoirs

- **How the sediment sorts**: of the sediment carried by floods, coarse material such as gravel deposits in the upstream
  part of a reservoir and the finer material deposits farther into it. A large sediment inflow builds a distinct delta;
  a small one deposits parallel to the original river bed. An inflow rich in fines also tends to deposit in parallel,
  and dams whose reservoir life (total capacity / annual sedimentation) is shorter than 600 years and whose deposits are
  at least 40 % sand and gravel tend to form distinct deltas (Suetsugi 2022).
- **The shape of the delta**: the slope of the delta top (topset) is commonly 1/4-2/3 of the original river-bed slope,
  and that of the delta front (foreset) 1/10-1/40. At Sakuma Dam on the Tenryu River the topset is 1/790 (about 1/3 of
  the original slope), the foreset 1/33, the delta is about 40 m high, and its shoulder (the edge between topset and
  foreset) lies close to the sediment-passing water level (the level kept during floods). The front advances 120-160 m a
  year on average (Suetsugi 2022). The delta slows down as it advances, because the water becomes deeper and the
  reservoir wider.
- **Fine sediment**: between the shoulder and the dam, fine cohesive material (wash load) deposits (Suetsugi 2022). The
  fraction of the turbidity that stays in the reservoir (trap efficiency) is set by the ratio of the reservoir size to
  the discharge and the settling velocity: the smaller the reservoir and the finer the particles, the more passes the
  dam.

The reservoir of this example has a reservoir life of 7.5 million m³ / 0.43 million m³ = 17 years and two thirds of its
sediment inflow is gravel, so it falls in the conditions that form a distinct delta.

## Mechanisms needed

| Real phenomenon | How ENCflow represents it | Settings |
|---|---|---|
| Floods roll gravel along the bed, and it deposits at the upstream end of the reservoir where the flow slows down | Bed load (MPM formula) and the bed continuity equation. The original bed does not erode (soil depth 0); only the deposited sediment moves | `f_fluvial = 1`, `f_qbform = 2`, `fluv_d50`, `fn_sd` |
| Silt is carried in suspension and settles in the slow, deep part of the reservoir | Advection of the suspended concentration (carried by discharges that do not mix it with the neighbouring rows), with entrainment and settling | `f_suspend = 1`, `susp_wf`, `inflow_cs`, `f_scalar_flux = 1` |
| Silt deposited on the bed is entrained at a different rate from the gravel | Ledger of bed fines (the thickness of the bed that moves as suspended load) | `f_bedfines = 1`, `fines_la` |
| Gravel rolls down the delta front, and steep faces slump | Bed-slope correction of the bed-load direction, and angle-of-repose avalanching | `fluv_slope = 1`, `f_repose = 1`, `repose_phi` |
| Gravel is carried along the paths of the water | Bed load distributed along the discharge of the water (no checkerboard bumps with a two-cell period grow in steep channels) | `fluv_route = 1` (the default) |
| Gravel on the bed of a deep reservoir does not climb the face of the dam | On climbing steps the edge shear is capped at the supplying cell's own value | `fluv_stepcap = 1` |
| The dam and its spillway | Represented by the terrain (crest two cells thick; spillway crest at the normal water level). Structures (weirs, gates) do not carry sediment and are not used | `fn_z` |
| Decades of landform change | Morphological acceleration factor (the hydraulics are solved in real time, only the landform change is multiplied by 100) | `morfac = 100` |

The equations and the sources of the defaults are in the users guide chapters
[Sediment and Landform Change](../../../docs/en/users_guide/geomorph.md) and
[Sediment transport, hillslope and long-term processes](../../../docs/en/users_guide/sediment.md).

## Settings

The reservoir, 3 km long with a storage capacity of 7.5 million m³, is a valley with a slope of 1/100 and a floor 140 m wide,
closed by a dam 36 m high. For 10 days a year, a flood of 200 m³/s brings in 170,000 m³ of gravel and 90,000 m³ of silt
(solid; 430,000 m³ together in bulk, with the pores). The water of the flood passes over the spillway of the dam (crest 130 m
= normal water level). The grid spacing is 20 m, and one year is computed in 2.4 hours by speeding up the landform change by a
factor of 100.

The figure of the setup and the detailed values of the terrain, the dam and the inflow are under
[Common settings](README.md#common-settings) on the entry page of the example. The list of cases and how to run them are also
there, under [Cases](README.md#cases) and [How to run](README.md#how-to-run).

## How 20 years of deposits build up (base case)

![Profiles of the base case](figs/profile.png)

Top: longitudinal profiles of the mean elevation of the valley floor (140 m wide) after 1, 5, 10, 15 and 20 years.
Bottom: the delta after 20 years with the observed ranges (brown band: topset at 1/4-2/3 of the original river-bed
slope; blue band: foreset at 1/10-1/40; Suetsugi 2022) and the theoretical equilibrium slope (dashed).

- **A delta forms and advances**: the gravel builds a delta at the upstream end of the reservoir (around x = 2.0 km,
  where the original bed meets the normal water level), and its shoulder advances from x = 2.42 km (2,540 m from the
  dam) after 1 year to x = 4.06 km (905 m from the dam) after 20 years (86 m a year on average; the front of Sakuma Dam
  advances 120-160 m a year). The advance slows down deeper into the reservoir (150 m a year in the first 5 years, 55 m
  a year in the last 5), because the water gets deeper.
- **Topset slope**: after 20 years the topset slope is 0.0029 (0.29 times the original slope), inside the observed range
  of 1/4-2/3 and close to Sakuma Dam (about 1/3). The equilibrium slope derived from the model's own equations (normal
  flow and MPM; the slope at which the flood of 200 m³/s carries 0.2 m³/s of gravel) is 0.0030-0.0032 (0.30-0.32 times)
  for valley-floor widths of 140-200 m, and the computed topset agrees with it closely (gentler by 10 % or less;
  0.0025-0.0030 throughout the 20 years).
- **Shoulder height**: the delta shoulder forms at 131.1-132.1 m (except in years 18 and 19, when the front had a step
  partway down), about the reservoir level during floods (about 132 m, about 2 m above the spillway crest); observations
  also place the shoulder near the sediment-passing level, the level kept during floods.
- **The front is steeper than observed**: after 20 years the foreset slope is 0.24 (1/4; from the second year it
  fluctuates between 1/3 and 1/10 from year to year; in the first year, with a small delta, it is 1/20), several times
  steeper than the observed 1/10-1/40. The front is a gravel face that slumps once it exceeds the angle of repose (30°),
  and spans only 2-5 cells on the 20 m grid. Real fronts are gentler because of fine sediment in the mix, plunging turbid
  water and fluctuating water levels, which this model does not represent (see the limits below).
- **Mud on the bottom**: between the toe of the delta front and the dam, silt deposits nearly parallel to the
  original bed, 5.0-7.8 m thick after 20 years (thinner closer to the dam; bottomset).
- **Rise of the river bed upstream of the reservoir**: the delta top also extends into the river above the normal water
  level; in 20 years 0.69 million m³ (10 % of the deposit) accumulates in the river upstream of the reservoir end, and
  the bed 1 km upstream of the reservoir end rises by about 0.4 m. This often-overlooked effect of sedimentation raises
  the flood levels upstream.

![Deposit thickness](figs/plan.png)

## Loss of capacity, and the effect of the operating level and of fines

![Capacity and shoulder position](figs/storage.png)

(a) Storage capacity (below the normal water level), (b) distance from the delta shoulder to the dam, (c) fraction
retained upstream of the dam (bulk deposit / bulk supply).

| Case | Initial capacity | Capacity after 20 years | Capacity lost per year | Shoulder after 20 years (from the dam) | Trap efficiency (20 years) |
|---|---|---|---|---|---|
| Base (normal water level 130 m) | 7.5 million m³ | 2.9 million m³ (39 %) | 0.23 million m³ | 905 m | 0.79 |
| Operating level 122 m | 3.8 million m³ | 0.19 million m³ (5 %) | 0.18 million m³ | 140 m | 0.67 |
| Fines-rich inflow | 7.5 million m³ | 2.5 million m³ (33 %) | 0.25 million m³ | 1,730 m | 0.64 |

- **Reservoir operated lower**: the shoulder forms at the flood level of the lowered reservoir (123.2-124.1 m), and the
  delta advances about 800 m closer to the dam. With half the capacity, the same sediment fills a larger share of it
  faster. After 20 years the reservoir is almost full, and on one side (the upper side of the figure) the delta front
  has reached the dam.
- **Fines-rich inflow**: with the same solids but more silt, the capacity is lost faster (33 % left after 20 years; 39 %
  in the base case). The gravel builds the delta top up above the normal water level, while the silt deposits in the
  deep part of the reservoir, in the space that stores water. The gravel delta is smaller (shoulder 1,730 m from the
  dam), and its topset slope is 0.0012 (equilibrium slope for 0.05 m³/s of gravel: 0.0013). The front slope is within the
  observed range (1/10-1/40) in 17 of the 20 years (1/7-1/9.5 in the other three). The deposit in the river upstream of
  the reservoir is 0.072 million m³, a tenth of the base case; part of the silt passes the dam, and the trap efficiency
  falls to 0.64.
- **Shape of the silt with a fines-rich inflow**: from the toe of the delta front to the dam the silt is 8-17 m thick
  (5.0-7.8 m in the base case). For about 800 m downstream of the front its top is almost flat at an elevation of 126-128
  m, and from there it descends toward the dam. Once the depth during floods is down to 4-5 m, entrainment by the flow
  nearly balances settling, and the silt builds up no higher (checked with the computed values after 20 years).
  Observations often find that a fines-rich inflow deposits parallel to the original bed, so this shape does not agree
  with them.

## Trap efficiency of the turbidity and settling theory

![Trap efficiency](figs/trap.png)

With only turbidity (suspended load) in the inflow (no bed load, 36 hours), the fraction deposited in the reservoir was
measured over the last 12 hours. If a flow with a vertically uniform concentration loses sediment at the bottom at the
settling velocity w_f (the suspended-load equation of this model with zero entrainment), the concentration drops by a
factor exp(−w_f A/Q) as the water passes the reservoir (A: water-surface area of the reservoir, Q: discharge; the ideal
value for a flow that spreads uniformly over the reservoir).

| Settling velocity | Computed trap efficiency | Theory 1 − exp(−w_f A/Q) |
|---|---|---|
| 0.1 mm/s | 0.18 | 0.26 |
| 0.3 mm/s | 0.42 | 0.59 |
| 0.8 mm/s | 0.72 | 0.91 |

The computed trap efficiency is 20-29 % below the theory (ratio 0.71-0.80). There are two reasons, and entrainment has
somewhat the larger effect (50-70 % of the difference).

- **Entrainment**: in the shallow upstream part of the reservoir (1.5-3 km upstream of the dam, about 36 % of the
  reservoir area) the flow is fast and the bed shear exceeds the entrainment threshold of the mud (`susp_tausc`), so mud
  that has settled is picked up again. Applying the theory without this area gives 0.17, 0.43 and 0.78.
- **Uneven flow**: the theory assumes that the turbidity stays mixed over the full width of the reservoir on its way
  down. In the computation the flow concentrates along the middle of the valley (about twice as fast there as at the
  edges of the valley floor), and the turbidity hardly mixes with the neighbouring flow, so the turbidity in the middle
  passes the dam before it has settled. In runs with entrainment switched off (`susp_tausc` set to 1 × 10⁹), the fraction
  of the turbidity reaching the reservoir that stays in it is 0.86-0.90 times the theory (with entrainment switched off,
  12-63 % of the inflow settles on the bed of the river upstream of the reservoir, so the comparison uses the amount
  that reaches the reservoir).

The effect of the uneven flow was checked by dividing the computed flow into 400 strips of equal discharge and applying
the theory to each strip (a side calculation). Without mixing between the strips the result is 0.86-0.91 times the
theory, almost the same as the runs without entrainment. With the mixing by river turbulence (0.6 × depth × shear
velocity, the guide value for gently curving rivers;
[Dispersion of suspended sediment](../../../docs/en/users_guide/sediment.md#dispersion-of-suspended-sediment-susp_disp_l-susp_disp_t))
it is 0.91-0.94 times, and with complete mixing 0.98-0.99 times. This example gives no transverse mixing
(`susp_disp_t`), so its trap efficiency comes out a few percent lower than with mixing.

The trap efficiency counts the sediment deposited on the bed. In the slow water just upstream of the dam the turbidity is
still decreasing slowly after 36 hours; subtracting this decrease gives 0.17, 0.41 and 0.72.

## Check of the grid spacing

![20 m and 10 m grids](figs/grid.png)

Comparing the profile after 5 years with the computation on a 10 m grid, the deposited volume differs by 0.4 %, the
capacity loss by 2.2 % (more on the 10 m grid), the shoulder position by 6 m, the shoulder height by 0.5 m (lower on the
10 m grid) and the topset slope by 4 %. In years 1-4 the differences are 16-33 m in the shoulder position (1-2 cells of
the 20 m grid), 0.2-0.3 m in its height and 2-10 % in the topset slope. The 20 m grid is enough for the position, height
and topset slope of the delta and for the loss of capacity. The front slope fluctuates from year to year (it changes with
the years in which the slope exceeds the angle of repose and slumps), and in years 1-4 it was steeper on the finer grid
(1/7-1/20 on the 20 m grid and 1/2-1/6 on the 10 m grid; 1/4 on both after 5 years). The front slope itself is set by the
grid and the slumping, and the comparison "the front is steeper than observed" above should be read with this range in
mind. A finer grid does not bring the front closer to the gentle fronts that are observed.

## What it cannot do, and the limits of accuracy

- **Representative flood**: a year of sediment is represented by a flood of 200 m³/s lasting 10 days. Flood hydrographs,
  the flow between floods and seasonal water-level operation are not represented, nor is the year-to-year variation of
  floods. The amount of sedimentation follows from the assumption that 430,000 m³ of sediment enters each year; what the
  catchment yields is not computed.
- **Morphological acceleration**: the hydraulics are solved in real time and only the landform change is multiplied by
  100 (`morfac = 100`). This approximation assumes the landform changes much more slowly than the flow adjusts; the
  suspended sediment is carried through the water in real time and only its exchange with the bed is multiplied by 100
  (the morfac notes in [Sediment and Landform Change](../../../docs/en/users_guide/geomorph.md)).
- **Two sediment components**: one gravel size (10 mm) and one silt size (30 μm). Sorting by grain size (coarsening of
  the delta top, sorting of sand onto the front) and armouring are not represented (mixed sizes `f_bedmix` can treat
  them). Consolidation and cementation of the deposits and the erosion behaviour of cohesive mud are not represented
  either.
- **The delta front is steep**: the front slope is set by angle-of-repose avalanching of gravel and the bed-slope
  correction of the bed-load direction, and is steeper than the observed range (1/10-1/40; see the results). In real
  reservoirs fine sediment in the mix, plunging turbid water (density currents) and fluctuating water levels make the
  front gentler. The position and height (shoulder) of the front can be compared, but the model is not suited to
  predicting the front slope itself.
- **Depth-averaged plane flow**: stratification in the reservoir, plunging and long-lasting turbid water (density
  currents) and the vertical structure of the flow are not represented.
- **No transverse mixing of the turbidity is given**: in a real reservoir turbulence also mixes the turbidity sideways.
  Without this mixing the trap efficiency comes out a few percent too low (see
  "[Trap efficiency of the turbidity and settling theory](#trap-efficiency-of-the-turbidity-and-settling-theory)").
- **Dam and gate are terrain**: the spillway crest is two cells thick (with a crest one cell thick, the drop just below
  it makes the overflow about 5 times the weir formula; two cells give 0.8-0.9 times; developer.md §153.2, in Japanese).
  The gate is represented by lowering the ground, so the relation between gate opening and discharge (the capacity of
  the outlet) is solved as flow over the terrain and does not match the discharge formula of a real gate. Structures
  (weirs, culverts, dam operation rules) do not carry sediment and are not used.
- **The original bed does not erode**: the river upstream of the reservoir and below the dam is bedrock (soil depth 0);
  only deposited sediment moves.

## References

- Suetsugi, T. (2022): Current state and future issues of dam sedimentation, Suiri Kagaku (Water Science), No. 388,
  pp. 23–56 (in Japanese).
- Sakurai, T., Kamada, M., Kashiwai, J. and Suzuki, T. (2006): Prediction of sediment accumulating and scouring in
  reservoirs by non-uniform particle movable bed model, Journal of Japan Society of Dam Engineers, 16(1), pp. 30–40
  (in Japanese; a reproduction of measured sedimentation and flushing with a one-dimensional mixed-size model. The
  original surveys and grain sizes are not public, so this example does not compare with it).
