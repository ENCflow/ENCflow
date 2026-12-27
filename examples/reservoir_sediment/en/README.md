# reservoir_sediment — 20 years of sedimentation in a reservoir, and flushing with the gate open

English mirror of examples/reservoir_sediment/README.md

[日本語](../README.md)

A dam reservoir traps the sediment carried from upstream, and the volume available to store water shrinks year by year
(reservoir sedimentation). One way to recover the lost capacity is drawdown flushing: a low-level gate of the dam is
opened, the water level drawn down, and the flow of the river carries the deposits downstream. This example uses a
reservoir modelled on a dam with a flushing gate on a steep river. Part 1 computes 20 years of sedimentation, and part 2
the flushing of the reservoir after those 20 years. Part 2 continues from the state saved at the end of part 1.

This page gives the contents of the computations and their main results. The figures, the comparisons of conditions and the
limits are explained in detail on two pages, [Part 1: 20 years of sedimentation](sedimentation.md) and
[Part 2: flushing with the gate open](flushing.md).

The values are schematic, chosen to make the phenomena easy to see; this is not a reproduction of any particular dam.

**Summary of the results**

| | [Part 1: 20 years of sedimentation](sedimentation.md) | [Part 2: flushing with the gate open](flushing.md) |
|---|---|---|
| Phenomena | Advance of the gravel delta, deposition of silt, loss of capacity | Drawdown of the water level, the channel cut into the deposits, the sediment released downstream |
| Period computed | 20 years (10 days of floods a year) | One flush (48 hours), and flushing every year (5 years) |
| Base result | The capacity falls from 7.5 to 3.0 million m³ (40 %). The delta shoulder advances 85 m a year on average | With the gate fully open, 40 hours remove 0.58 million m³ of deposits and recover 0.36 million m³ of capacity |
| Under other conditions | With an inflow rich in fines, the same amount of sediment reduces the capacity to 33 % | With only partial drawdown, the capacity falls by a further 0.064 million m³. With flushing every year, it exceeds the capacity without flushing from year 4 |
| Against observations and theory | The slope of the delta top lies in the observed range and agrees with the theoretical value. The front is several times steeper than observed | The volume removed is about that of a real flushing. The channel is 0.44 times as wide as an empirical formula gives |

**Contents**

