# ea_2d_benchmark/test7 — a flood that spills from a river onto floodplains and drains again (exchange over levees, through an opening and a culvert)

> English mirror of examples/ea_2d_benchmark/test7/README.md. The Japanese file is the master copy.

[日本語](../README.md) | [entry page of the benchmark](../../en/README.md)

A flood runs down a river, spreads over levees and banks onto three floodplains, and returns to the river through an opening in a levee and
over low parts of the banks when the river falls. This is Test 7 of the benchmark of two-dimensional flood models of the UK Environment
Agency (Néelz and Pender 2013), set on about 19 km of the River Severn in England and the floodplains around the town of
Upton-upon-Severn (real terrain, hypothetical flood). How much water enters a floodplain is decided by the depth of the water passing over
the levee, which can be as small as 10 cm. The test shows how well a computation that solves river and floodplains together can represent
this exchange.

Most of the other participating models solve the river with one-dimensional cross-sections and link it to the two-dimensional floodplains.
ENCflow solves both on the same grid, so the river is represented by cells of 20 m. This page also shows how that was done and what the
coarseness does. The only setting that differs from the defaults is that the advection term between channel cells is dropped
([reason](#advection-term-in-the-river)).

**What this example shows**

- **The levels at the peak of the flood agree with the participating models.** At 12 of the 13 places compared (four river sections, nine
  points on the floodplains) the peak level is inside the range of the models.
- **The remaining place (point 9) is one where water that just passes a levee collects.** The river rose above the low part of the levee
  by only 8 cm, and the level at point 9 stops 0.17 m below the lower limit of the range. The peak levels of the participating models are
  themselves spread over 1.4 m. A few centimetres of water depth on the levee change the flooding behind it by more than 1 m.
- **In a river that is only a few cells wide, the default setting gives levels that are too high.** The advection term in the river acts as
  additional resistance. Without it the levels of the flood agree, but at low discharge the levels are still about 0.1 m above the
  range of the participating models.
- **Speeds on the floodplains are indicative only.** Even among the participating models the highest speeds differ by a factor of 2 to 8.
- **Part of the water stays on the floodplains.** When the river is back to its initial level after 72 hours, 4.4 million m³ remain on the
  three floodplains. The level that remains is set by the lowest part of the levee or bank.

**Contents**

- [Setup](#setup)
- [What the results are compared with](#what-the-results-are-compared-with)
- [Running](#running)
- [Results](#results)
- [Advection term in the river](#advection-term-in-the-river)
- [Limits](#limits)
- [Related pages](#related-pages)

![Greatest depth on the floodplains, and levels at river sections and floodplain points](figs/overview.webp)

Left: greatest depth on the floodplains (the river is grey). Right: levels at two river sections (M025, M045) and four points on the
floodplains. Grey is the range of the participating models.

## Setup

| Item | Value |
|---|---|
| River | about 19 km of the River Severn. A river bed about 90 m wide on average is built from 42 cross-sections (M013 to M054) |
| Floodplains | three, 6.6 km² in all. Floodplains 1 and 2 are separated from the river by levees, floodplain 3 by natural banks |
| Roughness | Manning's n = 0.028 (river), 0.04 (floodplains) |
| Initial condition | level water surface at 9.8 m (water only in the river) |
| Inflow | at the upstream end of the river. It starts to rise after 1 hour, grows from 200 to 1,000 m³/s until 8.4 hours and is back at 200 m³/s after 31 hours |
| Downstream end | rating curve (the outflow follows from the level) |
| Structures | the culvert of the Pool Brook (5 m in diameter, between the river and floodplain 3), and an opening in the levee of floodplain 1 (10 m wide, invert at 10 m) |
| Grid and time step | 20 m (5,240 channel cells, 16,519 floodplain cells), 0.8 s (largest Courant number 0.51). The run covers 72 hours |
| Output points | four river sections (M015, M025, M035, M045) and 18 points on the floodplains |
| Shallow-water settings | defaults ([dynamic wave](../../../../docs/en/users_guide/shallow_water.md), eight neighbours, momentum-conserving advection of second order). Only the advection term between channel cells is dropped (`f_channel_advection = 0`) |

![Ground elevation, position of the river and output points, and the river bed in four sections](figs/setup.webp)

### The river on a grid

The report specifies the river as one-dimensional cross-sections and the floodplains as a two-dimensional grid of 20 m, linked over the
crests of the banks and through structures. In ENCflow the river, too, consists of cells of the same 20 m grid. The input was prepared as
follows ([make_inputs.py](../make_inputs.py) and [extract_inputs.py](../../extract_inputs.py)).

- **River bed**: the cross-sections are interpolated along a smooth centre line through their positions and averaged over each 20 m cell.
  Cells with at least 5 % river are channel cells, the others floodplain. In the right part of the figure above, the black line is the
  official cross-section and the blue lines are the beds of the cells. The river is 5 to 7 cells wide, bank cells included.
- **River width**: bank cells are given the width that the river occupies within them (`fn_width` of
  [Rivers and banks](../../../../docs/en/users_guide/channel.md)).
- **Banks and levees**: the elevations of the bank lines of the official data are given as the crest (`fn_bank`) of the channel cells. The
  flow over the crest is computed with a weir formula, so that the height of a levee narrower than the cells takes full effect. Roads and
  levees on the floodplains are represented by raising the cells they cross to the crest (the 40 m wide opening under the road A4104 is at
  11.4 m).
- **Structures**: the culvert and the opening in the levee are [culverts](../../../../docs/en/users_guide/structure.md). The circular
  culvert is replaced by a rectangular one of the same area, 3.927 m wide and 5 m high.
- **Upstream and downstream ends**: the inflow is added to the cells at the upstream end. At the downstream end, the discharge of the given
  rating curve is taken out of five low cells (`div_rule` of a diversion).

The output follows the official points and sections. The value at a point on the floodplain is that of the cell containing it. The level at
a river section is that of the lowest cell crossed by the section line; the speed is the discharge through a transect across the river
divided by the area of the official cross-section below the computed level, which is the same definition as the mean speed of a
one-dimensional river model.

## What the results are compared with

**The range of the participating models** is the lower and the upper limit of the results of the six models that took part in this test and
solve the full shallow-water equations (InfoWorks ICM, ISIS 2D, MIKE FLOOD, SOBEK, TUFLOW, XPSTORM), read from the figures of the report
(see the [entry page](../../en/README.md#what-the-results-are-compared-with)). Only SOBEK solved the river on a two-dimensional grid, and
used 10 m because 20 m was considered too coarse. The other five solved the river with one-dimensional cross-sections. The figures cover 72
hours at points 6 and 8 and the first 40 hours elsewhere.

The report states that the models agreed less well in this test than in others: the formula for the flow over the levees and the
representation of the opening were left to the participants.

**The steady water-surface profiles of the river** are one-dimensional computations from the cross-sections ([refs.py](../refs.py),
standard step method). They serve to study, at constant discharge, what the representation by 20 m cells does.

## Running

```bash
cd examples/ea_2d_benchmark/test7
make            # link to the program, inputs input/ etc., settings param_*.txt of the sensitivity cases
make run        # run (about 4 hours)
make figs       # figures in figs/ and en/figs/; also computes the steady profiles if they are missing (refs.py, a few seconds)
make tables     # the tables behind the numbers of this page
make sens       # the run with the advection term in the river, and steady flow in the river alone (optional; about 2 hours in all)
```

The annotated settings are in `param.txt`. The run takes about 4 hours with 2 threads on a virtual machine with 4 cores (Xeon, 2.1 GHz);
the participating models took 3 minutes to 3.2 hours. Their time steps were 1 to 15 s, but ENCflow advances in time explicitly and needs
0.8 s because of the speed of waves in a river 8 to 10 m deep.

`make figs` redraws the figures that also use the results of the sensitivity cases (`steady.svg` and `sens.svg`) only when `make sens` has finished;
otherwise the figures supplied with the example stay as they are.

## Results

### Spreading and draining of the flood

![Depth on the floodplains after 6, 12, 18, 24, 48 and 72 hours](figs/spread.webp)

- **5 to 8 hours**: the first water reaches a hollow outside the levee (point 1), points 5 and 6 near the opening, and points 10 and 11
  behind the culvert. After 7 hours the levee of floodplain 1 and the banks of floodplain 3 begin to be overtopped.
- **10 to 16 hours**: water that has passed the levee of floodplain 2 collects there, and the three floodplains are connected with the river
  at almost the same level. At most 5.1 km² are flooded deeper than 0.1 m (78 % of the
  floodplains), with a mean greatest depth of 1.8 m.
- **From 18 hours**: the river falls, and the water returns to it through the opening, the culvert and the low parts of the banks.
- **72 hours**: 0.36, 2.11 and 1.97 million m³ remain on floodplains 1, 2 and 3. The water on floodplain 2 cannot leave because it is below
  the lowest part of the levee (12.5 m).

Through the opening of floodplain 1, 0.63 million m³ flow from the river to the floodplain between 4.8 and 9.3 hours (at most 68 m³/s), and
2.0 million m³ return to the river afterwards. More water returns than has entered because most of it came over the levee.

### Levels and speeds in the river

![Levels at the four river sections and speeds at two of them](figs/river.svg)

| | M015 | M025 | M035 | M045 |
|---|---|---|---|---|
| Peak level: ENCflow | 14.57 m | 13.40 m | 12.57 m | 12.17 m |
| Peak level: range of the models | 14.48–14.83 m | 13.24–13.56 m | 12.56–12.67 m | 12.01–12.32 m |
| Time of the level inside the range | 78 % | 78 % | 78 % | 72 % |
| Time of the speed inside the range | — | 57 % | 87 % | — |
| Highest discharge | 1,000 m³/s | 930 m³/s | 769 m³/s | 666 m³/s |

- **During the flood** the levels are inside the range or at most 6 cm above it (only at M045, furthest downstream, up to 10 cm between 12
  and 14 hours). After 7 hours the river rises much more slowly because water escapes over the banks to the floodplains; when these are
  full, it rises again.
- **At low discharge** the levels are up to 11 to 14 cm above the range (from 31 to 34 hours). This comes from the coarse representation
  of the river bed by 20 m cells, which is examined in [Advection term in the river](#advection-term-in-the-river).
- **The speed at section M025** is up to 0.17 m/s above the range between 7 and 23 hours. The level is inside the range, so the discharge
  through this section is larger than in the participating models (928 m³/s after 9 hours; estimated from the ranges of level and speed,
  756 to 890 m³/s in the models). Less water leaves the river for the floodplain upstream of this section than in the models.
- **At the start of the run** the speeds are below the range until 0.4 hours, and the levels up to 5 cm above it between 1 and 3 hours. The
  run starts from still water as the report prescribes, but the curves of the speeds of the participating models start from flowing water.

On its way downstream the peak discharge falls from 1,000 m³/s to 666 m³/s, because the floodplains store water, and comes 7 hours later.

### Levels and speeds on the floodplains

![Levels and speeds on the floodplains](figs/plain.svg)

| Point | Place | Peak level (participating models) | Level after 72 hours | Time inside the range |
|---|---|---|---|---|
| 1 | hollow outside the levee of floodplain 1 | 13.48 m (13.34–13.60) | 12.18 m | 100 % |
| 2 | north of floodplain 1 | 13.22 m (13.15–13.40) | 11.62 m | 93 % |
| 6 | south end of floodplain 1, near the opening | 13.18 m (13.00–13.29) | 11.31 m | 92 % |
| 8 | floodplain 2 | 12.75 m (12.33–12.94) | 12.52 m | 100 % |
| 9 | area enclosed by levees south of floodplain 2 | 11.18 m (11.36–12.79) | 11.18 m | 0 % |
| 11 | floodplain 3, behind the culvert | 12.67 m (12.63–12.90) | dry | 56 % |
| 12 | west of floodplain 3 | 12.40 m (12.40–12.55) | 11.57 m | 55 % |
| 14 | east of floodplain 3 | 12.49 m (12.47–12.62) | 11.57 m | 60 % |
| 17 | south of floodplain 3 | 12.40 m (12.40–12.54) | 11.57 m | 60 % |

- **From the arrival of the water until it begins to fall**, eight of the nine points are inside the range (point 14 is 8 cm too high for
  a moment just after the arrival); the exception is point 9.
- **While the water drains** (after 26 hours), differences appear. Points 2 and 6 are up to 3 and 11 cm above the range, points 12, 14 and 17
  up to 4 cm above it, and point 11 up to 13 cm below it. At point 11 the water drains through the culvert when the river falls, and the
  point becomes almost dry; in the participating models water 0.1 to 0.8 m deep remains.
- **The levels that remain** are close to those which the report expects from the lowest parts of banks and levees (12.13 m at point 1,
  12.5 m on floodplain 2, 11.5 m on floodplain 3).
- **Speeds** are inside the range for 34, 69 and 43 % of the time at points 2, 6 and 17. At points 2 and 6 they are up to 0.07 to 0.08 m/s
  below it, at point 17 up to 0.13 m/s above it when the water arrives. The report, too, states that speeds are unlikely to be accurate in
  computations of a river with floodplains and are indicative only.

### Point 9: flooding decided by a few centimetres of overtopping

The area of point 9 is enclosed by levees, and water enters only when the river is above the low part of the levee (12.49 m). In ENCflow the
level at section M035 is above it only between 13 and 18 hours, by at most 8 cm. The water that came in stopped at a depth of 0.46 m at
point 9. According to the report the river was 8 to 13 cm above the low part in the participating models, too. Yet in four of them the area
filled to the level of the river, more than 1.8 m deep, while in the other two (SOBEK and XPSTORM) it did not fill.

The discharge over a weir is proportional to the depth over it to the power of 1.5: with 13 cm it is twice that with 8 cm. Errors of this
size cannot be avoided, neither in the height of a levee nor in the level of a river. For floods that just overtop a levee, a single run
should not be used to decide whether the land behind it is flooded; it has to be seen together with runs in which the river or the levee is
about 10 cm higher or lower.

## Advection term in the river

By default the advection term is computed between channel cells as well. In this river it acts as additional resistance and makes the levels too
high, so it was dropped with `f_channel_advection = 0`. The table compares trial runs, in which the channel cells alone carry a constant
discharge for 16 hours (at the end the levels change by less than 5 mm per hour), with steady water-surface profiles computed from the
cross-sections.

![Water-surface profiles for 200 and 600 m³/s](figs/steady.svg)

| Discharge | Computation | M015 | M025 | M035 | M045 |
|---|---|---|---|---|---|
| 200 m³/s | steady profile (conveyance from the hydraulic radius of the section) | 10.04 | 9.42 | 8.71 | 7.76 |
| | steady profile (conveyance summed over the depths) | 9.79 | 9.21 | 8.54 | 7.61 |
| | the same, bed levelled every 20 m | 10.03 | 9.43 | 8.74 | 7.81 |
| | ENCflow without the advection term (this example) | 10.14 | 9.52 | 8.84 | 7.95 |
| | ENCflow, default | 10.90 | 10.18 | 9.34 | 8.38 |
| 600 m³/s | steady profile (conveyance from the hydraulic radius of the section) | 13.90 | 13.20 | 12.32 | 11.59 |
| | steady profile (conveyance summed over the depths) | 13.19 | 12.58 | 11.98 | 11.34 |
| | the same, bed levelled every 20 m | 13.31 | 12.69 | 12.07 | 11.41 |
| | ENCflow without the advection term (this example) | 13.55 | 12.89 | 12.22 | 11.59 |
| | ENCflow, default | 14.52 | 13.89 | 13.19 | 12.33 |

The values are levels in metres. ENCflow computes the friction from the depth of each cell, which corresponds to the conveyance summed over
the depths.

- **By default the levels are 0.6 to 1.3 m above the steady profiles.** The cause is that a river with sloping banks is represented by only a
  few cells: the momentum of the water that moves between the shallow cells next to the banks and the middle is lost at the bank. In a trial
  with the bed made level across the river, the difference made by the advection term shrinks from 0.4–0.8 m to about 0.1 m. It also happens
  in uniform flow in a straight river ([advection term](../../../../docs/en/users_guide/advection.md#445-limits-of-the-default-rules),
  §4.4.5; [test/rivsect](../../../../test/rivsect/en/README.md)).
- **Without the advection term the levels at 200 m³/s are still 0.1 to 0.35 m above the steady profiles.** The difference from the profile
  with the conveyance summed over the depths, as in ENCflow, is 0.30 to 0.35 m. About 0.2 m of it comes from averaging the bed over 20 m
  cells, which makes the deep part of the river shallower (levelling the bed every 20 m raises the steady profile by as much). The
  remaining 0.1 m or so is attributed to the depth of the water that moves between the bank and the middle, which is set too small (cause 1 in
  [test/rivsect](../../../../test/rivsect/en/README.md#results)). In a trial that adds the setting which uses the same depth in both
  directions ([f_hcap_upwind = 3 with f_dry_head_cap = 5](../../../../docs/en/users_guide/dry_head_cap.md#42-5-the-same-edge-depth-in-both-directions-on-a-deeply-submerged-slope)),
  the levels fell by about another 0.2 m.
- **With that setting alone, keeping the advection term, the error is roughly halved.** The levels differ from the steady profiles by
  0.3–0.6 m at 200 m³/s and by 0–0.7 m at 600 m³/s (a trial that adds the two lines of `&list_enc` to `param_river200adv.txt` and
  `param_river600adv.txt`).
- **At 600 m³/s the steady profiles themselves differ by 0.3 to 0.7 m**, depending on whether the conveyance follows from the hydraulic radius
  of the section or is summed over the depths. ENCflow without the advection term lies between them.
- **The setting suits the comparison.** The specification of the report also neglects the losses in the bends of the river.

In the flood run, too, the default setting does not agree (comparison for the first 24 hours).

![Levels at river sections and floodplain points with the advection term in the river](figs/sens.svg)

| | Time of the levels inside the range (mean of 13 places) | Time of the speeds inside the range (mean of 5 places) | Largest deviation at the four river sections | RMS difference of the levels |
|---|---|---|---|---|
| Without the advection term (this example) | 89 % | 53 % | +0.10 m | — |
| Default (`f_channel_advection = 1`) | 13 % | 55 % | +1.0 m | 0.68 m |

The higher river sends more water over the levees, and at the nine points on the floodplains the levels rise to 0.4 to 2.1 m above the range.

## Limits

- **A river that is only a few cells wide is represented coarsely.** Without the advection term, the higher water surface on the outer side
  of bends and the losses at junctions and sudden expansions are not computed either. If the level at low discharge matters, use a finer
  grid, or a model that solves the river in one dimension.
- **The amount of water that just overtops a levee is uncertain** (point 9). When the depth over the levee is around 10 cm, an error of a few
  centimetres in the level or in the height of the levee changes the overflow considerably.
- **Speeds on the floodplains are indicative only.** Even among the participating models the highest speeds differ by a factor of 2 to 8.
- **The levees do not fail.** ENCflow can compute the
  [breaching of levees](../../../../docs/en/users_guide/channel.md#breach-list_channel_breach) by overtopping, but the specification of
  this test does not include it.
- **The flood is hypothetical and is not compared with observations.** The range of the models was read from figures (error of about one
  pixel) and holds the results of the versions of 2013.

## Related pages

- [Rivers and banks](../../../../docs/en/users_guide/channel.md), [structures](../../../../docs/en/users_guide/structure.md),
  [schemes of the advection term](../../../../docs/en/users_guide/advection.md).
- [Test 5](../../test5/en/README.md): a dam-break flood running down a valley.
- [Test 8B](../../test8b/en/README.md): exchange between a sewer main and the surface.
- The terrain, the cross-sections and the bank lines were made from open data of the Environment Agency
  ([sources and terms of use of the data](../../en/README.md#sources-and-terms-of-use-of-the-data)).

## References

- Néelz, S. and Pender, G. (2013): *Benchmarking the latest generation of 2D hydraulic modelling packages*. Environment Agency, Report SC120002. ISBN 978-1-84911-306-9. (Specification of this test, and the results of the participating models)
