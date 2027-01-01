# debris_dam (second half) — overtopping and breach of the natural dam, and the flood downstream

English mirror of examples/debris_dam/breach.md

[日本語](../breach.md) | [entry page of the example](README.md) | First half: [from a rain-triggered slope failure to the formation of the natural dam and its lake](formation.md)

Starting from the state saved by the computation of the [first half](formation.md) (the moment when the lake
approaches the crest), the time is continued and the overtopping, the breach, the flood downstream and the
damage to the houses of the village are computed (`f_state_restore = 2`;
[how the first and second halves are connected](README.md#how-the-first-and-second-halves-are-connected)).
The dam shape is not prescribed: the dam built by the debris flow in the first half is eroded by the overflow
and breached as it is.

This page first looks at the course of the breach and the damage to the village in the base case, checks
the spread of the results with computations whose inflow differs slightly, and compares the conditions that
make a breach rapid (lake volume, inflow, grain size, laws that carry the sediment), setting them against what
is known about real natural dams. Finally it looks at the breach of a dam with a range of grain sizes and at
the coarsening of the remaining dam by the river flow after the breach.

The values are schematic, chosen to make the phenomena easy to see; this is not a reproduction of a
particular disaster.

**Contents**

- [What happens when real natural dams fail](#what-happens-when-real-natural-dams-fail)
- [Mechanisms needed for the reproduction](#mechanisms-needed-for-the-reproduction)
- [Settings](#settings)
- [Results](#results)
- [Conditions for a rapid breach (computation and real natural dams)](#conditions-for-a-rapid-breach-computation-and-real-natural-dams)
- [A graded dam and the coarsening after the breach (coupling with mixed grain sizes)](#a-graded-dam-and-the-coarsening-after-the-breach-coupling-with-mixed-grain-sizes)
- [What this model cannot represent (second half)](#what-this-model-cannot-represent-second-half)
- [Notes](#notes)
- [Starting points for sensitivity experiments](#starting-points-for-sensitivity-experiments)

## What happens when real natural dams fail

- **How they fail**: There are three modes — erosion by overtopping, sliding failure and progressive failure
  (piping) — and almost all cases so far were caused by overtopping (PWRI 2008). Hardly any dam failed before
  the lake was full (Ishikawa et al. 1992). When the blocking material is highly permeable, seepage progresses
  and the dam may fail by sliding or progressive failure (PWRI 2008).
- **The overtopping flow changes along the dam**: Where the overflow starts it is close to clear water, and the
  sediment concentration grows by erosion as it runs down the downstream face. If the face is steeper than
  the slope needed for a debris flow to form and is long enough, a debris flow forms. As erosion proceeds the
  dam flattens, and in the end the whole reach becomes bed-load river-bed variation (Ishikawa et al. 1992).
- **Size of the flood**: Floods from the failure of landslide dams are summarised as smaller than floods from
  constructed dams impounding water with the same potential energy, and larger than floods from the failure of
  ice dams (Schuster & Costa 1986). The peak discharge decreases downstream (in a reconstruction of the
  Takaisoyama natural dam in Tokushima, the peak 42 km downstream was about one third of that 5 km downstream;
  Satofuka et al. 2007, as cited by PWRI 2008).

## Mechanisms needed for the reproduction

The failure, the debris flow and the deposition are represented as in the
[first half](formation.md#mechanisms-needed-for-the-reproduction). The second half adds the following mechanisms (they are
switched on in the first half too; only the mixed grain sizes are limited to the cases with graded sediment).

| Real phenomenon | Representation in ENCflow | Settings |
|---|---|---|
| The overflow erodes the dam and carries the sediment downstream | Erosion law for a saturated deposit, equilibrium concentration on gentle slopes (bedload-like collective flow), bed load, angle-of-repose avalanching of the breach walls | `f_dbimm = 1`, `db_immexp = 2`, `f_fluvial = 1`, `f_repose = 1` |
| The flood sweeps houses away | Destruction of houses by the load (h + (1 + s) hs) V², and their debris | `fn_bldgdebris` (`f_bdcrit = 2`), `fn_gv` |
| After the breach, the river flow coarsens the surface (armouring) | Bed load of mixed grain sizes (size classes × an exchange layer and a substrate), continued without the debris-flow model | `f_bedmix = 1`, `bmix_d`, `bmix_frac0`, `bmix_la` |
| Continuing from the state at the end of the first half | The save of the first half is the initial condition, and the computation goes on from the time of the save | `f_state_restore = 2`, `t0`, `dir_save` |

## Settings

The second half starts from the state that the base case of the first half saved at 200 minutes. A dam 13.4 m high
blocks the river, and the lake has risen to 0.18 m below its crest (the lake volume up to the crest is 490,000 m³). The rain
has stopped, and the 40 m³/s of the main river keep flowing into the lake. The comparisons that change the size of the lake,
the grain size of the sediment or its range start from the final states of first-half runs computed with those conditions.

- **Village**: downstream of x = 2,100 m. A low-water channel 20 m wide and 1.2 m deep (96 m³/s bankfull) and
  a floodplain 150 m wide on the north bank (1 m higher 100 m away from the bank). The houses are 70 buildings
  (one building is 20 m × 10 m, 2 cells) in four rows 25, 55, 85 and 115 m from the bank (building porosity
  0.5; house stock at the default, 0.3 m³/m²). They start to fail at a load (h + (1 + s) hs) V² of 1 m³/s²,
  and the destructible fraction becomes 1 at 4 m³/s² (the guide values for "debris flows and flood flows
  striking a village" in [house destruction and debris](../../../docs/en/users_guide/bldgdebris.md) of the
  users guide).

The figure of the setup and the values of the terrain and of the debris-flow laws are under
[Common settings](README.md#common-settings) on the entry page of the example. The list of cases and how to run them are also
there, under [Cases](README.md#cases) and [How to run](README.md#how-to-run).

## Results

### The course of the breach (base case)

![course of the breach](figs/breach_seq.webp)

Four times around the dam (brown = deposit, blue = water, red = moving sediment).

![time series of the breach](figs/hydro.svg)

(a) Water level just upstream of the dam and the elevation of the dam crest (the highest point of the lowest
points across the valley). (b) Discharge. The dashed vertical line marks the start of overtopping (the time at
which the discharge just below the dam exceeds a quarter of the inflow).

This continues the four stages of the [first half](formation.md#the-chain-base-case).

5. **Overtopping and breach (from 207 min)**: The lake level passes the crest (65.50 m) at about 207 minutes.
   The overflow starts in the single lowest cell (10 m wide) on the side opposite the tributary; the flow
   erodes the downstream face, and that cell becomes the breach. The discharge just below the dam exceeds
   10 m³/s at 215.8 minutes (the start of overtopping). From there the discharge reaches 270 m³/s in 4 minutes
   and 430 m³/s in 6 minutes, and the crest is lowered by 4.7 m in the 6 minutes from 214 to 220 minutes (65.3 →
   60.6 m). The breach widens into the neighbouring cells, and by 222 minutes the three cells on the side
   opposite the tributary (30 m wide) have been cut. The discharge peaks at 483 m³/s (12 times the inflow)
   8 minutes after the start of overtopping (224 min) and then falls with the lake level (247 m³/s after
   20 minutes, 120 m³/s after 30 minutes).
   In the 8 minutes or so after the peak the discharge drops several times by 20–50 % for some tens of seconds.
   The walls and the floor of the breach fail together and are fluidized, 10–15 cells within about 10 seconds
   (2,000–4,000 m³ in bulk volume), and block the breach for a moment (the discharge falls 20–30 seconds after
   the failure; from a check run with output every 10 seconds). By the end of the computation (270 min) the
   lake level has fallen by 7.5 m, and the water released in excess of the inflow amounts to 450,000 m³ (93 %
   of the lake volume up to the crest). At the end a dam 3.9 m high remains.
6. **Flood downstream (from 223 min)**: The front of the flood reaches the village 1.5 km downstream 7 minutes
   after the start of overtopping. The discharge of the river, which had run dry, exceeds 150 m³/s within
   10 seconds and peaks at 460 m³/s ten and a half minutes after the start of overtopping (4.8 times the
   96 m³/s that the low-water channel carries when full). The discharge stays above 1.5 times the normal flow
   for 40 minutes.

![long profile](figs/profile.svg)

Long profile of the main river (solid = bed, dashed = water surface). The dam is eroded from the top, and the
eroded sediment (30,000 m³ from x = 800–1,000 m) deposits from the toe downstream (24,000 m³ at
x = 1,000–1,500 m, up to 3.6 m above the original bed). The face becomes gentler as it extends downstream,
which slows the erosion. The breach forms on the side opposite the tributary, where the crest was low; at the
end of the computation the section across the crest is 55.6 m on the opposite side and 65.0 m on the tributary
side.

### Damage in the village

![village](figs/village.webp)

Maximum flow depth in the village (blue; the maximum during the second half) and damage ratio of the houses
(colour of the squares). From the top: small lake (no basin), base case, large lake (basin 300 m), grain size
10 cm.

In the base case the floodplain is inundated up to 145 m from the bank (maximum depth in the low-water channel
2.3 m). The damage is graded by the distance from the bank.

| Row (distance from the bank) | Maximum flow depth (m) | Maximum load (m³/s²; mean and maximum of 35 cells) | Damage ratio (mean and maximum) |
|---|---|---|---|
| Row 1 (25 m) | 1.0 | 10.3 / 11.7 | 1.00 / 1.00 (destroyed) |
| Row 2 (55 m) | 0.7 | 4.6 / 6.4 | 1.00 / 1.00 (destroyed) |
| Row 3 (85 m) | 0.4 | 1.5 / 2.8 | 0.10 / 0.51 |
| Row 4 (115 m) | 0.2 | 0.2 / 0.6 | 0 |

What decides it is where the load exceeds the 1 m³/s² at which damage starts and the 4 m³/s² at which the
destructible fraction becomes 1. The load on the third row is just above the value at which damage starts,
so the damage of this row is sensitive to the size and the duration of the flood. In the four runs with slightly
different inflows too, the first two rows are destroyed in every run, and the mean damage ratio of the third row
varies between 0.09 and 0.11 ("Spread of the results" below).

### Spread of the results (computations with slightly different inflows)

![spread of the results](figs/spread.svg)

(a), (b) Discharge just below the dam and at the village in the runs whose inflow alone is changed to
39.6–40.4 m³/s from the start of the second half (200 min), aligned at the start of overtopping. (c) Section
across the crest (x = 895 m): just before overtopping (common to the four runs) and 15 minutes after the start
of overtopping.

| Case | Inflow (m³/s) | Start of overtopping (min) | Peak discharge: just below the dam / village (m³/s) | Time from the start of overtopping to the peak (min) | Dam height 50 minutes after the start of overtopping (m) | Mean damage ratio of the houses: row 1 / row 2 / row 3 from the bank |
|---|---|---|---|---|---|---|
| `breach_m1` | 39.6 | 216.0 | 478 / 461 | 8.2 | 4.0 | 1.00 / 1.00 / 0.11 |
| `breach` (base case) | 40 | 215.8 | 483 / 460 | 8.2 | 3.8 | 1.00 / 1.00 / 0.10 |
| `breach_eps` | 40.0001 | 215.8 | 483 / 460 | 8.2 | 4.1 | 1.00 / 1.00 / 0.10 |
| `breach_p1` | 40.4 | 215.7 | 472 / 443 | 8.3 | 3.8 | 1.00 / 1.00 / 0.09 |

- **Up to the peak the results are stable against slight differences**. In the four runs with the inflow
  changed within ±1 %, the peak discharge just below the dam is 472–483 m³/s (a spread of 2 % of the mean),
  the peak at the village 443–461 m³/s (4 %), and the time from the start of overtopping to the peak a little
  over 8 minutes. The times at which the discharge exceeds 100, 200, 300 and 400 m³/s agree within 10 seconds
  (the recording interval) in the four runs ((a)). The overflow starts in the lowest cell of the crest, which
  becomes the breach, in the same way in all four runs.
- **In the 10 minutes after the peak the runs part**. When and where the walls of the breach fail differs from
  run to run, so the drops in the discharge come at different times and with different depths ((a)), and at the
  village the second peak is anywhere between 300 and 410 m³/s ((b)). The difference of the discharge among the
  four runs (maximum minus minimum over the mean; median over the interval) is 30 % at 10–20 minutes after the
  start of overtopping, and the cross-sections of the breach differ by 2–5 m ((c)). After 20 minutes the
  difference shrinks to 10–15 %, and the dam that remains after 50 minutes is 3.8–4.1 m high in all four runs.
  Just before the end of the computation, sediment from a failed wall may collect in the breach and bring the
  discharge below the inflow (only the base case of the four; 34 m³/s).
- **How to read the numbers**: Read the peak discharge and the house damage with this spread (2–4 %) in mind.
  The differences between the conditions compared in the next section (lake volume, inflow, grain size, choice
  of laws) are all larger than this spread. The discharge just after the peak and the shape of the breach
  change by tens of per cent with slight differences. For a real site, too, run a few computations with slightly
  different conditions and check the spread of the results.

## Conditions for a rapid breach (computation and real natural dams)

In the base case the discharge reached 12 times the inflow 8 minutes after overtopping started. Starting from
the same failure, the peak discharge of the breach changes by a factor of 3.2 and the time over which the
discharge rises by a factor of 4.1, depending on the size of the lake, the inflow, the grain size of the dam and
the choice of the laws that carry the sediment. Here the conditions are changed one at a time in the second
half, which continues from the save of the first half (the size of the lake and the grain size are computed
from the first half), and the conditions that appear in the computation are sorted into those that also hold
for real natural dams and those that are artefacts of the model.

### What sets the speed of a breach (water balance of the lake)

The discharge over the dam, Q, is set by the difference between the lake level and the crest elevation (the
overflow depth H). With the lake area A, the inflow Q_in and the rate E at which the crest is lowered, the
water balance of the lake gives

```
dH/dt = E − (Q − Q_in) / A
```

While the crest is lowered faster than the lake level falls, E > (Q − Q_in)/A, the overflow depth grows and
the discharge keeps increasing. When the two balance, the discharge levels off at

```
Q ≈ Q_in + E·A
```

The discharge in excess of the inflow is roughly "the rate at which the crest is lowered × the lake area".
This is merely a rearrangement of the water balance of the lake and does not depend on the sediment model.
The wider the lake and the faster the dam erodes, the more rapid the breach. When the lake is very wide or
the erosion very fast, the dam is cut down to its base before the lake level falls, and the discharge
approaches the upper limit set by the width of the valley and the height of the dam (roughly 3,000 m³/s for
an overflow 40 m wide and 13 m deep).

The rate E is set by the amount of sediment that the water running down the downstream face can carry (unit
discharge × equilibrium concentration) and by whether the river downstream can carry that sediment away.

- **Slope of the face**: The equilibrium concentration of the Takahashi & Nakagawa law rises steeply with
  the slope (with the values of this example, 0.105 at a slope of 0.12 and 0.34 at 0.25). The factor of the
  erosion rate, C∞/(C* − C∞), is 0.21 and 1.28, a sixfold difference. The dam of this example is built by a
  debris flow that deposits, so the slope of its faces is a result, not an input
  (["How the dam forms" in the first half](formation.md#how-the-dam-forms-pore-water-treatment-options-of-the-stability-test-judged-depth-grid-spacing)).
- **A larger discharge erodes faster**: The erosion rate is proportional to the unit discharge, so once the
  dam is cut and the overflow depth grows, it is cut even faster (positive feedback).
- **The eroded sediment deposits at the toe**: When the river downstream is gentle, the sediment it cannot
  carry deposits at the toe, the face becomes gentler, the equilibrium concentration falls and the erosion
  slows (negative feedback).


### Conditions compared in the computation

![discharge of breaches under different conditions](figs/conditions.svg)

Discharge just below the dam (x = 1,100 m), aligned at the start of overtopping. Black is the base case, and
each panel changes one condition (logarithmic vertical axis; the time in parentheses is the start of
overtopping).

![peak discharge and rise time](figs/breach_sum.svg)

(a) Peak discharge (bars; the numbers at the right are the ratios to the inflow) and the value of the Costa
(1988) regression (red diamonds). The horizontal line above the bar of the base case is the spread of the four
runs with slightly different inflows. (b) Time from outflow = inflow to the peak, and the ratio of the peak
discharge to the inflow. The upper left is a more rapid breach.

| Changed condition | Case | Lake volume (10⁴ m³) | Peak discharge: just below the dam / village (m³/s) | Ratio to the inflow | Time from the start of overtopping to the peak (min) | Rise (min) | Largest lake-level fall in 10 minutes (m) | Dam height 50 minutes after the start of overtopping (m) | Mean damage ratio of the houses |
|---|---|---|---|---|---|---|---|---|---|
| Base (basin 150 m, grain 3 cm, inflow 40 m³/s) | `breach` | 49.0 | 483 / 460 | 12.1 | 8.2 | 7.0 | 3.0 | 3.8 | 0.52 |
| Small lake (no basin) | `breach_small` | 19.7 | 307 / 286 | 7.7 | 5.5 | 4.5 | 3.9 | 5.5 | 0.22 |
| Large lake (basin 300 m) | `breach_large` | 84.8 | 713 / 636 | 17.8 | 19.0 | 18.3 | 2.9 | 3.5 | 0.76 |
| Inflow 20 m³/s (from 200 min) | `breach_q20` | 49.0 | 438 / 423 | 21.9 | 11.8 | 9.8 | 2.8 | 4.4 | 0.51 |
| Inflow 80 m³/s (from 200 min) | `breach_q80` | 49.0 | 566 / 470 | 7.1 | 13.5 | 12.5 | 3.7 | 3.1 | 0.56 |
| Grain size 10 cm | `breach_d10cm` | 49.0 | 223 / 215 | 5.6 | 15.5 | 11.0 | 1.2 | 6.9 | 0.20 |
| Graded 1, 5, 40 cm (mean 10 cm) | `breach_mix10` | 49.1 | 229 / 221 | 5.7 | 19.3 | 14.3 | 1.3 | 6.5 | 0.25 |
| The same, erosion limited to the movable classes (`f_dbsel = 2`) | `breach_mix10_sel2` | 49.1 | 246 / 236 | 6.2 | 20.7 | 15.5 | 1.4 | 7.2 | 0.25 |
| Erosion coefficient δe = 0.0001 | `breach_delte` | 49.0 | 402 / 391 | 10.1 | 8.8 | 7.7 | 2.5 | 4.7 | 0.48 |
| No bed load (Takahashi & Nakagawa laws only) | `breach_nofluv` | 49.0 | 407 / 358 | 10.2 | 13.2 | 11.0 | 2.3 | 5.7 | 0.42 |
| No equilibrium concentration for gentle slopes (`f_dbimm = 0`) | `breach_imm0` | 49.0 | 607 / 467 | 15.2 | 11.8 | 10.7 | 4.0 | 3.5 | 0.73 |

The "start of overtopping" is the time at which the discharge just below the dam exceeds a quarter of the
inflow. The "rise" is the time from when the discharge just below the dam exceeds the inflow to the peak. The
discharge drops around the peak each time a wall of the breach fails, so the time of the peak and the rise
shift by some minutes with these drops. The lake volume is the volume of the valley upstream of the dam below
the crest elevation, on the terrain at the end of the first half. The mean damage ratio of the houses is the
value at the end of the computation (4 rows, 140 cells).

- **Lake volume**: With 197,000, 490,000 and 848,000 m³ the peak is 307, 483 and 713 m³/s (7.7, 12.1 and 17.8
  times the inflow). The peak grows roughly as the lake volume to the power 0.6 (0.50 from the small lake to
  the base, 0.71 from the base to the large lake). A small lake falls quickly, and the overflow depth levels off
  before the discharge has grown. The maximum of the large lake comes late, 19 minutes after the start of
  overtopping, because the discharge reaches 640 m³/s after 10 minutes and then stays high for another 10 minutes,
  interrupted by drops caused by the failing walls of the breach.
- **Inflow**: When the inflow is switched to 20 and 80 m³/s before the overtopping (at 200 minutes), the peak
  is 438, 483 and 566 m³/s (for 20, 40 and 80 m³/s), larger for a larger inflow. The discharge also rises
  faster (9.5, 5.5 and 4.0 minutes from the start of overtopping until it exceeds 400 m³/s). The times of the
  maximum do not follow this order because the drops caused by the failing walls of the breach fall around the
  peak; with 80 m³/s the maximum comes after 13.5 minutes, during a period of high discharge. The ratio to
  the inflow becomes smaller: 22, 12 and 7. The lake volume is the same, so the peak grows only as the inflow
  to the power 0.19.
- **Grain size**: With 10 cm the breach is slower. The peak is 223 m³/s (0.46 times that of 3 cm), the discharge needs
  13 minutes from the start of overtopping to exceed 200 m³/s (a little over 3 minutes for 3 cm), and a discharge
  above 180 m³/s then lasts for nearly 20 minutes. The dam remaining 50 minutes after the start of overtopping is
  6.9 m high (3.8 m for 3 cm). The peak of the graded dam of 1, 5 and 40 cm is 229 m³/s, nearly the same as that of
  the single size with the same mean ("A graded dam and the coarsening after the breach" below).
- **Choice of laws**: Without bed load the peak is 407 m³/s (0.84 times the base), and without the equilibrium
  concentration for gentle slopes 607 m³/s (1.26 times). For the same dam, the choice of laws alone changes the
  peak by a factor of 1.5. Even with the erosion coefficient δe reduced to 1/7, the peak is 0.83 times
  ("Artefacts of the model" below).
- **Temporary blocking of the breach**: In some cases, more than 30 minutes after the peak, when the discharge
  has fallen below 100 m³/s, sediment from failing side walls blocks the breach and the discharge drops
  sharply for about 10 minutes (from 79 to 16 m³/s at 279–283 min for 10 cm and from 54 to 13 m³/s at
  288–290 min for δe = 0.0001 in (c), and from 52 to 23 m³/s at 130–135 min for the small lake in (a)).
  The sediment is washed away and the discharge recovers in 10–20 minutes. Whether and when this happens
  changes even with a slight change of the inflow (at 266 and 292 min in a check run for 10 cm with the sixth
  digit of the inflow changed).
- **House damage**: The mean damage ratio of the houses of the village (4 rows, 140 cells) is 0.20–0.25 for
  peaks of 220–310 m³/s, 0.42–0.52 for 400–480 m³/s, and 0.56, 0.73 and 0.76 for 570, 610 and 710 m³/s. The
  rapidity of the breach translates directly into the difference in damage downstream.

### Correspondence with what is known about real natural dams

| Condition | Computation of this example | Reports on real natural dams, experiments and other computations | Correspondence |
|---|---|---|---|
| Lake volume (lake area, dam height) | With lake volumes of 197,000, 490,000 and 848,000 m³ the peak is 307, 483 and 713 m³/s; roughly as the lake volume to the power 0.6 | The peak discharge correlates strongly with the dam height and the river-bed slope (for the same height, a gentler river stores more water) (64 computed cases of Ishikawa et al. 1992). The regression is a power of stored volume × dam height (Costa 1988, as cited by PWRI 2008) | Agrees. The relation follows from the water balance of the lake and does not depend on the model |
| Slope of the downstream face | Not varied (the downstream face of the dam built by the debris flow is 0.12, and the shape is a result). In computations with a dam placed at the start, the peak went from 396 to 1,057 m³/s for faces of 0.12 and 0.25 (developer.md §130.16, in Japanese) | If the face is steeper than the slope needed for a debris flow to form and is long enough, the overflow becomes a debris flow (Ishikawa et al. 1992). In the computations of the same paper (faces 1:2 and 1:4) the peak discharge shows no clear relation with the face slope | Not compared in this example. Both faces of Ishikawa et al. are steeper than the slope at which a debris flow forms (0.20–0.23 when the values of this example are put into the formula of that paper) |
| Grain size | The peak for 10 cm is 0.46 times that for 3 cm, and the discharge needs 13 minutes from the start of overtopping to exceed 200 m³/s (a little over 3 minutes for 3 cm) | In the estimation formulas of Ishikawa et al. (1992), the peak for a mean grain size of 0.25 mm is 1.6 to 2 times that for 2.5 mm. Dams of coarse material remain stable under ordinary inflows (experiments of Shi et al. 2022) | The direction agrees |
| Inflow | With inflows of 20, 40 and 80 m³/s (switched before the overtopping) the peak is 438, 483 and 566 m³/s, the time from the start of overtopping until 400 m³/s is exceeded 9.5, 5.5 and 4.0 minutes, and the ratio to the inflow 22, 12 and 7 | The larger the inflow, the larger the peak and the shorter the time to the peak (experiments of Zhou et al. 2021 and Akazawa et al. 2014). The ratio to the inflow decreases as the inflow grows (the inflow to the power −0.565 in the formula of Tabata et al., as cited by PWRI 2008) | The size of the peak and the speed of the rise agree (the order of the times of the maximum is changed by the drops in the discharge). This example changes the inflow without changing the lake volume, so the peak grows only as the inflow to the power 0.19 |
| Mode of failure | Erosion by overtopping only | Mostly overtopping. Sliding and progressive failure when the material is highly permeable (PWRI 2008). Large slides increase the peak discharge (Takayama et al. 2020) | Modes other than overtopping are not represented |

In summary, the conditions for a rapid breach that also hold for real natural dams are the following three.

1. **A large stored volume** (a high dam, a gentle river, a wide valley upstream). The discharge in excess of
   the inflow is "the rate at which the crest is lowered × the lake area", which is the water balance itself.
2. **A downstream face that is steeper than the slope at which a debris flow forms, and long**. The
   equilibrium concentration rises steeply with the slope ("What sets the speed of a breach" above). A dam
   formed by a failed mass filling the valley as it is tends to have steep faces, while a dam deposited by a
   debris flow that ran into the river is gentler (0.12 for the downstream face in this example). That the face
   slope matters agrees with the description of Ishikawa et al. (1992), but "a dam built by a debris flow is
   gentle and therefore breaches slowly" is what the computation says, and has not been checked against cases.
3. **Dam material that is not coarse, and a large inflow**. Coarse material makes the breach slower and
   smaller. A larger inflow makes the peak larger and the rise faster (the ratio of the peak to the inflow
   decreases). Both are reported from experiments and computations.

### Artefacts of the model

- **Laws that carry sediment in gentle reaches**: without and with bed load (effective-shear ratio 0.6), 407 and
  483 m³/s; without the equilibrium concentration for gentle slopes (`f_dbimm = 0`), 607 m³/s. The transport
  capacity of gentle reaches is in reality set by the range of grain sizes (fine particles are carried in
  suspension). In this single-size model the choice of laws stands in for it.
- **Erosion coefficient**: Changing δe from 0.0007 to 0.0001 (the value Takahashi & Nakagawa applied to
  Horadani) changes the peak from 483 to 402 m³/s (0.83 times) and the time from the start of overtopping to the
  peak from 8.2 to 8.8 minutes. Even with a coefficient of 1/7 the peak changes by less than 20 %: the breach of
  this dam is set mainly by the amount of sediment the flow can carry (equilibrium concentration and bed-load
  discharge), not by the rate coefficient of erosion.
- **Width of the breach and collapse of its walls**: The overflow concentrates in the lowest single cell of the
  crest (10 m wide), which becomes the breach. The breach cannot be narrower than the grid spacing, and the
  collapse of its walls is represented by the approximation that moves the excess over the angle of repose to
  the neighbouring cell and by the cell-by-cell slope-stability test. For the dam of this example the peak
  changes by only 2 % when the inflow is changed slightly ("Spread of the results" above), but the times and the
  depths of the drops in the discharge caused by the failing walls differ from run to run. What fails at one time
  is a set of blocks of 300 m³, given by the depth limit `slide_dmax` (3 m) and the area of a cell (10 m × 10 m),
  so the size of the drops is thought to change also with the grid spacing and `slide_dmax` (not checked). In
  computations with a dam placed at the start, a dam whose lowest point was a notch 10 m wide had its
  breach blocked by the fluidisation of its floor and walls on the 5 m grid, and the peaks scattered over
  1.1–1.4 times that of the 10 m grid (developer.md §28.23 and §130.16, in Japanese). Real natural dams do not
  have uniform crests either, and a breach can be narrow.
- **Grid spacing**: The breach values of this example are those of the 10 m grid. On the 5 m grid the same
  failure does not build the same dam as the base case ("How the dam forms" in the first half), so the chain has
  not been computed through to the breach on the 5 m grid. Because the breach cannot be narrower than the grid
  spacing and the steepness of the steps made by the slope-stability test changes with the grid spacing, the
  course of the breach depends on the grid spacing (with a dam placed at the start, the peak on the 5 m grid was
  0.78 times that on the 10 m grid; developer.md §130.16, in Japanese).
- **Single grain size**: Even with a range of grain sizes, the debris-flow laws keep the representative size,
  and armouring acts only at the bed-load stage ("A graded dam and the coarsening after the breach" below). A
  dam rich in fines would in reality produce a flow of higher concentration (not represented).

### Comparison with empirical formulas

| Case | Lake volume (10⁴ m³) | Computation (m³/s) | Costa (1988) | Tabata et al. | Ishikawa et al. (1992) |
|---|---|---|---|---|---|
| `breach_small` | 19.7 | 307 | 275 | 69 | 66 |
| `breach` (base) | 49.0 | 483 | 406 | 69 | 85 |
| `breach_large` | 84.8 | 713 | 511 | 68 | 98 |
| `breach_q20` | 49.0 | 438 | 406 | 51 | — |
| `breach_q80` | 49.0 | 566 | 406 | 93 | — |
| `breach_d10cm` | 49.0 | 223 | 407 | 69 | 85 |

Costa (1988) is Q = 181 (V h / 10⁶)^0.43 (V is the stored volume in m³ and h the dam height in m); Tabata et al.
is q/q_in = 0.542 [(g h³)^0.5 / (tanθ q_in 1,000)]^0.565 (q and q_in are unit-width discharges in m²/s; both are
computed exactly as written in PWRI 2008, and the unit-width formula is multiplied by the valley-floor width of
40 m); Ishikawa et al. (1992) is the estimation formula for a unit-width inflow of 1.0 m²/s, q = 0.960
(S H / 10⁴)^0.283 (S is the stored volume per unit width; here lake volume ÷ valley-floor width; not used for the
cases with a different inflow).

- The computation is 0.5–1.4 times the Costa regression (1.08–1.40 times for the five runs with a grain size of
  3 cm, 0.55 times for 10 cm). Its dependence on the lake volume (power 0.6) is stronger than the 0.43 of the
  regression, in the same direction.
- The formulas of Tabata et al. and Ishikawa et al. give 1/3 to 1/11 of the computation. The computations of
  Ishikawa et al. deal with trapezoidal dams with crests 100–500 m long and with sand of 0.25–2.5 mm. The
  dependence on the inflow is weaker in the computation (power 0.19) than in the formula of Tabata et al.
  (power 0.435), in the same direction.
- The empirical formulas differ from one another by a factor of 4–8. Every formula is presented as a "rough
  estimate" (PWRI 2008), and no single formula can decide whether a computed peak is reasonable. The
  computation is suited to reading the directions and the ratios of sizes when the conditions change.

## A graded dam and the coarsening after the breach (coupling with mixed grain sizes)

The sediment of real natural dams ranges from fine soil to boulders. The computations so far represent it by a
single grain size. Mixed grain sizes (`f_bedmix`; [mixed grain sizes](../../../docs/en/users_guide/geomorph.md#mixed-grain-sizes-f_bedmix))
can be combined with the debris-flow model: the bed keeps its grading as fractions per size class (an exchange
layer and a substrate), and bed load is carried class by class. The debris flow carries the composition by
class, but the debris-flow laws (equilibrium concentration, rates of erosion and deposition, resistance) keep a
single representative size `db_d50`, and by default the erosion by the debris-flow law and the collapse by the
slope-stability test and the angle of repose do not select sizes
([explanation of debris flows](../../../docs/en/users_guide/massflow.md#coupling-with-mixed-grain-sizes-f_bedmix)).
Here the breach of a dam whose colluvium is split into three size classes with the same mean of 10 cm (1, 5 and
40 cm; fractions 0.50, 0.30 and 0.20; exchange layer 0.4 m thick, the size of the coarsest class; `fill_mix10` of
the first half) is compared with that of the single size of 10 cm (`fill_d10`). The debris flow of the first half
only carries the composition, so the two dams are almost the same in shape, and the surface of the graded dam
keeps the composition of the material
(["Ponding" in the first half](formation.md#ponding-size-of-the-lake-grain-size-of-the-sediment-drain-pipe)).

The computations after the breach (`after_one`, `after_mix`) start from the state saved by the breach runs
(`breach_d10cm`, `breach_mix10`) at 300 minutes (`f_state_restore = 2`) and keep the main-river discharge of
40 m³/s running for 3 hours without the debris-flow model and the slope-stability test (bed load and
angle-of-repose avalanching only; sediment left in the flow is deposited on the bed in place at the restore).

![graded dam](figs/mixed.webp)

(a) Discharge just below the dam (grain sizes of 3 cm and 10 cm, and 1, 5 and 40 cm). (b) Height of the breach
(height of the highest point of the thalweg above the original bed; bed load only beyond the dotted line).
(c) Long profile of the thalweg of the main valley (lowest point at each x). Dashed: end of the breach runs
(300 min); solid: 3 hours later. Grey: bedrock height of the thalweg cells. (d) Mean grain size of the surface
of the deposit under the flow (the grey dotted line is the mean of the material).

| Breach | Peak discharge (m³/s) | Time from the start of overtopping to the peak (min) | Rise (min) | Breach height at 300 min (m) | Lake level at 300 min (m) |
|---|---|---|---|---|---|
| `breach_d10cm` (10 cm) | 223 | 15.5 | 11.0 | 7.4 | 61.52 |
| `breach_mix10` (1, 5, 40 cm) | 229 | 19.3 | 14.3 | 6.2 | 60.85 |
| `breach_mix10_sel2` (the same, `f_dbsel = 2`) | 246 | 20.7 | 15.5 | 6.7 | 61.02 |

| 3 hours after the breach (300–480 min) | Breach height (m) | Lake level (m) | Loss of the deposit on the dam site (x = 800–1,100 m) (%) | Mean grain size of the surface of the deposit under the flow on the dam site (cm) |
|---|---|---|---|---|
| `after_one` (10 cm, bed load only) | 7.40 → 6.14 | 61.52 → 60.29 | 0.5 | 10 (uniform) |
| `after_mix` (1, 5, 40 cm, bed load only) | 6.23 → 6.11 | 60.85 → 60.34 | 1.1 | 11.4 → 14.2 (max 29) |

- **The grading hardly changes the breach discharge.** The peak of the dam of 1, 5 and 40 cm is 229 m³/s, 1.03
  times that of the single size with the same mean (223 m³/s). In check runs with the sixth digit of the inflow
  changed (not among the cases of the example) the peaks are 230 and 223 m³/s. In both dams the discharge stays above
  90 % of the peak for a little over 10 minutes, so the difference of 4 minutes in the time of the maximum means
  little. The sediment eroded from the dam (x = 800–1,000 m) up to 260 minutes is also nearly the same, 15,000 and
  16,000 m³. What differs is where the bed load goes: 4 times as much sediment leaves the domain as bed load from the
  graded dam (274 and 67 m³), because its fine classes (1 and 5 cm) are carried far. The grain-size input that
  matters for the breach discharge is mainly the representative size `db_d50`.
- **After the breach the outcome depends on whether the coarsest class moves.** In the dam of 1, 5 and 40 cm the
  finer classes are carried away first, and the fraction of the 40 cm class on the surface of the thalweg at the
  breach and just below it grows from 0.2–0.4 to 0.3–0.6 in 30 minutes (surface mean size 14–24 cm). The breach is
  lowered by 0.1 m in 30 minutes and hardly any further (6.13 m at 330 min and 6.11 m at 480 min). The breach of the
  single size of 10 cm is still falling after 3 hours (6.6 m at 340–370 min and 6.1 m at 480 min, 0.3 m in the last
  hour). Its height at 300 min, 7.4 m, is large because sediment from a failure of the side walls blocked the
  breach at about 279 min (the height went from 6.6 to 8.6 m and the discharge from 79 to 16 m³/s); the lowering in
  the first 40 minutes is this sediment being washed away. After 3 hours the breach height and the lake level are
  nearly the same for the two dams, but the graded dam has come to rest while the single size is still being
  lowered. The loss of the deposit on the dam site is larger for the graded dam (1.1 % and 0.5 %): its fine classes
  are washed downstream.
-
  **The selector that limits the erosion to the movable classes (`f_dbsel = 2`) delays the breach of this dam by less than 3 minutes.**
  The selector lets the debris-flow law erode only the classes whose size is at most the flow depth where the
  slope of the flow surface exceeds `db_seltan` (default 0.03), and only the classes above the critical shear
  stress elsewhere (Takahashi et al. 2000, 2001;
  [explanation of debris flows](../../../docs/en/users_guide/massflow.md#coupling-with-mixed-grain-sizes-f_bedmix)).
  In this dam the overflow concentrates in one cell of the crest (10 m wide), and around the start of
  overtopping (223 min) the flow depth on the crest reaches the coarsest size, 40 cm (0.36 m at 222 min and
  0.51 m at 224 min), so the start of the breach (the time at which the discharge exceeds 60 m³/s) is delayed
  by only 2.7 minutes, and the peak, 246 m³/s, is 1.07 times that without the selection. After the breach,
  even with the debris-flow laws kept on, the breach stays about 6.5 m high from 310 to 360 minutes and the
  surface coarsens (mean 11.6 cm on the dam site, max 29 cm). For a dam with a flat crest over which the
  overflow spreads thinly, an overflow shallower than 40 cm cannot move the coarse class, the breach is much
  delayed, and the result is sensitive to the form of the test (`f_dbsel` 1 or 2, `db_seltan`) (computations
  with a dam placed at the start; developer.md §144, in Japanese). Whether the selector delays a breach is
  decided by comparing the overflow depth with the size of the coarsest class.
- **Where the sediment goes**: In the breach run, the fractions by class of the bed load that left through the
  downstream end are 0.63, 0.36 and 0.01 (material 0.50, 0.30 and 0.20), biased towards the fine side. The 40 cm
  class hardly leaves the domain as bed load (its fraction in what left as debris flow is 0.04).
- **Not represented**: Sorting within the flow (the gathering of large boulders at the front of a debris flow)
  and the rise of the flow concentration by fine particles held in suspension are not part of this coupling. By
  default the effect of coarse particles staying behind and limiting the erosion by the debris-flow law is not
  included (it can be included with the selector `f_dbsel`). The thickness of the exchange layer `bmix_la`
  decides how much erosion is needed before the surface coarsens; set it from the measured grading and the
  thickness of the gravel layer on the surface. The change of the bed after the breach is computed by restoring
  into a configuration without the debris-flow model (there is no mechanism that stops the laws automatically
  when the flow is no longer a debris flow).

## What this model cannot represent (second half)

- **Range of grain sizes**: The debris-flow laws (equilibrium concentration, rates of erosion and deposition,
  resistance) keep a single representative size `db_d50`. Combined with mixed grain sizes (`f_bedmix`;
  [mixed grain sizes](../../../docs/en/users_guide/geomorph.md#mixed-grain-sizes-f_bedmix)), the range of grain
  sizes of bed load, armouring and the composition of where the sediment goes can be handled, but the rise of the
  flow concentration by fine particles in suspension and sorting within the flow are not represented
  ([explanation of debris flows](../../../docs/en/users_guide/massflow.md#coupling-with-mixed-grain-sizes-f_bedmix)).
- **Sediment transport in gentle reaches**: The Takahashi & Nakagawa law (bedload-like collective flow) and a
  bed-load formula are added together. There is no formula that joins the two regimes, and the reach with slopes of
  0.03–0.14 is partly counted twice. The choice of laws changes the peak discharge by a factor of 1.5
  ("Conditions compared in the computation" above).
- **Failure modes other than overtopping**: Progressive failure (piping) by seepage through the dam is not
  represented. Sliding failure is only the cell-by-cell test of the infinite-slope safety factor (deep slips such
  as circular slips are not represented). Seepage is the lateral flow in the soil layer (hydraulic conductivity
  100 mm/h) and does not pass through the dam within the computed time. The failure of a highly permeable dam by
  seepage is outside the scope of this example.
- **Shape of the breach**: The breach cannot be narrower than the grid spacing. The collapse of its walls is the
  approximation that moves the excess over the angle of repose (35°) to the neighbouring cell. Mobilization by
  the slope-stability test is the approximation that moves the soil layer of a cell to the flowing material in
  place, down to `slide_dmax` from the top, and the steepness of the steps it leaves changes with the grid
  spacing ("Artefacts of the model" above).
- **Change of the properties of the deposit**: Consolidation of the deposit and the dissipation of excess pore
  pressure are not represented. The dam built by the debris flow is overtopped as a saturated soil layer of
  porosity 0.4.
- **A mechanism that stops the debris-flow laws**: There is no mechanism that stops the debris-flow laws
  automatically when the flow is no longer a debris flow (by concentration or slope). The change of the bed after
  the breach is computed by switching the configuration through save and restore ("A graded dam and the coarsening
  after the breach" above).

The limits of the formation and the ponding (how the failure is represented, rain and catchment, time scale,
countermeasures) are in the [limits of the first half](formation.md#what-this-model-cannot-represent-first-half).

## Notes

- **Reproducibility of the numbers**: Changing only the sixth digit of the inflow changes the discharge just after
  the peak and the shape of the breach by tens of per cent. The peak discharge changes by no more than 2 % even
  when the inflow is changed by ±1 % ("Spread of the results" above). Different
  computers or compilers introduce rounding differences, so even with the same settings the results may differ
  from the values of this page within this spread.
- **Recomputing only the second half with other settings**: The save of the first half (`save_<case>/`) stays
  until the first half is computed again. To change only the settings of the second half (inflow, choice of laws,
  coefficients), copy `param_breach.txt` or another file, change `dir_result` and the lines you want, and run
  `./encflow`; the first half need not be computed again. When the run saves its own state, set `dir_save` to a
  copy of the source save (the source save is overwritten otherwise).
- **The values are schematic**: The terrain, soil layer, rain and discharge were chosen so that the whole chain
  fits in a short computation. For a real site, decide the grain size, the erosion coefficient and the laws that
  carry the sediment in gentle reaches against records and empirical formulas.

## Starting points for sensitivity experiments

- **Inflow**: `rep={"Qin": …}` of the second-half cases in `make_init.py` (switched at the time of the save,
  before the overtopping).
- **Spread of the results**: change the inflow of a second-half case slightly (written as `breach_m1` and the
  others are). The first half does not change, so computing the second half alone is enough.
- **Erodibility of the dam**: `db_d50`, `db_delte`, `fluv_taufac`, `f_dbimm`, `f_fluvial` (can be changed in the
  second half). To let the grain size change the formation of the dam as well, compute from the first half (the
  pair `fill_d10` and `breach_d10cm`).
- **Village**: the damage thresholds of the houses `bd_fcrit` and `bd_fcrit2` can be changed in the second half.
  The width `WC` and depth `HFP` of the low-water channel and the cross slope of the floodplain `SFP` are terrain,
  so compute again from the first half.
- **Range of grain sizes**: `MIX10` in `make_init.py` (sizes and fractions of the classes, thickness of the
  exchange layer) and the length of the runs after the breach, `T_AFTER`. Moving the coarsest class across the
  boundary between sizes that the flow after the breach moves and does not move shows where the breach starts to
  be kept.
- **Selector that limits the erosion to the movable classes**: `f_dbsel` (1, 2) and the slope of the flow
  surface that separates the flow types, `db_seltan`. Whether the coarsest class is larger or smaller than the
  overflow depth changes how much the breach is delayed.

## References

English titles of works published in Japanese are translations made for this page, not the published
English titles.

- Akazawa, F., Ikeda, A., Satofuka, Y. (2014): Study on the fluctuation of the outflow discharge caused by
  the overtopping breach of a natural dam. Journal of JSCE, Ser. B1 (Hydraulic Engineering), 70(4),
  I_1027–I_1032 (in Japanese).
- Ishikawa, Y., Irasawa, M., Kuang, S. (1992): Prediction of the flood caused by the breach of a natural dam
  and countermeasures. Shin-Sabo (Journal of the Japan Society of Erosion Control Engineering), 45(1), 14–23
  (in Japanese).
- PWRI (Public Works Research Institute) (2008): Manual for monitoring natural dams (draft). Technical Note
  of PWRI No. 4121 (in Japanese). (The regression of Costa 1988, the formula of Tabata et al. and the
  computations of Satofuka et al. 2007 are as cited in this note.)
- Schuster, R. L., Costa, J. E. (1986): A perspective on landslide dams. In: Landslide Dams: Processes, Risk,
  and Mitigation, American Society of Civil Engineers, 1–20. (From the abstract.)
- Shi, Z., Zhang, G., Peng, M., Zhang, Q., Zhou, Y., Zhou, M. (2022): Experimental investigation on the
  breaching process of landslide dams with differing materials under different inflow conditions. Materials,
  15(6), 2029.
- Takahashi, T., Inoue, M., Nakagawa, H., Satofuka, Y. (2000): Prediction of sediment runoff from a mountain
  watershed. Annual Journal of Hydraulic Engineering, JSCE, 44, 717–722 (in Japanese; the title is the
  published English title). doi:10.2208/prohe.44.717
- Takahashi, T., Nakagawa, H. (1991): Prediction of stony debris flow induced by severe rainfall. Shin-Sabo,
  44(3), 12–19 (in Japanese).
- Takahashi, T., Nakagawa, H., Satofuka, Y., Kawaike, K. (2001): Flood and sediment disasters triggered by
  1999 rainfall in Venezuela; A river restoration plan for an alluvial fan. Journal of Natural Disaster
  Science, 23(2), 65–82.
- Takayama, S., Fujimoto, M., Satofuka, Y. (2020): Study on the breach process of natural dams by progressive
  failure. Journal of the Japan Society of Erosion Control Engineering, 72(5) (in Japanese). (From the
  abstract.)
- Zhou, M., Shi, Z., Zhou, G. G. D., Cui, K. F. E., Peng, M. (2021): Experimental investigation of the
  outburst discharge of landslide dam overtopping failure. Frontiers in Earth Science, 9, 766524.
- Not checked in the original (as cited in the references above): the regression of Costa, J. E. (1988);
  the formula in Tabata, S., Mizuyama, T., Inoue, K. (2002), Natural Dams and Disasters (Kokon Shoin, in
  Japanese); the computations for Takaisoyama and the Imo River by Satofuka, Y. et al. (2007, Journal of the
  Japan Society of Erosion Control Engineering, 59(6)); the experiments of Jiang et al. (2018) (cited by
  Shi et al. 2022).
