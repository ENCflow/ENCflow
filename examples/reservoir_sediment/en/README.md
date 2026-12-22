# reservoir_sediment — sedimentation of a reservoir (how 20 years of deposits build up)

English mirror of examples/reservoir_sediment/README.md

[日本語](../README.md) · Part 2: [flushing (flushing.md)](flushing.md)

A dam reservoir traps the sediment carried from upstream, and the volume available to store water shrinks year by year
(reservoir sedimentation). Coarse gravel builds a delta at the upstream end of the reservoir, while fine silt is carried
deep into the reservoir before it settles. This example computes 20 years of sedimentation in a reservoir modelled on a
dam with a flushing gate on a steep river, and compares the result with the deposit shapes observed in Japanese dams and
with theoretical values derived from the model's own equations.

- **Part 1 (this document)**: how the deposits build up (the shape and advance of the delta, the loss of storage
  capacity, the rise of the river bed upstream of the reservoir), a reservoir operated at a lower water level, an inflow
  rich in fines, the trap efficiency of the suspended load (turbidity) against settling theory, and a check of the grid
  spacing. The state after 20 years is saved.
- **Part 2 ([flushing.md](flushing.md))**: from the reservoir after 20 years, the gate is opened, the water level drawn
  down, and the flood flow carries the deposits away (drawdown flushing). The depth of drawdown, the size of the flood
  and the width of the reservoir are compared, and the capacity that can be kept by flushing every year is examined.

The values are schematic, chosen to make the phenomena easy to see; this is not a reproduction of any particular dam.

**Contents**