- [Part 1: 20 years of sedimentation](#part-1-20-years-of-sedimentation)
- [Part 2: flushing with the gate open](#part-2-flushing-with-the-gate-open)
- [Common settings](#common-settings)
- [How parts 1 and 2 are connected](#how-parts-1-and-2-are-connected)
- [Cases](#cases)
- [How to run](#how-to-run)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)
- [Related pages](#related-pages)

## Part 1: 20 years of sedimentation

![Profiles of the base case](figs/profile.png)

Top: longitudinal profiles of the mean elevation of the valley floor after 1, 5, 10, 15 and 20 years. Bottom: the delta
after 20 years with the observed ranges (bands) and the theoretical equilibrium slope (dashed).

- **A gravel delta advances and the capacity shrinks**: the gravel builds a delta at the upstream end of the reservoir, and
  its shoulder (the edge between the top and the front) advances from 2,540 m from the dam after 1 year to 930 m after 20
  years. The capacity to store water falls from 7.5 to 3.0 million m³ (40 %).
- **The finer the sediment, the more it fills the space that stores water**: with the same solids but more silt, 33 % of the
  capacity is left after 20 years. Part of the gravel deposits above the normal water level, while the silt deposits in the
  deep part of the reservoir.
- **The river bed upstream of the reservoir rises too**: the delta top extends into the river outside the reservoir, and the
  bed 1 km upstream of the reservoir end rises by about 0.7 m. This often-overlooked effect raises the flood levels upstream.
- **What agrees with observations and theory, and what does not**: the slope of the delta top is 0.30 times that of the
  original river bed. It lies in the range observed at Japanese dams (1/4-2/3 times) and nearly equals the theoretical slope
  at which the flood just carries the incoming gravel (the equilibrium slope). The slope of the front is about 1/3, several
  times steeper than the observed range (1/10-1/40). The fraction of the turbidity that stays in the reservoir (trap
  efficiency) is 0.76-0.85 times that of settling theory.

Details: [sedimentation.md](sedimentation.md), which also covers a reservoir operated at a lower water level, the trap
efficiency of the turbidity and a check of the grid spacing.

## Part 2: flushing with the gate open

![Time series of flushing](figs/flush_series.png)

From the top: water level just upstream of the dam, discharge just below the dam, change of the deposit upstream of the dam
(difference from the start of flushing). The dotted vertical lines mark 12 h (gate fully open) and 40 h and 46 h (gate
starts and finishes closing).

- **Full drawdown removes 0.58 million m³**: when the gate is opened down to the original river bed during a flood of 200
  m³/s, the water level falls by 30 m, the reservoir turns back into a river, and in 40 hours the deposit decreases by 0.58
  million m³ and 0.36 million m³ of capacity (7.9 % of that lost in 20 years) is recovered. This is about the volume of the
  coordinated flushing of Dashidaira Dam on the Kurobe River in 2001 (0.59 million m³ in 39 hours).
- **With too little drawdown, the capacity falls instead**: with the gate only partly open, the gravel eroded from the delta
  does not pass the dam but moves into the deeper part of the reservoir. The capacity falls by 0.064 million m³, more than
  with the gate closed (0.034 million m³).
- **The benefit of flushing every year shows in the capacity from year 4**: with one day of flushing at the start of each
  year's floods from year 2, the capacity stays below that without flushing until year 3 and exceeds it from year 4. Even so,
  the loss of capacity over 5 years is only about 7 % smaller than without flushing, and to stop it each flush would have to
  remove more than three times as much. On the other hand, the bed 500 m upstream of the reservoir end no longer rises
  (without flushing it rises by 0.73 m in 5 years).
- **The channel is narrower than the empirical formula**: the channel that flushing cuts into the deposits is 80 m wide, 0.44
  times the 181 m of the empirical formula (Atkinson 1996). The banks in the computation collapse only when they exceed the
  angle of repose, and the valley floor (140 m wide) is itself narrower than the width of the formula.

Details: [flushing.md](flushing.md), which also covers flushing in a small flood, flushing of a wide reservoir and the
sediment budget of the yearly flushing.

## Common settings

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
- **Discharge that carries the sediment**: the discharges of the water computation (`f_scalar_flux = 0` in `&list_enc`).
  The default 1 suppresses the numerical mixing of sediment with the neighbouring rows in flows oblique to the grid
  ([numerical diffusion §3.5](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-flux)). With the
  default 1, the capacity of the base case after 20 years goes from 3.00 to 3.07 million m³ and the distance from the
  delta shoulder to the dam from 930 to 937 m.
- **Functions used**: the gravel moves as bed load (`f_fluvial`) and the silt as suspended load (`f_suspend`), and the
  slumping of the delta front is angle-of-repose avalanching (`f_repose`). The dam is terrain, and the gate is opened and
  closed by prescribed bed motion (`fn_bedmotion`). The tables of phenomena and settings are on the pages of
  [part 1](sedimentation.md#mechanisms-needed) and [part 2](flushing.md#mechanisms-needed).

## How parts 1 and 2 are connected

The flushing cases do not compute the sedimentation again from the start. They read the final state of a sedimentation case
(terrain, sediment, water depth, flow) as their initial condition.

- **A single flush**: the base case of part 1 (`base`) saves the state after 20 years in `save_base/`. The flushing cases of
  part 2 read it as the initial condition on a new time axis (`f_state_restore = 2`). The flushing of the wide reservoir
  starts from the save of the case that computes 20 years of sedimentation in that reservoir (`wide`).
- **Acceleration factor**: for the sedimentation, the hydraulics are solved in real time and only the landform change is
  multiplied by 100 (`morfac = 100`). Flushing is a real-time event and is computed without acceleration (`morfac = 1`).
- **Flushing every year**: from the sedimentation of year 1 (`a1s`), a flushing event (real time) and the remaining floods of
  the year (factor 100) alternate until year 5, chained by save and restore.
- **Copy of the save**: a case that continues and saves again first copies `save_<source>/` to `save_<case>/` so as not to
  overwrite the source (Makefile).

## Cases

| Part | Case | Content | Duration |
|---|---|---|---|
| 1 | `base` | Base: 20 years of sediment into the reservoir at the normal water level of 130 m. The final state is saved (initial condition of the flushing cases in part 2) | 20 yr (48 h of hydraulics) |
| | `lowwl` | Reservoir operated 8 m lower (spillway crest at 122 m, like a reservoir lowered during the flood season; capacity 3.8 million m³) | 20 yr |
| | `fines` | Inflow rich in fines (gravel 0.05 m³/s, silt 0.25 m³/s; the same total solids as the base case) | 20 yr |
| | `te1`, `te3`, `te8` | Trap efficiency: no bed load, only silt with settling velocities of 0.1, 0.3 and 0.8 mm/s for 36 hours (no morphological acceleration) | 36 h |
| | `g10` | 10 m grid (600 × 34 cells, time step 0.25 s) for 5 years | 5 yr |
| 2 | `flush` | Full drawdown: the gate is lowered to the sill at 100 m (the original bed) in 0-12 h, kept open until 40 h, and closed in 40-46 h. Flood of 200 m³/s | 48 h |
| | `partial` | Partial drawdown: to a sill of 115 m (the water level falls to about 117 m) | 48 h |
| | `noflush` | The gate stays closed while the same flood passes (control) | 48 h |
| | `q50` | Full drawdown with a flood of 50 m³/s (the sediment inflow scaled down with the discharge) | 48 h |
| | `wide` | 20 years of sedimentation in a wide reservoir with a 420 m valley floor (capacity 19.3 million m³; same inflow as the base case of part 1) | 20 yr |
| | `wideflush` | Full-drawdown flushing of the `wide` reservoir after 20 years | 48 h |
| | `a1s`-`a5s` | Yearly flushing: no flushing in year 1 (`a1s`). From year 2, the first 38 hours of the floods are a flushing event (`a<n>f`: opened in 0-6 h, kept open until 24 h, closed in 24-30 h, computed until 38 h to refill the reservoir), followed by the remaining 202 hours of floods (`a<n>s`, morphological factor 100). Each year has the same 240 hours of floods as the base case | 5 yr |

## How to run

```bash
cd examples/reservoir_sediment
make            # links to the executables in bin/ and the inputs and settings of all cases (make_init.py)
make sed        # compute the cases of part 1 (make -j4 sed runs 4 at a time)
make flush      # compute the cases of part 2 (also computes the base case of part 1 they start from; make -j4 flush runs 4 at a time)
make figs       # draw the figures (python3 plot_results.py and python3 plot_results.py en)
python3 plot_results.py   # figures and the numbers of the tables on the pages (standard output)
```

All 22 cases of parts 1 and 2 can be computed with `make -j4 run` (about 14 hours on one thread). On one thread, the base
case takes about 45 minutes, the 7 cases of part 1 about 5 hours in total, each 48-hour flushing case of part 2 about 45
minutes, the two cases of the wide reservoir about 3 hours together, and the chain of yearly flushing about 2.5 hours (a
guide from the computer this example was made on).

## What it cannot do, and the limits of accuracy

- **One representative flood**: a year of sediment is represented by a flood of 200 m³/s lasting 10 days. The variation from
  year to year, the periods between floods and the seasonal operation of the water level are not represented.
- **Two sediment components, gravel and silt**: sorting by grain size, armouring, and the consolidation, cementation and
  cohesion of mud are not represented.
- **Plane two-dimensional flow**: stratification of the reservoir and plunging turbid water (density currents) are not
  represented. This is one of the reasons why the delta front is steeper than observed, and the model is not suited to
  predicting the front slope.
- **The dam and the gate are terrain**: the release does not match the discharge formula of a real gate. The constraints of
  operation, such as limits on the rate of drawdown and on the discharge downstream, are not included either.
- **The amount of gravel released downstream is only indicative**: details of the computation, such as how thin deposits are
  treated, change the gravel that passes the dam in full-drawdown flushing between 0.11 and 0.14 million m³, and the deposit
  below the dam between 610 and 11,100 m³. The capacity recovered by flushing comes out on the small side because of how the
  banks of the channel collapse.

The reasons and consequences are given in the [limits of part 1](sedimentation.md#what-it-cannot-do-and-the-limits-of-accuracy)
and the [limits of part 2](flushing.md#what-it-cannot-do-and-the-limits-of-accuracy-flushing).

## Related pages

- [sediment_bypass](../../sediment_bypass/en/README.md) — an example that takes the settings of the valley, the sediment and
  the floods from this one and looks at the effect of a bypass tunnel, which passes the sediment downstream without letting
  it into the reservoir.
- Users guide: [Sediment and Landform Change](../../../docs/en/users_guide/geomorph.md),
  [Sediment transport, hillslope and long-term processes](../../../docs/en/users_guide/sediment.md),
  [Prescribed bed motion](../../../docs/en/users_guide/bedmotion.md) (opening and closing the gate),
  [Suspend and Restart](../../../docs/en/users_guide/restart.md) (starting from a saved state).
- [Verification and validation](../../../docs/en/validation.md) — what the results of this and the other examples are compared
  with, and how well they agree.

## References

- Suetsugu, T. (2022): Current state and future issues of dam sedimentation, Suiri Kagaku (Water Science), No. 388,
  pp. 23–56 (in Japanese; the observed ranges of the delta shape, and the flushing of Dashidaira Dam).
- Atkinson, E. (1996): The feasibility of flushing sediment from reservoirs. Report OD 137, HR Wallingford, UK (the
  empirical formula for the width of the flushing channel).
