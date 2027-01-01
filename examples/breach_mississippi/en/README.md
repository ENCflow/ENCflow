# breach_mississippi — Levee breach of a large river whose bed is lower than the land (Mississippi River, 1993): the computed discharge through the breach compared with USGS measurements

> English mirror of examples/breach_mississippi/README.md. The Japanese file is the master copy.

[日本語](../README.md)

In many large rivers the bed lies below the land behind the levees. When a levee breaks, the water flows out over the land surface and
cuts that surface down towards the river bed. Every metre of scour lowers the sill of the flow, so the discharge through the breach is not
set by its width alone. This example checks against the measurements of a real breach how well a computation reproduces this discharge.

On July 15, 1993, the Len Small levee on the Mississippi River broke near Miller City, Illinois. The water crossed the inside of the great
bend of the river, the Dogtooth Bend, and returned to the river downstream. The discharge through the breach reached 20 to 30 % of that of
the river. The U.S. Geological Survey (USGS) measured the width and the discharge of the breach for more than a month and surveyed the scour
after the water had gone (Jacobson and Oberg 1997). At the breach the river bed is up to about 17 m lower than the land behind the levee.

The example gives the measured width of the breach and computes the discharge through it and the scour of the ground around it. Nothing is
tuned to the discharge of the breach. The land is treated in three ways.

- **Ground that cannot erode** (fix): the ground stays as it was before the breach.
- **Surveyed scour** (scour): the scour surveyed in February 1994 is given from the start, and the ground does not move.
- **Ground moved by the sediment transport** (mov): the run starts from the ground before the breach, and bed load and suspended load move it.

The levee is represented both as a [virtual wall](../../../docs/en/users_guide/channel_models.md#4-breach) (a wall on the cell
boundaries) and as a resolved levee (a levee given as ground elevation).

**Summary of the results**:

- With the ground as it was before the breach (ground that cannot erode), the discharge through the breach is only 0.48 times the measured
  one (sum over 15 days). The river level is close to the measured one, so the shortfall comes from the missing scour beyond the breach.
- With the scour surveyed after the flood it is 1.07 times, and the daily values differ by 14 % on average, close to the error of the
  measurement (about 10 %). It also depends on the estimated roughness of the land, however: from 0.7 to 1.3 times the roughness coefficient,
  the discharge goes from 16 % more to 11 % less.
- With the ground moved by sediment transport it is 0.71 times (sand of 0.25 mm). The scoured volume and area are close to the survey, but the
  channel deeper than 5 m is only half as wide as surveyed and too short, so the discharge stays below the measured one.
- These runs take the amount of suspended load from a river transport formula (`f_esform = 4`) and carry it by discharges rearranged so that
  the sand does not mix with the neighbouring rows (`f_scalar_flux = 1`, the default). Without the rearrangement (`f_scalar_flux = 0`) and with
  the Itakura–Kishi formula (`f_esform = 2`), the channel deepens while it stays one cell (100 m) wide, and the discharge is 0.57 times the
  measured one.
- With other assumed grain sizes (0.2 to 0.3 mm) or with bumps of 0.1 m on the ground at the start, the discharge stays within 0.72 to 0.78
  times the measured one. Without the rearrangement and with the Itakura–Kishi formula it changes much more over the same range, from 0.53 to
  0.87 times (trials with the time compressed 16 times, sum until August 11).
- The two representations of the levee (virtual wall and resolved levee) differ in discharge by 1 to 5 %.
- For a breach of a river whose bed is lower than the land, run both the ground that cannot erode and a ground with an assumed scour, and give
  the discharge as a range. The former underestimates it; the latter, when the scour left after the flood is given from the start,
  overestimates it soon after the breach.

**Contents**