- [What happens in real reservoirs](#what-happens-in-real-reservoirs)
- [Mechanisms needed](#mechanisms-needed)
- [Geometry and settings](#geometry-and-settings)
- [How 20 years of deposits build up (base case)](#how-20-years-of-deposits-build-up-base-case)
- [Loss of capacity, and the effect of the operating level and of fines](#loss-of-capacity-and-the-effect-of-the-operating-level-and-of-fines)
- [Trap efficiency of the turbidity and settling theory](#trap-efficiency-of-the-turbidity-and-settling-theory)
- [Check of the grid spacing](#check-of-the-grid-spacing)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)
- [Cases](#cases)
- [How to run](#how-to-run)

## What happens in real reservoirs

- **How the sediment sorts**: of the sediment carried by floods, coarse material such as gravel deposits in the upstream
  part of a reservoir and the finer material deposits farther into it. A large sediment inflow builds a distinct delta;
  a small one deposits parallel to the original river bed. An inflow rich in fines also tends to deposit in parallel,
  and dams whose reservoir life (total capacity / annual sedimentation) is shorter than 600 years and whose deposits are
  at least 40 % sand and gravel tend to form distinct deltas (Suetsugu 2022).
- **The shape of the delta**: the slope of the delta top (topset) is commonly 1/4-2/3 of the original river-bed slope,
  and that of the delta front (foreset) 1/10-1/40. At Sakuma Dam on the Tenryu River the topset is 1/790 (about 1/3 of
  the original slope), the foreset 1/33, the delta is about 40 m high, and its shoulder (the edge between topset and
  foreset) lies close to the sediment-passing water level (the level kept during floods). The front advances 120-160 m a
  year on average (Suetsugu 2022). The delta slows down as it advances, because the water becomes deeper and the
  reservoir wider.
- **Fine sediment**: between the shoulder and the dam, fine cohesive material (wash load) deposits (Suetsugu 2022). The
  fraction of the turbidity that stays in the reservoir (trap efficiency) is set by the ratio of the reservoir size to
  the discharge and the settling velocity: the smaller the reservoir and the finer the particles, the more passes the
  dam.

The reservoir of this example has a reservoir life of 7.5 million m³ / 0.43 million m³ = 17 years and two thirds of its
sediment inflow is gravel, so it falls in the conditions that form a distinct delta.

## Mechanisms needed

| Real phenomenon | How ENCflow represents it | Settings |
|---|---|---|
| Floods roll gravel along the bed, and it deposits at the upstream end of the reservoir where the flow slows down | Bed load (MPM formula) and the bed continuity equation. The original bed does not erode (soil depth 0); only the deposited sediment moves | `f_fluvial = 1`, `f_qbform = 2`, `fluv_d50`, `fn_sd` |
| Silt is carried in suspension and settles in the slow, deep part of the reservoir | Advection of the suspended concentration, with entrainment and settling | `f_suspend = 1`, `susp_wf`, `inflow_cs` |
| Silt deposited on the bed is entrained at a different rate from the gravel | Ledger of bed fines (the thickness of the bed that moves as suspended load) | `f_bedfines = 1`, `fines_la` |
| Gravel rolls down the delta front, and steep faces slump | Bed-slope correction of the bed-load direction, and angle-of-repose avalanching | `fluv_slope = 1`, `f_repose = 1`, `repose_phi` |
| Gravel is carried along the paths of the water | Bed load distributed along the water edge fluxes of the shallow-water solver (no checkerboard bumps with a two-cell period grow in steep channels) | `fluv_route = 1` |
| Gravel on the bed of a deep reservoir does not climb the face of the dam | On climbing steps the edge shear is capped at the supplying cell's own value | `fluv_stepcap = 1` |
| The dam and its spillway | Represented by the terrain (crest two cells thick; spillway crest at the normal water level). Structures (weirs, gates) do not carry sediment and are not used | `fn_z` |
| Decades of landform change | Morphological acceleration factor (the hydraulics are solved in real time, only the landform change is multiplied by 100) | `morfac = 100` |

The equations and the sources of the defaults are in the users guide chapters
[Sediment and Landform Change](../../../docs/en/users_guide/geomorph.md) and
[Sediment transport, hillslope and long-term processes](../../../docs/en/users_guide/sediment.md).

## Geometry and settings

![Settings](figs/setup.png)

Top: terrain and the initial reservoir (depth in blue). Bottom: longitudinal profile along the valley axis.

- **Domain and grid**: 6,000 m × 340 m, grid spacing 20 m (300 × 17 cells), time step 0.5 s. x runs down the valley.
- **Valley**: original river-bed slope 1/100, valley floor 140 m wide (cross slope 0.5 % toward the axis), valley walls
  at 31°. The original bed and the walls are non-erodible bedrock; only deposited sediment moves.
- **Dam**: terrain two cells thick (40 m) at x = 4,960-5,000 m, crest at 136 m (36 m above the original bed at the dam).
  In the middle are a 60 m wide free-overflow spillway (crest 130 m = normal water level) and a 40 m wide flushing gate
  (closed at crest height; opened in part 2). The reservoir is 3 km long with an area of 55 ha and a capacity of
  7.5 million m³.
- **Floods and sediment**: a representative flood (200 m³/s; on the valley floor the flow is about 0.7 m deep at 2.2
  m/s, Froude number about 0.85) lasts 10 days (240 hours) a year, and with a morphological acceleration factor of 100
  one year is computed in 2.4 hours. From the upstream end, gravel (10 mm) is fed at 0.2 m³/s and silt (30 μm, settling
  velocity 0.8 mm/s) at a volume concentration of 0.05 % (1.3 g/L, 0.1 m³/s): 170,000 m³ of gravel and 90,000 m³ of silt
  (solid) a year, or 430,000 m³ in bulk with a porosity of 0.4.
- **Initial state**: the reservoir at the normal water level of 130 m; the river upstream of it and the channel below
  the dam start dry. Inflow at the upstream end and free outflow on the domain edges.

## How 20 years of deposits build up (base case)

![Profiles of the base case](figs/profile.png)

Top: longitudinal profiles of the mean elevation of the valley floor (140 m wide) after 1, 5, 10, 15 and 20 years.
Bottom: the delta after 20 years with the observed ranges (brown band: topset at 1/4-2/3 of the original river-bed
slope; blue band: foreset at 1/10-1/40; Suetsugu 2022) and the theoretical equilibrium slope (dashed).

- **A delta forms and advances**: the gravel builds a delta at the upstream end of the reservoir (around x = 2.0 km,
  where the original bed meets the normal water level), and its shoulder advances from x = 2.42 km (2,540 m from the
  dam) after 1 year to x = 4.03 km (930 m from the dam) after 20 years (85 m a year on average; the front of Sakuma Dam
  advances 120-160 m a year). The advance slows down deeper into the reservoir (140 m a year in the first 5 years, 55 m
  a year in the last 5), because the water gets deeper.
- **Topset slope**: after 20 years the topset slope is 0.0030 (0.30 times the original slope), inside the observed range
  of 1/4-2/3 and close to Sakuma Dam (about 1/3). The equilibrium slope derived from the model's own equations (normal
  flow and MPM; the slope at which the flood of 200 m³/s carries 0.2 m³/s of gravel) is 0.0030-0.0032 (0.30-0.32 times)
  for valley-floor widths of 140-200 m, and the computed topset agrees with it closely (0.0025-0.0030 throughout the
  20 years).
- **Shoulder height**: the delta shoulder forms at 131.4-132.2 m, about the reservoir level during floods (about 132 m,
  about 2 m above the spillway crest); observations also place the shoulder near the sediment-passing level, the level
  kept during floods.
- **The front is steeper than observed**: after 20 years the foreset slope is 0.29 (1/3; from the second year it
  fluctuates between 1/2 and 1/8 from year to year; in the first year, with a small delta, it is 1/16), several times
  steeper than the observed 1/10-1/40. The front is a face that slumps at the angle of repose of the gravel (30°) and
  spans only 1-3 cells on the 20 m grid. Real fronts are gentler because of fine sediment in the mix, plunging turbid
  water and fluctuating water levels, which this model does not represent (see the limits below).
- **Mud on the bottom**: between the toe of the delta front and the dam, silt deposits parallel to the original bed,
  4.7-7.5 m thick after 20 years (thinner closer to the dam; bottomset).
- **Rise of the river bed upstream of the reservoir**: the delta top also extends into the river above the normal water
  level; in 20 years 0.75 million m³ (11 % of the deposit) accumulates in the river upstream of the reservoir end, and
  the bed 1 km upstream of the reservoir end rises by about 0.7 m. This often-overlooked effect of sedimentation raises
  the flood levels upstream.

![Deposit thickness](figs/plan.png)

## Loss of capacity, and the effect of the operating level and of fines

![Capacity and shoulder position](figs/storage.png)

(a) Storage capacity (below the normal water level), (b) distance from the delta shoulder to the dam, (c) fraction
retained upstream of the dam (bulk deposit / bulk supply).

| Case | Initial capacity | Capacity after 20 years | Capacity lost per year | Shoulder after 20 years (from the dam) | Trap efficiency (20 years) |
|---|---|---|---|---|---|
| Base (normal water level 130 m) | 7.5 million m³ | 3.0 million m³ (40 %) | 0.23 million m³ | 930 m | 0.80 |
| Operating level 122 m | 3.8 million m³ | 0.24 million m³ (6 %) | 0.18 million m³ | 120 m | 0.68 |
| Fines-rich inflow | 7.5 million m³ | 2.4 million m³ (33 %) | 0.25 million m³ | 1,830 m | 0.65 |

- **Reservoir operated lower**: the shoulder forms at the flood level of the lowered reservoir (123.3-124.2 m), and the
  delta advances about 800 m closer to the dam. With half the capacity, the same sediment fills a larger share of it
  faster.
- **Fines-rich inflow**: with the same solids but more silt, the capacity is lost faster (33 % left after 20 years; 40 %
  in the base case). The gravel builds the delta top up above the normal water level, while the silt deposits in the
  deep part of the reservoir, in the space that stores water. The delta is smaller (shoulder 1,830 m from the dam), its
  topset slope is 0.0011 (equilibrium slope for 0.05 m³/s of gravel: 0.0013), the silt near the dam is 8.5-12.6 m thick,
  twice the base case, and a larger share deposits parallel to the reservoir bottom (in line with the observation that a
  fines-rich inflow deposits in parallel). The front slope is within the observed range (1/10-1/40) in 18 of the 20
  years (1/4 and 1/9 in the other two). The deposit in the river upstream of the reservoir is 0.075 million m³, a tenth
  of the base case; part of the silt passes the dam, and the trap efficiency falls to 0.65.

## Trap efficiency of the turbidity and settling theory

![Trap efficiency](figs/trap.png)

With only turbidity (suspended load) in the inflow (no bed load, 36 hours), the fraction deposited in the reservoir was
measured over the last 12 hours. If a flow with a vertically uniform concentration loses sediment at the bottom at the
settling velocity w_f (the suspended-load equation of this model with zero entrainment), the concentration drops by a
factor exp(−w_f A/Q) as the water passes the reservoir (A: water-surface area of the reservoir, Q: discharge; the ideal
value for a flow that spreads uniformly over the reservoir).

| Settling velocity | Computed trap efficiency | Theory 1 − exp(−w_f A/Q) |
|---|---|---|
| 0.1 mm/s | 0.20 | 0.26 |
| 0.3 mm/s | 0.46 | 0.59 |
| 0.8 mm/s | 0.78 | 0.91 |

The computed trap efficiency is 15-24 % below the theory (ratio 0.76-0.85). Most of the difference is entrainment. In
the shallow upstream part of the reservoir (1.5-3 km upstream of the dam, about 36 % of the reservoir area) the flow is
fast and the bed shear exceeds the entrainment threshold of the mud (`susp_tausc`), so mud that has settled is picked up
again. Applying the theory without this area gives 0.17, 0.43 and 0.78, and the computed values lie between the
full-area theory and these values, or close to them. In a run with entrainment switched off (`susp_tausc` set to
1 × 10⁹), the fraction of the turbidity reaching the reservoir that stays in it is 0.94-0.96 times the theory, so the
non-uniform flow in the reservoir (the turbidity passing quickly where the flow concentrates) lowers it by only 4-6 %
(with entrainment switched off, mud also settles on the bed of the river upstream of the reservoir, and 12-64 % of the
inflow settles before it reaches the reservoir, so the comparison uses the amount that reaches the reservoir).

## Check of the grid spacing

![20 m and 10 m grids](figs/grid.png)

Comparing the profile after 5 years with the computation on a 10 m grid, the deposited volume differs by 0.3 %, the
capacity loss by 5.4 % (more on the 10 m grid), the shoulder position by 28 m (1.4 cells of the 20 m grid), the shoulder
height by 0.28 m (within the year-to-year range of the shoulder height, 131.4-132.2 m) and the topset slope by 1 %. The
20 m grid is enough for the position, height and topset slope of the delta and for the loss of capacity. On both grids
the front slope fluctuates between 1/2 and 1/8 from year to year (it changes with the years in which the slope exceeds
the angle of repose and slumps; 1/16 in the first year on the 20 m grid; after 5 years 0.19 and 0.20). The front slope
itself is set by the grid and the slumping, and the comparison "the front is steeper than observed" above should be read
with this range in mind.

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
- **Dam and gate are terrain**: the spillway crest is two cells thick (with a crest one cell thick, the drop just below
  it makes the overflow about 5 times the weir formula; two cells give 0.8-0.9 times; developer.md §153.2, in Japanese).
  The gate is represented by lowering the ground, so the relation between gate opening and discharge (the capacity of
  the outlet) is solved as flow over the terrain and does not match the discharge formula of a real gate. Structures
  (weirs, culverts, dam operation rules) do not carry sediment and are not used.
- **The original bed does not erode**: the river upstream of the reservoir and below the dam is bedrock (soil depth 0);
  only deposited sediment moves.

## Cases

| Case | Content | Duration |
|---|---|---|
| `base` | Base: 20 years of sediment into the reservoir at the normal water level of 130 m. The final state is saved (initial condition of the flushing cases in part 2) | 20 yr (48 h of hydraulics) |
| `lowwl` | Reservoir operated 8 m lower (spillway crest at 122 m, like a reservoir lowered during the flood season; capacity 3.8 million m³) | 20 yr |
| `fines` | Inflow rich in fines (gravel 0.05 m³/s, silt 0.25 m³/s; the same total solids as the base case) | 20 yr |
| `te1`, `te3`, `te8` | Trap efficiency: no bed load, only silt with settling velocities of 0.1, 0.3 and 0.8 mm/s for 36 hours (no morphological acceleration) | 36 h |
| `g10` | 10 m grid (600 × 34 cells, time step 0.25 s) for 5 years | 5 yr |

The cases of part 2 are in [flushing.md](flushing.md).

## How to run

```bash
cd examples/reservoir_sediment
make            # links to the executables in bin/ and the inputs and settings of all cases (make_init.py)
make sed        # compute the cases of part 1 (make -j4 sed runs 4 at a time)
make figs       # draw the figures (python3 plot_results.py and python3 plot_results.py en)
python3 plot_results.py   # figures and the numbers of the tables in the README (standard output)
```

On one thread the base case takes about 45 minutes and the 7 cases of part 1 about 5 hours in total (a guide from the
computer this example was made on). All cases, including part 2, can be computed with `make -j4 run` (about 14 hours on
one thread).

## References

- Suetsugu, T. (2022): Current state and future issues of dam sedimentation, Suiri Kagaku (Water Science), No. 388,
  pp. 23–56 (in Japanese).
- Atkinson, E. (1996): The feasibility of flushing sediment from reservoirs. Report OD 137, HR Wallingford, UK.
- Sakurai, T., Kamada, M., Kashiwai, J. and Suzuki, T. (2006): Prediction of sediment accumulating and scouring in
  reservoirs by non-uniform particle movable bed model, Journal of Japan Society of Dam Engineers, 16(1), pp. 30–40
  (in Japanese; a reproduction of measured sedimentation and flushing with a one-dimensional mixed-size model. The
  original surveys and grain sizes are not public, so this example does not compare with it).
