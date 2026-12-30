# meander_cutoff — cutoff of meander loops (by flood overflow and bank retreat) and the old channel turning into still water

> English mirror of examples/meander_cutoff/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This example follows how the loops of a highly sinuous channel (a sine-generated curve) are cut
off by flood water crossing the land or by bank retreat, and how the flow in the old channel
(the loop) stops and it becomes still water, using only landform change on a fixed grid and the
wet/dry judgement. No processing that reconnects the channel centreline or that creates an oxbow
lake is used. Six configurations compare the presence of a flood, the nature of the banks (angle
of repose, slump blocks, cohesive) and the presence of fines. The bed-evolution mechanisms are
the same as in [meander](../../meander/en/README.md), without fixation. The values are
schematic values chosen to make the phenomena easy to see; the example does not reproduce a
particular river.

**Contents**

- [What happens in real meandering rivers](#what-happens-in-real-meandering-rivers)
- [Mechanisms needed to reproduce it](#mechanisms-needed-to-reproduce-it)
- [Geometry and settings](#geometry-and-settings)
- [How to run](#how-to-run)
- [Results](#results)
- [What this model cannot represent (differences from the real phenomena)](#what-this-model-cannot-represent-differences-from-the-real-phenomena)
- [Notes](#notes)
- [Starting points for sensitivity experiments](#starting-points-for-sensitivity-experiments)
- [Related documents](#related-documents)

## What happens in real meandering rivers

- **Neck cutoff**: as a meander loop grows, the upstream and downstream channels approach each
  other at the root of the loop (the neck), the land between them is breached, and the flow
  moves to the short path. The land of the neck narrows by the retreat of the outer banks on
  both sides, and it is also breached when flood water crossing the land cuts a gully. In
  observations on the Powder River in Montana, USA, a cutoff often needed several floods to
  complete; in only one of five cases was it started and completed in a single flood (Gay et
  al. 1998).
- **Closure of the old channel and oxbow lakes**: after the cutoff the flow concentrates in the
  new short channel and the old channel becomes a water body with weak flow. When sediment
  settles at the entrances of the old channel and closes them, it becomes an oxbow lake. How
  fast the entrances fill depends on the angle at which the old channel branches off the main
  channel (Constantine et al. 2010).
- **Planform of meanders**: the planform of natural meandering channels is well approximated by
  a curve whose flow direction angle is a sine function of the distance along the channel (the
  sine-generated curve; Langbein and Leopold 1966).

## Mechanisms needed to reproduce it

![Schematic of the mechanisms](figs/mechanism.png)

Schematic. (a) Cutoff by flood overflow: flood water crossing the inundated land cuts a new
channel through the narrow land between the limbs of the loop. (b) Cutoff by bank retreat: the
outer banks of both limbs face the land between the limbs and retreat, and the cutoff occurs
when that land is breached. (c) After the cutoff: the flow concentrates in the new channel, the
old channel becomes still water, and sediment settles at the entrances (an oxbow lake once they
are closed; the run times of this example do not get that far).

The mechanisms at work in this example and the settings that carry them:

| Real phenomenon | Mechanism in the model | Settings |
|---|---|---|
| Pools and bars in bends, retreat of the outer banks | bedload, bed-slope term and equilibrium secondary-flow term as in meander, with an upper limit on the deviation angle of the secondary flow so that the pools in the sharp bends do not deepen without bound | `f_fluvial = 1`, `fluv_slope = 1`, `f_secflow = 1`, `sec_rmax = 0.3` |
| Collapse of sandy banks | angle-of-repose avalanching (40°; the initial bank, 1.6 m / 2 m = 38.7°, does not collapse; only 42 cells of higher bank whose height is set by the bed upstream (up to 42.6°) collapse a little at the start) | `f_repose = 1`, `repose_phi = 40` |
| Block failure of cohesive banks and protection of the toe by the blocks | bank mode of [rockfall and talus](../../../docs/en/users_guide/geomorph.md#rockfall-and-talus-f_rockfall) (the part of a bank face above the critical height H_c = 1.8 m fails into talus at the toe, which the bedload carries away). In the cohesive configurations the angle of repose is set to 60° so that the banks retreat by slump blocks only. In the configurations with an angle of repose of 40°, avalanching keeps the bank steps within tan 40°·Δx = 1.68 m, so hardly any slump blocks occur | `f_rockfall = 1`, `rf_bank = 1`, `rf_hc = 1.8`, `repose_phi = 60` |
| Flood water crossing the land and incision of a new channel | wet/dry judgement and shallow-water flow (flow over the inundated floodplain is solved along the terrain), with erosion of the floodplain soil | inflow time series `inflow_val`, soil depth `sd.txt` |
| The flow in the old channel stops; the cutoff | no special processing; they emerge from landform change and the wet/dry judgement | — |
| Fines filling the old channel | [suspended sediment](../../../docs/en/users_guide/geomorph.md#suspended-sediment-f_suspend) (0.2 mm, fed at 0.5 × the equilibrium concentration of the inflow cells) and the [ledger of fines in the bed](../../../docs/en/users_guide/geomorph.md#ledger-of-fines-in-the-bed-f_bedfines) | `f_suspend = 1`, `inflow_cs_eq(1) = 1`, `inflow_cs_fac(1) = 0.5`, `f_bedfines = 1` |
| Landform change over a long time | only the landform change is accelerated by the factor morfac | `dt_geomorph = 1`, `morfac = 10` |

For the sources and coefficients of the transport formula, the bedload-direction corrections
and the slump blocks, see ["Mechanisms needed to reproduce it" in
meander](../../meander/en/README.md#mechanisms-needed-to-reproduce-it) (Ashida and Michiue 1972,
Hasegawa 1989, Asahi et al. 2013, Parker et al. 2011).

## Geometry and settings

![Settings](figs/setup.png)

Left: the initial terrain (colour = height above the bed of the nearest centreline point;
blue = channel). The channel above the dotted line y = 70 m is loop 1 and loop 2 (see "Metrics"
below). The red lines are the narrowest land (22 m wide): between the limbs of loop 1 and of
loop 2 (left and right) and between the two loops (centre). The dashed boxes are the three lands
the flood flow crosses (used in the result tables). Top right: height of the land 12 m off the
centreline on both banks (above the bed). Bottom right: inflow (in the no-flood configurations
15 m³/s continues up to 180 h of landform time).

346 m × 206 m, Δx = 2 m (173 × 103 cells). The inputs are made by `make_init.py` (`make`; it
takes about 10 s because the nearest distance from every cell to the centreline is found by
brute force).

- **Channel**: the centreline is a sine-generated curve with direction angle
  θ(s) = ω sin(2πs/Λ) (ω = 105°, Λ = 320 m, 2 wavelengths = 640 m along the channel), joined
  to straight reaches of 60 m at the inlet and 80 m at the outlet (780 m in total). Because ω
  exceeds 90°, the two loops bulging upward are Ω-shaped, wider at the top than at the root, and
  the land between the limbs of a loop is 22 m wide at its narrowest (centreline spacing 42 m).
  Width 20 m, bed 10 − 0.001 s (m) along the distance s, initial depth 0.8 m.
- **Banks**: the floodplain height is everywhere "the maximum bed elevation within a radius of
  24 m + 1.6 m" (so that it is above the water surface of every nearby reach; set from the
  distance along the channel or the valley slope, the downstream floodplain would lie below the
  upstream water surface where the sinuosity is high and would be flooded before any flood). The
  land between the limbs of the loops (the necks) is not lowered either. The land next to the
  channel is 1.60–1.84 m above the bed (median 1.62 m); the higher values are where the height is
  set by the bed upstream, such as the land between the limbs (the steps in the top-right
  panel).
- **Soil**: the erodible soil is 5 m. The 30 m at the upstream and downstream ends are 0
  (non-erodible), and x = 30–180 m is a ramp 0 → 5 m.
- **Inflow**: a segment inflow into the 10 channel cells at the west edge. With a flood, 15 m³/s
  is held for 30 min, raised to 40 m³/s by 40 min and held until 100 min, returned to 15 m³/s
  by 110 min and continued until 180 min (30 h of landform time). Without a flood, 15 m³/s for
  1080 min (180 h of landform time). The east edge is a free outflow.
- **Time**: dt = 0.1 s (CFL of the deep flow in the pools), the landform is updated every 1 s,
  morfac = 10, output every 30 min (5 h of landform time). Roughness n = 0.03.
- **Numerical settings of the flow**: as in meander, advection scheme 3,
  `f_opening_dynamic = 3` (the default), `f_inflow_edge = 2` (see the notes).
- **Discharge that carries the fines**: the cohesive configuration with fines carries the suspended sediment with the
  discharges of the water computation (`f_scalar_flux = 0` in `&list_enc`). The default 1 suppresses the numerical
  mixing of the fines across the flow ([numerical diffusion §3.5](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-flux);
  for the effect on the deposits near the banks, see
  "[What this model cannot represent](../../meander/en/README.md#what-this-model-cannot-represent-differences-from-the-real-phenomena)"
  of meander).

| Case | Parameter file | Inflow | Banks | Landform time | Run time (guide) |
|---|---|---|---|---|---|
| Flood | param.txt | 15 → 40 → 15 m³/s | angle-of-repose avalanching 40° | 30 h | about 18 min |
| Flood + slump blocks | param_slump.txt | same | repose 40° + slump blocks (H_c = 1.8 m, talus 35°; hardly any slump blocks occur) | 30 h | about 18 min |
| No flood: control | param_noflood.txt | constant 15 m³/s | angle-of-repose avalanching 40° | 180 h | about 1 h |
| No flood: slump blocks | param_slump_noflood.txt | same | repose 40° + slump blocks (hardly any occur) | 180 h | about 1 h |
| No flood: cohesive | param_slump_cohesive.txt | same | **cohesive**: repose 60° (no collapse) + retreat by slump blocks only | 180 h | about 1 h |
| No flood: cohesive + fines | param_slump_fines.txt | same; fines (0.2 mm) fed at 0.5 × the equilibrium concentration | cohesive + suspended sediment + ledger of fines in the bed (the initial bed is coarse sand only) | 180 h | about 1 h |

The run times are for the default build (gfortran 13.3, OPT=strict) on 4 threads of an Intel Xeon
(2.3 GHz, 4 cores) with other computations running at the same time; they vary with the load and
are only a guide.

**Metrics** (plot_results.py): the **loops** are the part of the initial channel with y > 70 m
(the limbs and tops of the two loops; 2,265 cells); the part west of x = 160 m is loop 1
(upstream; 1,133 cells) and the part east of it is loop 2 (downstream; 1,132 cells). **Flowing
cells** are cells with depth > 0.05 m and speed > 0.3 m/s. The time of the cutoff is the first
output at which the flowing cells in the loops fall below half the number of loop cells (1,132),
and the time the flow returned to the loop is the first output after it at which the flowing
cells in the loops increase by 100 or more in one output. The **lower bend** is the bend that
swings south from the downstream limb of loop 1 to the upstream limb of loop 2 (the initial
channel with y ≤ 70 m and x = 115–210 m; 469 cells). The **discharge round the top (estimate)**
is the sum of h|V| Δx along a north–south line (y ≥ 140 m) through the apex of the loop (where
the centreline heads east: x = 111 m for loop 1 and x = 214 m for loop 2). The output holds only the speed, not its direction, so the estimate
is too large where the flow crosses the line obliquely or eddies form (against a discharge of
15 m³/s it is 15–16 at first and up to 21 once the loop has widened).

## How to run

```
cd examples/meander_cutoff
make                     # link to the executable and inputs (z.txt, h.txt, sd.txt; about 10 s)
make run                 # the 2 flood configurations (param, param_slump)
make noflood             # the 4 no-flood configurations (noflood, slump_noflood, slump_cohesive, slump_fines)
python3 plot_setup.py    # figs/mechanism.png, setup.png (does not use the results)
python3 plot_results.py  # figs/sequence.png, states.png, final_slump_fines.png and the tables
```

With the argument `en` the figures are drawn with English labels into en/figs/
(`python3 plot_setup.py en`, `python3 plot_results.py en`). plot_results.py reads the ledgers of
collapse and fines from the screen output (Screen.log, Screen_<configuration>.log, kept by the
`make` targets with `2>&1 | tee`). Plotting needs Python 3, NumPy and matplotlib.

## Results

The tables and figures are values computed for all configurations with the default build
(gfortran 13.3, OPT=strict). The tables are excerpts from the output of plot_results.py.

![Flow states](figs/states.png)

Flow state in each configuration. Top two rows: with the flood (landform 5 h = before the flood,
15 h = during the flood, 20 h = just after the flood has receded, 30 h = end). Bottom four rows:
no flood (80, 100, 140 and 180 h). Dark red = flowing inside the initial channel, light red =
flowing outside the initial channel, light blue = standing water (depth > 0.05 m, speed
≤ 0.3 m/s), grey = dry initial channel. Black lines = loops.

### With a flood: overbank flow cuts shortcuts

![Sequence with the flood](figs/sequence.png)

The flood run (param.txt) every 30 min (5 h of landform time). Left: speed; right: bed change
(blue = scour, red = deposition; lines = initial banks).

| t (min) | Landform time (h) | Q (m³/s) | Flowing cells in the loops | Discharge round the top (estimate), loop 1 / 2 (m³/s) | Flowing cells on the three lands / mean bed change of the lands (m) | Flowing cells in the lower bend | Wet outside the initial channel |
|---|---|---|---|---|---|---|---|
| 30 | 5 | 15 | 2,265 | 15.4 / 15.1 | 0 / −0.01 | 469 | 6 |
| 60 | 10 | 40 | 1,589 | 28.6 / 22.6 | 508 / −0.36 | 397 | 4,945 |
| 90 | 15 | 40 | 1,593 | 7.3 / 14.6 | 510 / −0.80 | 287 | 2,382 |
| 120 | 20 | 15 | 883 | 1.1 / 6.6 | 487 / −0.97 | 222 | 2,100 |
| 150 | 25 | 15 | 752 | 0.3 / 7.1 | 469 / −1.03 | 196 | 1,995 |
| 180 | 30 | 15 | 660 | 0.1 / 8.1 | 447 / −1.05 | 195 | 1,926 |

The three lands are the initial land inside the dashed boxes of the settings figure (between the
limbs of loop 1: 180, between the two loops: 303, between the limbs of loop 2: 253; 736 cells in
all). The lower bend has 469 cells.

- **Before the flood only the bends develop** (5 h): pools on the outer banks and bars on the
  inner banks begin to form (deepest scour 1.6 m), and no flow crosses the land.
- **The flood (40 m³/s) makes overbank flow cut shortcuts** (10–15 h): the floodplain is widely
  inundated (4,945 wet cells outside the initial channel), and flow heading east over the land
  between the limbs of loop 1, the land between the two loops and the land between the limbs of
  loop 2 incises the land (508–510 flowing cells on the three lands, mean bed change −0.4 to
  −0.8 m). The discharge round the top of loop 1 falls from 29 to 7 m³/s during the flood (the 29
  at 10 h includes the flow over the inundated floodplain on the line through the apex). The
  pools on the outer banks deepen to 4.05 m during the flood.
- **When the flood recedes the flow moves to the shortcuts, and loop 1 becomes an old channel**
  (from 20 h): the flow leaves the upstream limb of loop 1, crosses the land between the limbs of
  loop 1 and the land between the two loops diagonally, and enters the upstream limb of loop 2.
  The flowing cells in the loops go 2,265 → 883 → 660, and the discharge round the top of loop 1
  is 0.1–1.1 m³/s (at the end, of the 1,133 cells of the initial channel of loop 1, 421 hold
  standing water and 439 are dry). The flow in the lower bend also shrinks (flowing cells
  469 → 195–222). Loop 2 keeps flowing: the discharge round its top is 7–8 m³/s (40–50 % of the
  15 m³/s), and the rest crosses the land between the limbs of loop 2. By the end the land of the
  shortcuts has been incised by 0.8–1.7 m on average (−1.72 m between the limbs of loop 1,
  −0.76 m between the two loops, −0.91 m between the limbs of loop 2).
- **Combined with avalanching at 40°, hardly any slump blocks occur**: flood + slump blocks gives only
  1 m³ of slump blocks. Avalanching keeps the steps to neighbouring cells no larger than
  tan 40°·Δx = 1.68 m, so the bank faces do not reach the critical height H_c = 1.8 m (a warning is
  printed at startup; see "Combined with avalanching" in the
  [supplement](../../../docs/en/users_guide/sediment.md#rockfall-and-talus-f_rockfall)). The time of the cutoff
  (15–20 h) and the shift of the flow are the same as without slump blocks (669 against 660 flowing
  cells in the loops at the end; discharge round the tops 0.1 / 9.1 against 0.1 / 8.1), and
  avalanching moves 1,381 m³ (1,434 m³ without slump blocks).
- **The old channels begin to fill**: at the end the bed of the initial channel has risen by
  +0.45 m on average in loop 1, +0.64 m in the lower bend and +0.75 m in loop 2. By 30 h the
  entrances are not closed and no oxbow lake forms.
- **The size of the flood decides the cutoff** (a trial; no parameter file is provided): with a
  flood peak of 25 m³/s, only 13–25 of the 180 cells of the land between the limbs of loop 1 flow
  during the flood (177–179 at 40 m³/s), no shortcut is cut and the loops keep flowing (1,783
  flowing cells in the loops at 30 h; discharge round the tops 16.3 / 16.0 m³/s).

### No flood: cut off by bank retreat alone

Flowing cells in the loops / discharge round the top of loop 2 (estimate, m³/s) / flowing cells
in the lower bend (of 469). Bold marks the first row after the cutoff.

| Landform time (h) | Control (repose 40°) | Repose 40° + slump blocks | Cohesive + slump blocks | Cohesive + slump blocks + fines |
|---|---|---|---|---|
| 20 | 2,194 / 16.2 / 445 | 2,194 / 16.2 / 445 | 2,182 / 15.8 / 445 | 2,171 / 15.9 / 450 |
| 40 | 2,110 / 15.7 / 423 | 2,110 / 15.7 / 423 | 2,091 / 15.9 / 436 | 1,967 / 16.6 / 415 |
| 60 | 2,052 / 15.9 / 428 | 2,052 / 15.9 / 429 | 1,972 / 16.0 / 433 | 1,839 / 16.6 / 376 |
| 80 | **896 / 0.2 / 240** | **890 / 0.3 / 244** | **1,089 / 4.3 / 260** | 1,722 / 16.6 / 327 |
| 100 | 817 / 0.0 / 230 | 811 / 0.0 / 232 | 846 / 0.2 / 233 | **799 / 0.1 / 236** |
| 120 | 1,107 / 3.0 / 97 | 1,090 / 2.8 / 109 | 767 / 0.0 / 233 | 694 / 0.0 / 195 |
| 140 | 1,059 / 1.7 / 70 | 995 / 1.2 / 61 | 1,102 / 2.7 / 82 | 644 / 0.0 / 166 |
| 160 | 1,019 / 1.2 / 63 | 982 / 1.3 / 41 | 1,034 / 1.6 / 53 | 614 / 0.0 / 146 |
| 180 | 986 / 1.3 / 2 | 926 / 1.2 / 0 | 968 / 1.3 / 19 | 612 / 0.0 / 132 |
| Time of the cutoff | 65–70 h | 65–70 h | 75–80 h | 90–95 h |
| Time the flow returned to the loop | 105–110 h | 110–115 h | 125–130 h | none (by 180 h) |

- **Without overbank flow, outer-bank retreat alone cuts the neck of loop 2** (the original form of
  a neck cutoff): near the root, both limbs of loop 2 are bends whose outer banks face the inside of
  the loop (the neck). When the outer banks, retreating from both sides, meet at the narrowest land
  between the limbs (a little south of the red line in the settings figure, y ≈ 55–75 m), the flow
  passes straight from the lower bend into the downstream limb of loop 2 (the 80 and 100 h panels).
  In all four configurations the flowing cells in the loops fall slowly from 2,265 to 1,638–2,025
  before the cutoff (outer-bank retreat and inner-bank deposition shift the flow out of the initial
  channel), then drop to 869–1,089 at the cutoff, and the discharge round the top of loop 2 falls
  to 0.5 m³/s or less at the output of the cutoff or the next one (0.0–0.3 m³/s after that). Loop 1 is not cut off by 180 h.
- **Next the land between the two loops is cut and the flow returns to loop 2**: the land between
  the two loops is eroded from both sides by the downstream limb of loop 1 and the upstream limb of
  loop 2 (both are the outer banks of the bends round the tops). Once this land is cut, the flow goes
  from loop 1 straight into the upstream limb of loop 2 and down that limb to the shortcut across
  the neck. Part of the flow also goes round the top of loop 2 (1.9–4.0 m³/s after the return, falling to
  1.2–1.3 m³/s at 180 h). Instead, the flow in the lower bend stops: at 180 h 0–19 cells in the
  lower bend are flowing, and the bed of the initial channel of the bend has risen by +0.60 to
  +0.65 m on average. The lower bend becomes the next old channel, a chain of cutoffs (the 140 and
  180 h panels). In the configuration with fines this land is not cut by 180 h (the downstream limb
  of loop 1 widens into the land, and 197 of its 303 cells flow at 180 h, but it does not break
  through to loop 2), and the lower bend keeps flowing (132 cells at 180 h).
- **In the cohesive banks, slump blocks are the only route of retreat**: angle-of-repose
  avalanching 0 m³, slump blocks 9,405 m³. In the non-cohesive control, angle-of-repose
  avalanching (10,286 m³) plays the same role. Adding slump blocks to the 40° repose angle hardly
  produces any blocks, because the avalanching keeps the steps of the bank within
  tan 40°·Δx = 1.68 m (10,408 m³ by avalanching + 3 m³ by slump blocks; the same as with the
  flood). In the three configurations the cutoff falls within 65–80 h; the differences, one or two
  outputs (5–10 h), are within what differences in rounding alone can cause (see the notes). The
  flow returns at 110–115 h with repose 40° + slump blocks and at 125–130 h with cohesive banks +
  slump blocks, against 105–110 h in the control. With repose 40° + slump blocks only 3 m³ moves as
  slump blocks, yet the flowing cells in the loops begin to differ from the control by one to a
  dozen or so cells from 35 h, and the return of the flow shifts by one output: an example of a
  small difference amplified by the positive feedback between bank collapse and flow.
- **Adding fines delays the cutoff by about 15 h, and the flow does not return to loop 2 by
  180 h** (90–95 h and none, against 75–80 h and 125–130 h for cohesive + slump blocks). The
  channel widens a little more slowly: at 20–75 h, before the run without fines is cut off, there
  are 60–100 fewer wet cells outside the initial channel than without fines (1,813 against 1,889 at
  75 h).
- **The old channel begins to fill but is not closed**: at 180 h, 553–626 of the 1,132 cells of the
  initial channel of loop 2 are dry and 180–504 hold standing water, and its bed has risen by
  +0.35 to +0.61 m on average (loop 1: −0.12 to +0.33 m). By 180 h the entrances are not closed
  (80–95 % of the standing-water cells of loop 2 are joined by water to the flowing channel).
- **Fines settle at the margins of the flowing channel, in standing water and at the mouths of the
  old channel rather than inside the old channel** (bottom row of the figure; the figure below):
  the mean thickness of fines Sf is 0.08 m in the initial channel of loop 2 and 0.15 m (at most
  1.41 m) in the flowing loop 1. Little fine sediment reaches the inside of the old channel, where
  the flow has stopped; the thick deposits in loop 2 are at the mouth of its downstream limb (where
  it meets the shortcut across the neck, x = 241–245 m, y = 73–81 m), 0.5–1.7 m (under water), and
  from the entrance to the lower part of its upstream limb (x = 177–185 m, y = 71–109 m), 0.3–0.45 m
  (7 of the 8 cells stand above the water). The thickest, 2.1–2.7 m, is at the margin of the flowing channel where the
  outer bank widened just before the outlet straight (x = 315 m, y = 21–31 m). The fines carried
  along with the bed load add up to 7.5 × 10⁵ m³: in the channel the fines keep moving with the
  bed load.
- The channel widens a lot (2,452–2,719 wet cells outside the initial channel at 180 h; the initial
  channel has 3,904 cells). Banks with a repose angle of 40° and a critical height of 1.8 m retreat
  widely under a constant discharge, so the time of the cutoff depends strongly on the bank
  strength settings (φ, H_c).

![End of the no-flood run with cohesive banks, slump blocks and fines](figs/final_slump_fines.png)

No flood, cohesive + slump blocks + fines at 180 h. From the left: depth, speed, bed change and
thickness of fines Sf. Black = initial banks.

## What this model cannot represent (differences from the real phenomena)

- **The completion of an oxbow lake is not followed**: closing the entrances of the old channel
  completely needs a longer time than the run times of this example (30 h and 180 h of
  landform time) and a repeated supply of fines.
- **The timing of the cutoff depends strongly on the settings of bank strength and flood size**:
  without a flood, the angle of repose φ and the critical height H_c set the speed of outer-bank
  retreat and the time of the cutoff; with a flood, the peak discharge decides whether overbank
  flow crosses the land. The values are schematic, not derived from real bank materials or flow
  regimes.
- **A single flood**: a real neck cutoff often completes as a gully grows over several floods
  (Gay et al. 1998), whereas the flood configurations of this example give a single flood
  (accelerated by morfac).
- The channel is terrain on the grid and the bends are 2 m steps. The items of "What this model
  cannot represent" in meander (equilibrium-type secondary flow, two grain components, etc.)
  apply as well.

## Notes

- **Flow settings**: the parameter files set `f_inflow_edge = 2` (zero advection term on the edges
  into the inflow section, with their speed capped by the energy head; developer.md §68.40).
  `f_opening_dynamic` is written out at its default 3 (a dug channel without a channel mask needs
  2 or more to keep the conveyance of the rows next to the banks; see the
  [meander notes](../../meander/en/README.md#notes)).
- **dt = 0.1 s** keeps the CFL condition in the fast flow over the deep pools (3–4 m) of the sharp
  bends during the flood (the computation stops with 0.2 s).
- **Limit of the bed change per update**: `fluv_dzmax` (0.05 m) fires on 21,226–21,513 edges with
  the flood and on 10–59 edges without it (ledger). Lowering morfac reduces it.
- **Reproducibility**: the same executable gives bit-identical results for any number of threads,
  but a different compiler, optimisation or CPU (this README uses the default build OPT=strict,
  which for gfortran includes -march=native and so uses the instructions of the CPU it is built
  on) changes the rounding,
  which the feedback between bank collapse and flow amplifies; the time of the cutoff can shift
  by one or two outputs (5–10 h). When comparing, look at how and in what order the cutoff
  happens rather than at matching numbers.

## Starting points for sensitivity experiments

- The peak discharge of the flood (`inflow_val`): at 40 m³/s overbank flow cuts shortcuts, at
  25 m³/s there is no cutoff (see the results).
- The bank height (`BANK` in make_init.py): it sets how much flood water crosses the land.
- `repose_phi`, `rf_hc`: bank strength. They decide when the cutoff occurs. For slump blocks to occur in a
  configuration combined with avalanching, choose H_c below tan φ_r·Δx (1.68 m at 40°; see "Combined with
  avalanching" in the [supplement](../../../docs/en/users_guide/sediment.md#rockfall-and-talus-f_rockfall)).
- `sec_rmax`: depth of the pools in the sharp bends.
- `morfac`: acceleration of the landform change. Lowering it makes the per-update limit
  `fluv_dzmax` fire less often.
- **Mixed grain sizes** (`f_bedmix`; for example settings and the exchange-layer thickness see the
  [starting points for sensitivity experiments of meander](../../meander/en/README.md#starting-points-for-sensitivity-experiments)):
  dividing bedload into size classes lets you study, with the output `Dm` (mean grain size of the
  exchange layer), the difference in grain size between the sediment that settles at the entrance
  and exit of the old channel after a cutoff (bed-material load; Constantine et al. 2010) and the bed
  of the new channel. It can be added to the configuration with a flood (param.txt) and to the
  control without a flood (param_noflood.txt). Even with the landform acceleration of this example
  (morfac 10), the default exchange-layer thickness (3 mm) makes the per-class supply limiter fire
  often, and in a trial run of 5 h of landform time the change of the bed differs from the
  single-size run (correlation 0.60). With `bmix_la = 0.05` the limiter fires 1/10 as often and the
  result is close to the single-size run (correlation 0.999). The slump-block configurations
  (param_slump*.txt; bank mode `rf_bank`) cannot be combined with it; the run stops at
  initialization. It has been checked that the runs go through and that the per-class balances
  close, but how the grain sizes in the old channel appear has not been evaluated (within the
  computing time of this example the entrance and exit do not close completely).

## References

- Constantine, J. A., Dunne, T., Piégay, H. and Kondolf, G. M. (2010): Controls on the
  alluviation of oxbow lakes by bed-material load along the Sacramento River, California.
  *Sedimentology*, 57(2), 389–407. doi:10.1111/j.1365-3091.2009.01084.x (checked against the
  abstract)
- Gay, G. R., Gay, H. H., Gay, W. H., Martinson, H. A., Meade, R. H. and Moody, J. A. (1998):
  Evolution of cutoffs across meander necks in Powder River, Montana, USA. *Earth Surf.
  Process. Landforms*, 23(7), 651–662. (checked against the abstract)
- Langbein, W. B. and Leopold, L. B. (1966): River meanders — Theory of minimum variance.
  *U.S. Geol. Surv. Prof. Pap.*, 422-H. doi:10.3133/pp422H (checked against the abstract)
- For the references of the transport formula, the bedload-direction corrections and the slump
  blocks, see [meander](../../meander/en/README.md#references).

## Related documents

- [Bars, meanders, banks and levees](../../../docs/en/users_guide/river_banks.md) (primer: the flow in bends, the collapse of banks, meandering and cutoffs)
- [examples/meander](../../meander/en/README.md) — deformation of a meandering channel by the
  same mechanisms (outer-bank retreat, inner-bank bars, fixation)
- [docs/users_guide/geomorph.md](../../../docs/en/users_guide/geomorph.md)
- docs/meander_plan.md §3.5, developer.md §84.5, §84.17