- [The breach and the measurements](#the-breach-and-the-measurements)
- [How the input is made](#how-the-input-is-made)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [What the model does not represent, and limits of accuracy](#what-the-model-does-not-represent-and-limits-of-accuracy)
- [Sources and terms of use of the data](#sources-and-terms-of-use-of-the-data)
- [Related documents](#related-documents)

## The breach and the measurements

![The computed area with the ground before the breach, the 100 m grid around the breach, and the section through the breach and along the scour](figs/setup.webp)

In the figure, (a) is the computed area, (b) the surroundings of the breach and (c) the section from the river through the breach and along
the scoured channel.

- **The breach**: at about 13:00 on July 15, with the river below the crest of the levee (by as much as 2 m), water burst out of the side of
  the levee and the levee broke (it was not overtopped). The levee was made of uncompacted topsoil interbedded with sand, and riprap covered
  its river side.
- **Width**: 113 m on July 18, 472 m on July 26 and 625 m on August 25 (surveyed).
- **Discharge through the breach**: measured on 15 days from July 26 to August 25 by crossing the breach with an acoustic Doppler current
  profiler (ADCP) on a boat. It is 2,890 to 8,000 m³/s, 17 to 29 % of the discharge of the river at Thebes.
- **Scour**: in February 1994, eight sections of the scour, which was filled with water, were surveyed. It is about 2,200 m long and 100 to
  600 m wide (350 m on average); at its deepest it cuts about 20 m into the original ground, and it joins the channel of the river. Its
  volume is estimated at 5.2 million m³. On August 1 the banks and the bed at the downstream end of the scour were still being eroded.
- **Deposit**: the sand and mud left on the land are estimated at 14 million m³ from their area and thickness. The difference from the scour
  is sediment that came from the river. The thick deposits were well-sorted fine to medium sand.
- **The ground**: a layer of cohesive soil (top stratum) lies on sand. A ridge of resistant cohesive soil 200 to 300 m from the breach was
  left standing in the scour.

The report gives no figure for the accuracy of the measurements. It says that the breach had vortices 1 to 3 m across and that the errors of
the velocity may have been large. In six of the eight pairs of consecutive days, the discharge changes by 11 to 21 % from one day to the next.
The discharge and the level of the river and the width of the breach do not explain these changes, so a single measurement is taken here to
have an error of about 10 % as well (an estimate of this example). Below, the ratio of the sums over a period counts for more than the ratio of
a single day.

## How the input is made

`extract_data.py` makes the grids in `data_millercity/` from public data, and `make_init.py` writes the input of every case from them. The
example includes `data_millercity/`, so there is no need to run `extract_data.py`.

| Item | How it is given |
|---|---|
| Grid | 100 m, 235 × 188 cells (UTM zone 16N; levels in NAVD88). The 18,636 cells of the river, the land between river and levee and the land behind the levees are computed |
| Land behind the levees | The terrain of 1997 (1/9 arc-second, from aerial photographs); where it is missing, the present terrain (1/3 arc-second). The levees are removed and filled with the ground around them |
| Ground around the breach | The terrain of 1997 contains the scour, so the ground before the breach is restored from the contour lines of the 1967 topographic map at 1:24,000 |
| River bed | A USGS terrain that includes the bed (30 m; soundings of later years) |
| Levees | The lines and crests of the levee database of the U.S. Army Corps of Engineers. Where the levee was realigned after the breach, the line of 1993 is restored from a figure of the report. The crest along the breach is 104.2 m |
| Roughness coefficient | 0.026 in the river, fitted to the water levels at Commerce and Price Landing on the day before the breach (difference 1 cm). Elsewhere from the land cover of 1992 (0.045 for crops, 0.10 for forest and so on) |
| Inflow | The daily mean discharge at Thebes (about 6 km upstream of the area) into the river at the northern edge |
| Water level downstream | The 8 a.m. readings of four gauges interpolated along the river, at the cross-section of Price Landing and in the reach of the river to which the water returns |
| Width of the breach | The surveyed values interpolated in time, opened from the middle of the broken stretch to both sides. Only the 100 m of July 16 is assumed |
| Surveyed scour (scour) | The ground interpolated between the eight sections, given to 127 cells (volume 5.63 million m³) |
| Sand (mov) | The land within 4 km of the breach and one row of cells on the river side of the broken levee are uniform sand, 25 m thick. The grain size is 0.25 mm (the boundary between the fine and medium sand of the report). The river bed does not move |

**Compressed time.** The discharge and the level of the river and the width of the breach change eight times as fast as in reality, and the
change of the ground is also multiplied by eight (`morfac = 8`). The 42 real days end after 5.25 computed days. The section
[Effect of the time compression](#effect-of-the-time-compression) shows how much this changes the results.

**How the breach is given.** With the virtual wall (wall), `&list_channel_breach` lowers the crest at nine cell boundaries along the broken
stretch down to the ground. With the resolved levee (terr), 11 cells along the stretch, including those that touch the cells of the river
only at a corner, have the ground at the height of the crest, and
[prescribed bed motion](../../../docs/en/users_guide/bedmotion.md) lowers nine of them. Where the surveyed end of the breach lies inside a cell,
the remaining height is (1 − p to the power 2/3) times the full height, where p is the open share of the cell. A weir of this height
passes the same discharge as a full opening over the share p of the width (an assumption of this example). The widening is an input; the
computation does not predict it.

The names of the cases are `<levee>_<ground>`. The ending `_f0` marks the setting that treats the breach only as a weir on the ground of the
input (`f_br_flow = 0`), and `_es2` the setting with another transport and formula of the suspended load (`f_scalar_flux = 0`,
`f_esform = 2`; next section).

## Settings of the computation

`param.txt` is the annotated template, the case with the virtual wall and with the ground moved by the sediment transport (wall_mov).
`make_init.py` writes `param_<case>.txt` for the other cases by replacing lines of it.

| Setting | Value |
|---|---|
| Governing equations, advection, diffusion | Defaults (dynamic wave, advection scheme 3) |
| Time step | 4.2 s |
| Computed period | mov: 0:00 on July 15 to 0:00 on August 26. fix and scour: from July 24, two and a half days before the first discharge measurement |
| Flow at the breach | Default (`f_br_flow = 1`: the fully breached edges are solved with the shallow-water equations, capped at the discharge of a free overfall, and pass sediment). Only the `_f0` cases use `f_br_flow = 0` |
| Bed load | Ashida–Michiue formula, critical Shields number 0.05. The direction includes the bed-slope term (`fluv_slope = 1`) |
| Amount of suspended load | River transport formula (`f_esform = 4`). The settling coefficient follows from the vertical profile of the concentration (`f_suspbeta = 1`) |
| Transport of the suspended load | By discharges rearranged so that the sand does not mix with the neighbouring rows (`f_scalar_flux = 1` in `&list_enc`, the default) |
| Roughness of the grains | 0.0122 (`sed_rn`, used only for the shear in the bed-load formula) |

The two settings of the suspended load change the shape of the channel and the discharge greatly.

- **Transport.** When the discharges of the water computation carry the sand as they are (`f_scalar_flux = 0`; "without the rearrangement" in
  this example), the sand of a channel along the flow mixes with the neighbouring rows, an error of the computation. The water of the channel,
  diluted in this way, picks up more sand than it should, and a channel one cell wide keeps deepening. The default, 1, removes almost all of
  this mixing ([rearranging the carrying discharge](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-flux)).
- **Formula.** The river transport formula was chosen because it is the closest to the measurements and changes little with the assumed grain
  size. In the measurements of 1993 upstream (Thebes), the sand in the suspended sediment is 0.07 to 0.22 g/L in the mean of the cross-section
  (calculated from Table 2 of Holmes 1996). At the same depth and velocities and for grain sizes of 0.2 to 0.3 mm, this formula
  (`f_esform = 4`) gives 0.6 to 1.2 g/L, several times the measured values. The Itakura–Kishi formula (`f_esform = 2`) varies strongly with the
  grain size, from 0 to 5 g/L, and the van Rijn pickup function (`f_esform = 3`) gives far too much, 10 to 110 g/L
  ([supplement on sediment](../../../docs/en/users_guide/sediment.md#river-transport-formula-f_esform--4)).
  The formula has been compared with measurements up to velocities of about 2.4 m/s and depths of 11 m. The computed velocities stay within
  this range except in 1 to 3 cells at the breach, but the depth exceeds it where the ground is deeply scoured (16 cells at most).

## How to run

```bash
cd examples/breach_mississippi
make              # link to the program, input and settings of all cases (make_init.py)
make run          # the three cases with the virtual wall (fix, scour, mov)
make figs         # figures (Japanese and English) and tables (English)
make sens         # the three cases with the resolved levee, the three with f_br_flow = 0, and one with other settings of the suspended load (optional)
```

On a Xeon of 2.1 to 2.3 GHz, one thread takes about 1 h 35 min for wall_fix and for wall_scour, and about 3 h 40 min for wall_mov
(measured with four or five programs running side by side). The environment variable `OMP_NUM_THREADS` sets the number of threads. The results take 14 to
22 MB per case.

## Results

### Discharge through the breach

![Discharge of the river and width of the breach (both input), and the measured and computed discharge through the breach](figs/discharge.svg)

Panels (a) and (b) are input, and (c) is the discharge through the breach. The computed discharge is the difference between the discharges
through two sections across the river, upstream and downstream of the breach. The table gives the sum over the days of measurement, divided
by the measured sum (virtual wall, default `f_br_flow = 1`).

| Period (number of days measured) | Measured mean (m³/s) | Ground that cannot erode (wall_fix) | Surveyed scour (wall_scour) | Ground moved by sediment transport (wall_mov) |
|---|---:|---:|---:|---:|
| July 26 – August 1 (6) | 5,640 | 0.51 | 1.17 | 0.71 |
| August 3–11 (6) | 7,050 | 0.51 | 1.07 | 0.76 |
| August 18–25 (3) | 4,250 | 0.31 | 0.83 | 0.55 |
| All (15) | 5,920 | 0.48 | 1.07 | 0.71 |
| Mean difference of the daily values (absolute) | — | 53 % | 14 % | 30 % |

- **Over ground that cannot erode the discharge is half the measured one.** The river side is not the cause: the river level is almost the
  measured one (3 cm lower on average at Commerce), and the discharge of the river just upstream of the breach agrees within 9 % with the
  measurements of four days. Beyond the breach the water flows for about 2 km at a depth of 2 to 3 m, and the level falls there by 2.0 m
  (July 31). The resistance of this shallow flow sets the discharge. In reality, just this stretch had become a channel 6 to 20 m deep.
- **The gap widens when the river falls.** On August 25 the river stood 1.7 m lower than at the end of July. The water over the unscoured
  ground becomes shallow, and the computed discharge drops to 0.12 times the measured one. Part of this comes from the compressed time, but
  without compression it is still estimated at only about 0.2 times ([Effect of the time compression](#effect-of-the-time-compression)). In the
  measurements the deep scour kept conveying water, and 2,890 m³/s still flowed.
- **With the surveyed scour the discharge is 1.07 times the measured one.** Neither the roughness nor the formula of the breach was fitted
  to the discharge. The daily values differ by 14 % on average, close to the error of one measurement (about 10 %). The ratio has a trend in
  time, however: from 1.2 at the end of July down to 0.63 on August 25. The excess in July probably arises because the scour left after the
  whole flood is also given to the time when it was still being dug. The contraction of the flow at the two ends of the opening, which the
  model does not count ([Passage width](../../../docs/en/users_guide/passage_width.md#limits), section 7), also makes the discharge too large.
  Part of the shortfall at the end of August comes from the compressed time
  ([Effect of the time compression](#effect-of-the-time-compression)). The estimated roughness of the land does not explain it: with 0.7 times
  the roughness coefficient (a trial with the time compressed 16 times) the ratio still falls, from 1.4 at the end of July to 0.7 on August 25.
  The rest has not been explained. In the run of that time, 70 % of the fall in the water level occurs beyond the scour, on land under 1 to 2 m of
  water. According to the report, the falling river also eroded the ground where the water returned to it, and this erosion still went on in the
  last week of August. It is not in the ground given here. Another possible reason is that part of the scour had been refilled with sand before
  the survey.
- **With ground moved by sediment transport the discharge is 0.71 times the measured one, between the ground that cannot erode and the
  surveyed scour.** Until August 11 the daily ratio is 0.58 to 0.84, and on the three days from August 18 it falls from 0.61 to 0.35. The late
  fall is the same as with the other two grounds. The next section gives the reason for the shortfall.

Some things do not agree. In the run with the surveyed scour the river level at Commerce is 29 cm lower than measured on average. This low
level reduces the discharge and is part of why the ratio is close to 1. The ratio also depends on the estimated roughness of the land: with 0.7
times the roughness coefficient the discharge grows by 16 %, and with 1.3 times it falls by 11 %
([Runs with other conditions](#runs-with-other-conditions)). The drop of about 1 m over some 20 m observed in the breach at the
end of July does not appear in any of the runs (between two points 100 m apart across the breach the level differs by 0.3 m over ground that
cannot erode and by 0.1 m with the surveyed scour). The real breach had a ridge left by the riprap, which is not in the ground of the 100 m
cells.

### Shape of the scour

![Change of the ground level: the survey of February 1994, the run with ground moved by sediment transport (July 31 and August 26), and the run without the rearrangement and with the Itakura–Kishi formula](figs/bed.webp)

Panels (b) and (c) show the run with ground moved by sediment transport (wall_mov), and (d) the run without the rearrangement of
the carrying discharges and with the Itakura–Kishi formula (wall_mov_es2). The computed values in the table are those of August 26. The length of the
channel is the distance from the breach to its farthest point, followed only through the cells scoured deeper than the given depth, and the mean
width is the area of those cells divided by the length.

| | Survey (February 1994) | Computed (wall_mov) | Computed (wall_mov_es2) |
|---|---:|---:|---:|
| Scoured volume (million m³) | 5.2 (report), 5.6 (on the 100 m grid) | 5.4 | 4.0 |
| Area scoured deeper than 1, 5 and 10 m (ha) | 94, 47, 13 | 95, 24, 11 | 45, 26, 21 |
| Length and mean width of the channel deeper than 1 m (m) | 2,170, 430 | 2,210, 310 | 4,080, 93 (one cell) |
| Length and mean width of the channel deeper than 5 m (m) | 1,850, 250 | 1,250, 140 | 3,130, 80 (one cell) |
| Lowest ground in the scour (m) | 77.7 | 67.2 | 73.9 |
| Volume deposited on the land (million m³) | 14 (including sediment from the river) | 5.3 | 3.9 |

![Water depth across the breach (measured and computed), and the lowest ground along the scour](figs/sections.svg)

Panels (a) to (c) compare the water depths across the breach, sorted from deep to shallow (the blue band shows the values on lines 100 m to
either side of the levee line). Panel (d) shows the lowest ground along the scour.

- **The scoured volume and area are close to the survey.** The volume is 0.96 times the surveyed one, and 95 ha are scoured deeper than 1 m
  (94 ha in the survey). Divided by the distance along the channel, the volume on the land side is 0.7 to 1.0 times the surveyed one
  everywhere down to 2.6 km. Only the sand of the river bank is scoured twice as much.
- **The deep channel is narrower and shorter than surveyed.** The channel deeper than 5 m has two thirds of the surveyed length and half the mean
  width. The lowest ground along the channel (panel (d) of the second figure) is 0.4 to 10 m below the survey in the 4 sections within 600 m of the
  levee and 1 to 6 m above it in the 4 sections beyond 900 m. From about 400 m the deep part splits into two lines, each one cell wide, and the
  ground between them is scoured by 4 m at most.
- **The discharge falls short because the channel beyond 900 m is too shallow.** In the run on August 9, the water level falls by only 0.2 m
  from the breach to 600 m beyond it and by 0.8 m over the next 1.6 km. The conveyance (the 5/3 power of the water depth, summed along a line
  of 600 m across the channel) is 0.8 to 1.4 times that of the run with the surveyed scour up to 600 m, but 0.3 to 0.6 times from 900 to 2,200 m.
- **The computation has no process that widens the channel.** A real scour widens because its underwater slopes collapse and are eroded
  sideways. In a trial version that also moves sand sideways off the walls of the channel, the channel became about as wide as surveyed down to
  1.2 km from the breach, but only with more than 100 times the strength measured in experiments
  ([development record §254](../../../docs/developer/254.md), in Japanese). Which process is missing is not known. Channels that become too
  narrow and too deep are common in depth-averaged two-dimensional computations of sediment transport. Many are reported to damp this by making
  the effect of the bed slope on the transport stronger than it really is (Baar et al. 2019).
- **Two cells of the river bank are scoured to the bottom of the assumed sand layer (25 m thick)**, at 67.2 m and 71.5 m. The depth there is
  set by the input and is not a result.
- **The deposited sand is uneven from cell to cell (a checkerboard pattern).** This is an error of the computation on the grid, not a real shape.
  Over one third of the places where the mean thickness is 0.3 m or more, the thickness alternates between neighbouring cells by more than ±50 %
  of the mean. It also appears with the other transport and formula (panel (d) of the first figure). Read the thickness of the deposit as an
  average over several cells.
- **Without the rearrangement and with the Itakura–Kishi formula (wall_mov_es2), the channel is one cell wide everywhere.** It does not
  turn south as the surveyed one does but runs straight for 4 km along the diagonal of the grid. Sand of 2 to 4 m settles on both sides, the
  scoured volume is 0.72 times the surveyed one, and the discharge is 0.57 times the measured one. The channel stays one cell wide for two
  reasons. One is an error of the computation: this transport mixes the sand with the neighbouring rows, so a channel one cell wide is dug deeper
  than it should be and that sand settles on both sides
  ([effect of the numerical diffusion](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-impact)). The other is that the entrainment of
  this formula is zero below a velocity of about 1.6 to 2.1 m/s: once the flow gathers in the channel, the cells beside it are no longer eroded.
  [Runs with other conditions](#runs-with-other-conditions) shows the runs in which only one of the two is changed.

### Representation of the levee and formula of the breach

![Discharge through the breach for the two representations of the levee and for f_br_flow](figs/cases.svg)

The table gives the sum of the discharges on the 15 days, divided by the measured sum.

| Ground | Virtual wall, `f_br_flow = 1` (default) | Virtual wall, `f_br_flow = 0` | Resolved levee |
|---|---:|---:|---:|
| Ground that cannot erode | 0.48 | 0.46 | 0.46 |
| Surveyed scour | 1.07 | 0.78 | 1.06 |
| Ground moved by sediment transport | 0.71 | 0.47 | 0.72 |
| Ground moved by sediment transport (without the rearrangement, Itakura–Kishi formula) | 0.57 | 0.40 | 0.52 |

The runs of the last row with `f_br_flow = 0` and with the resolved levee differ from wall_mov_es2 only in the treatment of the breach or in the
representation of the levee. The Makefile does not include them.

- **The virtual wall and the resolved levee give nearly the same discharge.** With the resolved levee it is only 5 % smaller over ground that
  cannot erode, 1 % smaller with the surveyed scour and 1 % larger on ground moved by sediment transport. The scoured volumes, 5.9 million m³
  with the resolved levee and 5.4 million m³ with the virtual wall, differ by a tenth. Without the rearrangement and with the Itakura–Kishi
  formula the discharge differs by 9 % and the scoured volume is 3.0 against 4.0 million m³, because small differences of the conditions change how far
  a channel one cell wide grows.
- **The setting that treats the breach only as a weir (`f_br_flow = 0`) underestimates the discharge of a submerged breach.** Over ground that
  cannot erode it differs from the default by only 5 %, but with the surveyed scour it gives 27 % less. This setting caps the discharge at the
  amount that would remove the difference of the water levels on the two sides within one time step. Where the water in the breach is 6 to
  20 m deep, a small difference drives a large flow, so the cap sets the discharge, and the difference across the breach grows from 0.1 m to
  0.7 m (July 31). The discharge depends on the time step: in a trial with half the time step (2.1 s) it grew by 16 to 21 % (a change
  within 1.5 % with the default). On ground moved by sediment transport the same cap widens the difference across the breach from 0.1 m to 0.4 m
  (July 31). Although 4.2 million m³ are scoured, the discharge is about the same as over ground that cannot erode and 34 % smaller than with the
  default. With this setting the sediment does not pass through the breach either.

### Effect of the time compression

The runs were compared with runs in which the river discharge, the water levels and the width of the breach change 16 times as fast as in
reality, instead of the 8 times of this example (virtual wall, sum over the 15 days of measurement).

| Ground | Discharge divided by the measured one (8 times → 16 times) | Volume scoured by August 26 (million m³) |
|---|---|---|
| Ground that cannot erode | 0.48 → 0.47 | — |
| Surveyed scour | 1.07 → 1.07 | — |
| Ground moved by sediment transport | 0.71 → 0.71 | 5.4 → 5.6 |
| Ground moved by sediment transport (without the rearrangement, Itakura–Kishi formula) | 0.57 → 0.64 | 4.0 → 5.1 |

- **Where the ground does not move, nothing changes as long as the river is high.** Until August 11 the daily values differ by 2 % or less,
  except on July 26 and 27 (up to 7 %).
- **In late August, when the river falls, a stronger compression gives a smaller discharge.** The river falls faster by the factor of the
  compression, but the water stored on the land drains no faster. Its level therefore stays too high and holds back the flow through the breach.
  With the surveyed scour, the discharge on August 25 is 0.58 times the measured one in the run compressed 16 times, 0.63 times for 8 times and
  0.66 times for 4 times; without compression it is estimated at about 0.7 times. Most of the shortfall is therefore not due to the compression.
  Over ground that cannot erode the values of that day are 0.05, 0.12 and 0.17 times, and the estimate without compression is about 0.2 times.
- **With ground moved by sediment transport, too, almost nothing changes.** The scoured volume differs by 2 %, and the length (2,210 m) and the
  mean width (310 m and 320 m) of the channel deeper than 1 m are nearly the same. The discharge becomes smaller only on August 18–25 (from 0.55
  to 0.54 times), for the same reason as where the ground does not move.
- **Without the rearrangement and with the Itakura–Kishi formula, the result depends on the compression.** With the 16-fold compression the
  channel deeper than 5 m grows from 3.1 km to 4.2 km, and 1.3 times as much is scoured, because small differences in the conditions change how
  far a channel of one cell grows (next section).

### Runs with other conditions

One condition at a time was changed, and the runs are compared with each other at a time compression of 16. The base runs are wall_fix,
wall_scour and wall_mov (terr_scour for the corner rule only) at the same compression. The discharge is compared as the sum of the 12 days
measured until August 11. The runs were made by changing the constants of `make_init.py`, `param.txt` and the values of the ground and the
roughness; the Makefile does not include them. The width of the breach, the thickness of the sand layer and the roughness of the scoured
ground were not varied.

**Runs where the ground does not move** (virtual wall unless stated)

| Changed condition | Ground | Change of the discharge (sum of 12 days) | Range of the daily changes |
|---|---|---|---|
| Roughness of the land 0.7 / 1.3 times | cannot erode | +8.3 % / −7.7 % | +6.9 % to +10 % / −8.8 % to −6.7 % |
| Roughness of the land 0.7 / 1.3 times | surveyed scour | +16 % / −11 % | +15 % to +17 % / −12 % to −10 % |
| Ground within 1 km of the breach 0.3 m lower / higher | cannot erode | +8.1 % / −9.4 % | +7.3 % to +11 % / −12 % to −8.1 % |
| Cells of 50 m (values of the 100 m cells divided) | cannot erode | −4.6 % (6 days) | −5.7 % to −3.7 % |
| Cells of 50 m (same) | surveyed scour | −2.3 % (6 days) | −2.5 % to −2.2 % |
| Corner rule `f_opening_dynamic = 4` (resolved levee) | surveyed scour | −1.5 % | −1.8 % to −0.9 % |

- **Errors in the estimated roughness or ground level cannot explain why the discharge over ground that cannot erode is half the measured one.**
  The base run gives 0.51 times the measured discharge, and changing the roughness, the ground level or the grid spacing only moves it between 0.46
  and 0.55 times.
- **With the surveyed scour the discharge depends on the roughness of the land.** The 1.11 times of the base run becomes 1.28 times with 0.7
  times the roughness coefficient and 0.99 times with 1.3 times. How close the run comes to the measurement therefore also depends on the
  estimated roughness.
- **The grid spacing and the corner rule change the discharge by 5 % or less.** The corner rule closes the diagonal flow that cuts the corner of an
  opening in a wall ([Passage width](../../../docs/en/users_guide/passage_width.md#corner-rule), section 5.4).

**Runs with ground moved by sediment transport** (virtual wall; volume and shape of the scour on August 11; the sand layer is 25 m thick, so
nothing is scoured deeper than 25.0 m)

| Changed condition | Discharge (ratio to the measurement) | Scoured volume (million m³) | Length / mean width of the channel deeper than 1 m (m) | Length / mean width of the channel deeper than 5 m (m) | Deepest scour (m) |
|---|---:|---:|---:|---:|---:|
| Measurement and survey (surveyed in February 1994) | 1 | 5.6 | 2,170 / 430 | 1,850 / 250 | 20.9 |
| Base run | 0.74 | 4.5 | 2,070 / 280 | 1,110 / 140 | 25.0 |
| Bumps of 0.1 m on the ground at the start (random set 1) | 0.74 | 4.7 | 2,210 / 260 | 1,110 / 140 | 25.0 |
| Same (random set 2) | 0.74 | 4.6 | 2,210 / 250 | 1,110 / 140 | 25.0 |
| Grain size 0.2 mm | 0.78 | 5.0 | 2,210 / 290 | 1,110 / 140 | 25.0 |
| Grain size 0.3 mm | 0.72 | 4.2 | 2,160 / 240 | 1,110 / 140 | 25.0 |
| Coefficient of the formula `susp_esa` 0.008 (0.012 if omitted) | 0.70 | 3.3 | 1,210 / 220 | 970 / 160 | 25.0 |
| Lateral mixing of the suspended load `susp_disp_t = 0.6` (none if omitted) | 0.74 | 4.6 | 2,070 / 270 | 1,110 / 140 | 25.0 |
| Angle of collapse `repose_phi` 6° (default 30°) | 0.76 | 4.5 | 2,070 / 300 | 1,110 / 150 | 17.3 |
| Bed load only (no suspended load) | 0.54 | 0.4 | 480 / 190 | 0 / 0 | 3.6 |
| Only the transport changed: no rearrangement (`f_scalar_flux = 0`) | 0.79 | 5.6 | 2,780 / 190 | 1,810 / 140 | 25.0 |
| Only the formula changed to Itakura–Kishi (`f_esform = 2`) | 0.47 | 1.2 | 680 / 210 | 340 / 88 | 23.7 |
| Both changed (the settings of wall_mov_es2) | 0.65 | 4.9 | 4,180 / 100 | 4,220 / 78 | 25.0 |
| Both changed, with bumps of 0.1 m on the ground at the start (random set 1) | 0.60 | 3.5 | 3,230 / 96 | 2,700 / 81 | 24.2 |

- **The results change little with small differences in the assumed grain size or in the ground at the start.** With grains of 0.2 and 0.3 mm the
  discharge is 0.78 and 0.72 times the measured one and 5.0 and 4.2 million m³ are scoured. The two runs with bumps on the ground at the start
  both give 0.74 times, with 4.7 and 4.6 million m³. The reason is that, with the formula of `f_esform = 4`, the sand concentration
  depends little on the grain size: in a flow of 2 m/s, 5 m deep, it is 1.1, 1.2 and 1.5 g/L for 0.3, 0.25 and 0.2 mm. The report describes the
  sand only as "fine to medium" (which corresponds to 0.125 to 0.5 mm), so the grain size is an assumed value.
- **Changing the coefficient of the formula within the range recommended by its author changes the scoured volume by about 30 %.** With
  `susp_esa` at 0.008, the lower end of the range (the value used if omitted, 0.012, is the upper end), 3.3 million m³ are scoured and the
  discharge is 0.70 times.
- **Lateral mixing of the suspended load changes almost nothing.** With the strength of the lateral mixing in rivers (0.6 times the depth times
  the friction velocity), the sand spreads by a standard deviation of less than 50 m while the flow covers 2 km, which is narrower than a
  100 m cell.
- **Lowering the angle of collapse to 6° widens the channel a little and makes its deepest part shallower.** The mean width of the channel
  deeper than 1 and 5 m grows from 280 and 140 m to 300 and 150 m, and the deepest scour falls from 25.0 to 17.3 m. The discharge, 0.76 times,
  changes little. Between cells of 100 m a slope of 30° is a step of 58 m, so nothing collapses with the default angle. The 6° was chosen so
  that a step of 10.5 m collapses; it is far gentler than the angle of repose of sand (about 30°) and has no physical basis.
- **For the discharge and the scoured volume alone, the transport without the rearrangement comes closer to the measurement.** The discharge is 0.79 times, and
  5.6 million m³ are scoured, as in the survey. The mean width of the channel deeper than 1 m, however, narrows to 190 m (280 m in the base run,
  430 m in the survey). This transport digs the channel too deep through an error of the computation that mixes the sand with the
  neighbouring rows, and this error seems to stand in for a process that is missing. In a trial with a breach on flat sandy ground, turning the
  grid by 45° alone changed the scoured volume of this combination by 14 % (by 1 % or less with the settings of the base run;
  [development record §254](../../../docs/developer/254.md), in Japanese).
- **The choice of the pickup formula matters most.** With the Itakura–Kishi formula alone changed, only 1.2 million m³ are scoured, and the
  discharge, 0.47 times, is smaller than over ground that cannot erode (0.51 times). About 60 % of the scoured sand settles within 800 m of the
  breach and makes the path of the water shallower.
- **The run with both changed (the settings of wall_mov_es2) changes greatly with small differences in the conditions.** It seems to scour more
  than the base run, but the channel is one cell wide and 4 km long. With bumps on the ground at the start the volume falls to 3.5 million m³ (70 %),
  and with grains of 0.3 and 0.2 mm it was 1.1 and 11.5 million m³. The value of the Itakura–Kishi formula rises steeply once the shear exceeds
  a certain value (in the same flow as above, the concentration is 0.02, 1.2 and 4.0 g/L for 0.3, 0.25 and 0.2 mm).
- **Nearly all the scour comes from the suspended load.** With bed load only, 0.44 million m³ are scoured (less than a tenth of the survey),
  nowhere deeper than 4 m, and the discharge is only 6 % larger than over ground that cannot erode.

## What the model does not represent, and limits of accuracy

- **Without the scour the discharge is half the measured one.** The discharge through the breach of a river whose bed is lower than the land
  depends on how far the ground is scoured, and cannot be found from the width of the breach alone.
- **The sediment transport does not reproduce the extent of the deep channel.** The channel deeper than 5 m is only half as wide and two-thirds
  as long as surveyed, and the discharge grows too little ([Shape of the scour](#shape-of-the-scour)).
- **The computed scour depends on how the sand is transported and on the formula chosen.** In the table of
  [runs with other conditions](#runs-with-other-conditions), the runs with suspended load scour 1.2 to 5.6 million m³ and give 0.47 to 0.79
  times the measured discharge. This single breach cannot tell which combination is right. The grain size is also an assumed value: the report
  speaks only of "fine to medium sand". Do not take the scour of a single run as a prediction.
- **The widening of the breach is an input.** No formula sets the time, the place or the width of the breach. The report gives only the width,
  so the breach is assumed to open equally to both sides from the middle of the broken stretch. If it opened to one side instead, the flow and
  the scour would concentrate elsewhere.
- **The ground before the breach is an estimate.** No terrain was surveyed just before the breach. The levees and the scour are removed from
  the terrain of 1997 and filled from the contour lines of 1967. The 0.1 to 0.6 m of sand that the flood left on the land are still in it, so
  the ground beyond the breach is probably somewhat higher than it was before the breach.
- **The ground is uniform sand, 25 m thick.** In reality there is a layer of cohesive soil at the surface, a ridge of resistant cohesive soil
  200 to 300 m from the breach and riprap at the foot of the levee, and these set the shape and the extent of the scour. The computed scour
  differs from the survey in place and in shape ([Shape of the scour](#shape-of-the-scour)).
- **Sand from the river is not counted.** The river bed does not move, and the river water enters without sand. In the measurements, about
  60 % of the sediment left on the land came from the river.
- **The cells are 100 m.** The scoured channel is 350 m wide on average, which is 3 to 4 cells, so the depth of its narrow parts is averaged out.
- **The flow is hydrostatic shallow water.** The vortices in the breach, the step of the water surface and the local turbulence that lifts the
  sand are not resolved.
- **Only one breach is compared.** The same agreement cannot be expected for levees of cohesive soil, small rivers or land where the water
  collects until the flow through the breach stops.

## Sources and terms of use of the data

`data_millercity/` was made from the following data and reports. All of them come from agencies of the U.S. government and are in the public
domain in the United States ([explanation by the USGS](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits)).

| File | Content | Source |
|---|---|---|
| `break1993.csv` | Width and discharge of the breach, discharge of the river just upstream of the breach | Table 1 of Jacobson and Oberg (1997) |
| `adcp_sections.csv` | Depth across the breach (4 days, every 25 m) | Read from Fig. 12 of the same report |
| `sections1994.csv` | Ground along eight sections across the scour (February 1994) | Read from Figs. 8 and 16 of the same report |
| `scour1994.csv` | Ground of the 127 cells that receive the scour | Interpolated between the eight sections |
| `ground.txt` | Ground before the breach | USGS National Elevation Dataset (1/9 arc-second, 1997), USGS 3D Elevation Program (1/3 arc-second), Bulliner et al. (2020) (river bed), USGS 1:24,000 topographic maps Thebes SW and Cache (1967) |
| `crest.txt`, `levees.csv` | Lines and crests of the levees | National Levee Database of the U.S. Army Corps of Engineers, Fig. 8 of Jacobson and Oberg (1997) (line of 1993) |
| `code.txt`, `rivermile.txt` | Type of the cell, distance along the river | From the terrain and the levees above |
| `roughness.txt` | 1000 times the roughness coefficient | USGS Annual National Land Cover Database (1992) |
| `river1993.csv` | Daily mean discharge at Thebes, 8 a.m. water levels at four gauges | USGS National Water Information System (07022000), U.S. Army Corps of Engineers, St. Louis District |

- The values read from figures have reading errors of about 25 m in position and about 0.5 m in level (0.3 m in depth).
- To rebuild the files, collect the original data in one directory and run `python3 -I extract_data.py <that directory>` (needs numpy, scipy,
  rasterio, pyproj and matplotlib; the names of the files are at the top of the script). The data come from the following places.

| Data | Where to get them |
|---|---|
| Terrain at 1/9 arc-second (1997) | `ned19_n37x{00,25}_w089x{25,50}_il_kymotn_sast_area8_1997.zip` in `https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/19/IMG/` |
| Terrain at 1/3 arc-second | `n37w090` and `n38w090` in `https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/` |
| Terrain with the river bed | <https://doi.org/10.5066/P9AQ364R> |
| Topographic maps of 1967 | `MO/24000/MO_Thebes%20SW_324306_1967_24000_geo.pdf` and `IL/24000/IL_Cache_307154_1967_24000_geo.pdf` in `https://prd-tnm.s3.amazonaws.com/StagedProducts/Maps/HistoricalTopo/PDF/`. The values read from the contour lines are in `extract_data.py`, so the files are not needed |
| Levees | `https://geospatial.sec.usace.army.mil/dls/rest/services/NLD/Public/FeatureServer/7/query` (89.5 to 89.1° W, 36.9 to 37.25° N, `outFields=*`, `returnZ=true`, `f=json`). Description: <https://levees.sec.usace.army.mil/> |
| Land cover of 1992 | <https://www.mrlc.gov/> (Annual NLCD, Land Cover, 1992) |
| Discharge | <https://waterservices.usgs.gov/nwis/dv/?format=json&sites=07022000&startDT=1993-06-01&endDT=1993-10-31&parameterCd=00060> |
| Water levels | <https://cwms-data.usace.army.mil/cwms-data/> (office=MVS, `Commerce-Mississippi.Stage.Inst.~1Day.0.datman-rev` and so on) |

## References

- Jacobson, R. B. and Oberg, K. A. (1997): Geomorphic changes on the Mississippi River flood plain at Miller City, Illinois, as a result of the
  flood of 1993. *U.S. Geological Survey Circular*, 1120-J. <https://pubs.usgs.gov/publication/cir1120J> (width and discharge of the breach,
  surveys of the scour and the deposit)
- Holmes, R. R., Jr. (1996): Sediment transport in the lower Missouri and the central Mississippi Rivers, June 26 through September 14, 1993.
  *U.S. Geological Survey Circular*, 1120-I. <https://pubs.usgs.gov/publication/cir1120I> (measurements of the suspended sediment in the flood)
- Bulliner, E. A., Lindner, G. A., Remo, J. W. F., Jacobson, R. B. and Paukert, C. P. (2020): Base Terrain and Bathymetry for the Middle Mississippi
  River. *U.S. Geological Survey data release*. doi:[10.5066/P9AQ364R](https://doi.org/10.5066/P9AQ364R) (terrain of the river bed)
- Baar, A. W., Boechat Albernaz, M., van Dijk, W. M. and Kleinhans, M. G. (2019): Critical dependence of morphodynamic models of fluvial and tidal
  systems on empirical downslope sediment transport. *Nature Communications*, 10, 4903.
  doi:[10.1038/s41467-019-12753-x](https://doi.org/10.1038/s41467-019-12753-x) (how the
  strength of the slope effect on the transport relates to the depth of channels)

## Related documents

- [Bars, meanders, banks and levees](../../../docs/en/users_guide/river_banks.md) (primer: how levees breach, and the scour and deposits around the opening)
- [Breaches in the supplement on channels](../../../docs/en/users_guide/channel_models.md#4-breach) — equations of the flow and the sediment at
  fully breached edges, comparison with experiments and resolved levees, choice of the representation and limits
- [Channels and levees](../../../docs/en/users_guide/channel.md) — virtual-wall levees and `&list_channel_breach`
- [Prescribed bed motion](../../../docs/en/users_guide/bedmotion.md) — lowering a resolved levee with a time series
- [Supplement on sediment](../../../docs/en/users_guide/sediment.md) — formulas of bed load and suspended load and their limits
- [Example breach_flume](../../breach_flume/en/README.md) — a laboratory experiment with a sand levee along a channel (river bed and land at the
  same level)
- [Example levee_breach](../../levee_breach/en/README.md) — flooding from a river, and the ways to represent the breach
- [Test breachflow](../../../test/breachflow/en/README.md) — flow and sediment at a breach compared with theory and resolved levees
