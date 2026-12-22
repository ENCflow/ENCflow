# reservoir_sediment (part 2) — flushing the reservoir by opening the gate

English mirror of examples/reservoir_sediment/flushing.md

[日本語](../flushing.md) · Part 1: [sedimentation (README.md)](README.md)

From the reservoir after 20 years in part 1 ([README.md](README.md)), the flushing gate of the dam is opened, the water
level drawn down, and the flood flow carries the deposits downstream (drawdown flushing). The runs continue from the
saved state of part 1 (`f_state_restore = 2`). How the gate is opened (full and partial drawdown) and the size of the
flood are compared, side by side with a control that passes the same flood with the gate closed. The width of the
channel that flushing cuts is compared with an empirical formula, and the same flushing is computed in a valley with a
wide reservoir. Finally, an operation that flushes for one day at the start of each year's floods from year 2 is
continued until year 5, and the capacity is compared with that without flushing.

The values are schematic, chosen to make the phenomena easy to see; this is not a reproduction of any particular dam.

**Contents**

- [What happens in real flushing](#what-happens-in-real-flushing)
- [Mechanisms needed](#mechanisms-needed)
- [Cases](#cases)
- [A single flush of the reservoir after 20 years](#a-single-flush-of-the-reservoir-after-20-years)
- [Width of the channel cut by flushing](#width-of-the-channel-cut-by-flushing)
- [Capacity kept by flushing every year](#capacity-kept-by-flushing-every-year)
- [What it cannot do, and the limits of accuracy (flushing)](#what-it-cannot-do-and-the-limits-of-accuracy-flushing)
- [How to run](#how-to-run)

## What happens in real flushing

- **Drawdown flushing**: a low-level gate of the dam is opened to draw the water level down, and the reservoir, turned
  back into a river, erodes its deposits and carries them downstream. It recovers lost storage without mechanical means
  such as dredging, but needs a large volume of water, long periods of drawdown and large low-level outlets in the dam
  (Atkinson 1996). In Japan, Dashidaira Dam on the Kurobe River has flushed since 1991, and since 2001 together with
  Unazuki Dam downstream. The coordinated flushing of 2001 removed 0.59 million m³, with 39 hours of release at
  Dashidaira (Suetsugu 2022).
- **Width of the flushing channel**: the channel that flushing cuts into the deposits forms by itself, and its width
  correlates well with the flushing discharge alone, with little dependence on slope or sediment properties. A fit to
  data from reservoirs in China and elsewhere gives W = 12.8 Q^0.5 (W: channel width in m, Q: flushing discharge in
  m³/s) (Atkinson 1996).
- **Capacity that can be kept**: the cross-section of a reservoir flushed for a long time is taken to consist of flat
  deposits at the operating level and a trapezoidal channel scoured down to the original river bed (bottom width from
  the formula above). The ratio of the capacity computed from this section (the sustainable capacity) to the original
  capacity (LTCR) above 0.5 is suggested as the level at which flushing is feasible in terms of capacity (Atkinson
  1996).
- **Reservoirs suited to flushing**: narrow valleys with steep sides, a steep longitudinal slope, floods large enough to
  move the sediment, and low-level gates large enough to pass them. A small ratio of capacity to mean annual runoff
  (CAP/MAR below 1/50, or not exceeding 4 %) and a ratio of capacity to mean annual sediment inflow (CAP/MAS) below 30
  are given as guides. If the drawdown is not deep enough, the sediment of the delta only moves to the deeper part of
  the reservoir and deposits there instead of passing the dam (summary by Lai et al. 2021). For the reservoir of this
  example, CAP/MAS = 7.5 million / 0.43 million = 17 is below the guide of 30, and CAP/MAR is 4.3 % even counting only
  the flood inflow (200 m³/s × 10 days = 0.17 billion m³), close to the 4 % guide (it becomes smaller if the normal flow
  is added).

## Mechanisms needed

On top of the mechanisms of part 1 ([README.md](README.md)):

| Real phenomenon | How ENCflow represents it | Settings |
|---|---|---|
| Opening the gate to draw the reservoir down | The ground of the gate cells in the dam is lowered along a time table (prescribed bed motion), and raised back when the gate closes | `fn_bedmotion` (`fn_bmlist`, `bm_tscale = 3600`) |
| Flushing starts from the reservoir after 20 years | The saved state at the end of part 1 is the initial condition on a new time axis | `f_state_restore = 2`, `dir_save` |
| Flushing is a real-time event | No morphological acceleration | `morfac = 1` |
| Yearly sedimentation and flushing in turn | Of the 240 hours of floods in a year, the 38 hours of flushing are solved in real time (`morfac = 1`) and the rest with `morfac = 100`, chained by save and restore | `f_state_save = 1`, `f_state_restore = 2` |

## Cases

| Case | Content | Duration |
|---|---|---|
| `flush` | Full drawdown: the gate is lowered to the sill at 100 m (the original bed) in 0-12 h, kept open until 40 h, and closed in 40-46 h. Flood of 200 m³/s | 48 h |
| `partial` | Partial drawdown: to a sill of 115 m (the water level falls to about 117 m) | 48 h |
| `noflush` | The gate stays closed while the same flood passes (control) | 48 h |
| `q50` | Full drawdown with a flood of 50 m³/s (the sediment inflow scaled down with the discharge) | 48 h |
| `wide` | 20 years of sedimentation in a wide reservoir with a 420 m valley floor (capacity 19.3 million m³; same inflow as the base case of part 1) | 20 yr |
| `wideflush` | Full-drawdown flushing of the `wide` reservoir after 20 years | 48 h |
| `a1s`-`a5s` | Yearly flushing: no flushing in year 1 (`a1s`). From year 2, the first 38 hours of the floods are a flushing event (`a<n>f`: opened in 0-6 h, kept open until 24 h, closed in 24-30 h, computed until 38 h to refill the reservoir), followed by the remaining 202 hours of floods (`a<n>s`, morphological factor 100). Each year has the same 240 hours of floods as the base case | 5 yr |

## A single flush of the reservoir after 20 years

![Time series of flushing](figs/flush_series.png)

From the top: water level just upstream of the dam, discharge just below the dam, change of the deposit upstream of the
dam (difference from the start of flushing). The dotted vertical lines mark 12 h (gate fully open) and 40 h and 46 h
(gate starts and finishes closing).

| Case | Water level just upstream of the dam | Peak release | Change of deposit in 40 h (bulk) | Change of capacity in 40 h | Deposit below the dam (48 h) |
|---|---|---|---|---|---|
| Full drawdown (sill 100 m) | 131.9 → 101.7 m | 360 m³/s | −0.58 million m³ | +0.36 million m³ | 610 m³ |
| Partial drawdown (sill 115 m) | 131.9 → 117.3 m | 300 m³/s | −0.11 million m³ | −0.064 million m³ | 0.2 m³ |
| Gate closed | 131.9 → 131.8 m | 204 m³/s | +0.049 million m³ | −0.034 million m³ | 25 m³ |
| Full drawdown, flood of 50 m³/s | 131.9 → 105.3 m | 204 m³/s | −0.22 million m³ | +0.14 million m³ | 12,400 m³ |
| Wide reservoir (420 m floor), full drawdown | 132.0 → 101.8 m | 901 m³/s | −0.51 million m³ | +0.34 million m³ | 1,600 m³ |

Water levels are the initial and the lowest. Deposits are upstream of the dam (reservoir and river upstream). The peak
release excludes the first 0.5 hours after the restart. The figure above shows the four cases other than the wide
reservoir.

- **Full drawdown flushes 0.58 million m³ of the 20 years of deposits**: when the gate is lowered to its sill over 12
  hours, the water level just upstream of the dam falls from 131.9 m to 101.7 m and the reservoir turns back into a
  river. While the level falls, the stored water leaves the reservoir, so the discharge below the dam exceeds the
  flood's 200 m³/s and peaks at 360 m³/s after 4.8 hours (the first of the yearly flushes, at the start of year 2, opens
  the gate in 6 hours and empties a reservoir still holding much water quickly, giving 927 m³/s: the stored volume and
  how fast the gate opens set the peak downstream). By 40 hours the deposit upstream of the dam has decreased by 0.58
  million m³ and 0.36 million m³ of capacity has been recovered (part of it settles again while the gate is closed and
  the reservoir refills: 0.32 million m³ at 48 hours). This is the same order as the coordinated flushing of Dashidaira
  Dam on the Kurobe River in 2001 (0.59 million m³ in 39 hours). The sediment (bulk) per volume of water used (32.2
  million m³ in 40 hours) is 0.018.
- **Silt first, gravel later**: of the 0.58 million m³ removed, 0.51 million m³ (89 %) was silt deposited near the dam.
  As the level falls, the gravel of the delta is pushed downstream from the front and starts to pass the dam at about 19
  hours; by then 86 % of the decrease of silt had taken place. By 40 hours, when the gate starts to close, 0.11 million
  m³ of gravel (including the 0.048 million m³ that flowed in during the flushing) had passed the dam. The release of
  gravel from 19 to 40 hours is 0.12 million m³ a day, 90 % of what 200 m³/s can carry in a channel with the original
  bed slope (0.14 million m³ a day by normal flow and MPM): the release of gravel is capped by the transport capacity of
  the flow.
- **Partial drawdown even reduces the capacity**: with the sill at 115 m, the water level falls only to 117.3 m, only
  the delta front and about 1 km downstream of it are cut, and the eroded gravel moves into the deeper part of the
  reservoir (the silt decreased by 0.16 million m³, but no gravel passed the dam and the gravel increased by the 0.048
  million m³ of inflow). The capacity decreased by 0.064 million m³ in 40 hours, more than with the gate closed (0.034
  million m³), as in the caution that with too little drawdown the delta sediment only moves into the deeper part of the
  reservoir (Lai et al. 2021).
- **Gate closed**: the same flood passes over the spillway, and the deposit increases by 0.049 million m³ in 40 hours
  (capacity −0.034 million m³).
- **Full drawdown in a small flood (50 m³/s)**: 0.22 million m³ (of which 0.19 million m³ silt) is flushed and
  0.14 million m³ of capacity recovered. With the small discharge, 0.012 million m³ of the 0.033 million m³ of gravel
  that passed the dam deposits in the 1 km of channel below the dam (600 m³ with full drawdown at 200 m³/s),
  one of the downstream effects of flushing that raise the river bed.

![Profiles before and after flushing](figs/flush_profile.png)

Longitudinal profile of the lowest elevation across the valley floor (the bottom of the channel cut by flushing).

## Width of the channel cut by flushing

![Channel](figs/flush_plan.png)

Left: bed change in 40 hours (red: erosion, blue: deposition). Right: the cross-section with the largest eroded area
(dashed line) and the channel width of Atkinson (1996), 12.8 Q^0.5 (orange line).

- **The channel is narrower than the empirical formula**: the width of the channel cut by full-drawdown flushing (the
  median, over the cross-sections where the lowest elevation across the valley floor fell by 1 m or more, of the width
  lowered by 0.5 m or more) was 80 m (20-180 m; channel length 2.2 km) in the reservoir with a 140 m valley floor, and
  120 m (20-260 m; 2.0 km) in the wide reservoir with a 420 m floor. The formula of Atkinson (1996), W = 12.8 Q^0.5,
  gives 181 m for 200 m³/s; the computed channels are 0.44 and 0.66 times that. With a flood of 50 m³/s the width is
  40 m (0.44 times the 91 m of the formula): the smaller the discharge, the narrower the channel, as in the formula.
- **In the wide reservoir the deposits outside the channel remain**: the channel in the wide reservoir is about 30 % of
  the valley floor; it crossed the delta front diagonally, and the cross-section also shows a narrow trench along the
  valley wall (bottom row). The delta deposits outside the channel remain. In 40 hours the deposit decreased by 0.51
  million m³ and 0.34 million m³ of capacity was recovered (0.58 and 0.36 million m³ in the narrow reservoir). Almost
  all of the decrease was silt below the delta (0.51 million m³, the same as in the narrow reservoir): in the wide
  reservoir the 2.5 m of silt on the floor was thinly eroded over a wide area (0.65 m on average over the floor below
  the delta; in the narrow reservoir 4.0 m of 6.0 m). The delta shoulder is 1.9 km from the dam, and less gravel
  passed the dam (0.041 million m³) than flowed in during the flushing (0.048 million m³), so the gravel in the reservoir
  even increased (the amount that passed is about the same as the inflow, and whether the gravel increases or decreases
  changes with details of the computation; see
  "[What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy-flushing)" below). Of
  the capacity lost in 20 years, 7.9 % was recovered in the narrow reservoir and 7.5 % in the wide one. Holding more
  water, the wide reservoir released a peak of 901 m³/s while being drawn down, 2.5 times that of the narrow reservoir
  (360 m³/s).
- **Why narrower than the formula**: the formula is a fit to channels in drawn-down reservoirs whose banks collapsed and
  widened. The side slopes of real flushing channels vary from nearly vertical in consolidated deposits to as low as 2.5
  % in poorly consolidated ones (Atkinson 1996). The banks in this computation collapse only when they exceed the angle
  of repose (30°), so the channels are narrow and deep. In the reservoir with a 140 m valley floor, the floor itself is
  also narrower than the width of the formula. The comparison of widths is a rough guide that includes these limits.

## Capacity kept by flushing every year

![Yearly flushing](figs/annual.png)

An operation that flushes for one day (18 hours at full drawdown) at the start of each year's floods was continued from
year 2 to year 5 (`a1s`-`a5s`; 4 flushes). Each year has the same 240 hours of floods as the base case without flushing,
including the 38 hours of flushing, and the state at the end of each year is compared with the same year of the base
case.

- **Volume removed by one flush**: from the second flush on, the deposit upstream of the dam decreased by a net of about
  0.09 million m³ in the 38 hours of flushing (0.016 million m³ in the first, when the delta was still far from the dam;
  without flushing about 0.06 million m³ deposits in the same 38 hours). From the second flush on, about 0.08 million m³
  of gravel passed the dam per flush (including the 0.046 million m³ that flowed in during the flushing), close to what
  200 m³/s can carry in a channel with the original bed slope in the 18 hours at full drawdown (about 0.10 million m³ by
  normal flow and MPM).
- **The capacity first decreases, and exceeds that without flushing from year 4**: compared with no flushing, the
  capacity at the end of each year was −0.063 million m³ in year 2, −0.032 million m³ in year 3, +0.034 million m³ in
  year 4 and +0.070 million m³ in year 5. Each flush erodes the deposits above the normal water level, on the delta top
  and in the river upstream of the reservoir (sediment that takes no storage), and part of it does not pass the dam but
  moves into the deep part of the reservoir, so over the 38 hours of each flush the capacity decreases by 0.02-0.10
  million m³. The caution about too little drawdown (Lai et al. 2021) applies even at full drawdown while the delta is
  far from the dam. On the other hand, the gravel of the year's floods first deposits on the delta top lowered by the
  flushing, and less of it advances into the deep part of the reservoir, so from year 3 the capacity lost in the rest of
  the year's floods is 70-80 % of that without flushing. This difference accumulates, and the capacity exceeds that
  without flushing from year 4.
- **Deposits and the river bed upstream**: after 5 years 1.29 million m³ has deposited, 0.47 million m³ less than
  without flushing (1.76 million m³), mostly the difference in the deposit above the normal water level (0.29 against
  0.69 million m³). The deposit in the river upstream of the reservoir is 0.09 million m³ (0.22 million m³ without
  flushing), and the bed 500 m upstream of the reservoir end does not rise (without flushing it rises by 0.73 m in 5
  years). In terms of flood levels upstream the effect is clear.
- **To keep the capacity**: in 5 years the loss from the original capacity is 1.00 million m³, about 7 % less than
  without flushing (1.07 million m³), but it continues. The volume removed by one flush (0.09 million m³) is 0.3 times
  what deposits in the rest of the year's floods (0.32 million m³) (Atkinson's sediment balance ratio SBR ≈ 0.3); to
  stop the loss, the volume per flush has to be more than three times larger (longer full drawdown, flushing in larger
  floods). In the view of Atkinson (1996), this narrow reservoir, whose flushing width (181 m) exceeds the valley floor
  (140 m), can keep a capacity close to the original if flushing is continued long enough (a long-term capacity ratio
  LTCR near 1), but that presupposes SBR > 1.

## What it cannot do, and the limits of accuracy (flushing)

- **The gate is a notch in the terrain**: the release is solved not by a gate discharge formula but as shallow-water
  flow over the terrain of the notch. How fast the gate opens (fully open in 12 hours or 6 hours here) sets how the
  water level falls and the peak release; the constraints of real operation (limits on the rate of drawdown and on the
  discharge downstream) are not included.
- **Release of fine sediment**: silt is one suspended size; erosion of consolidated or cemented mud in lumps and the
  behaviour of the highly concentrated flow during flushing (close to a mud flow) are not represented. The turbidity
  downstream is only indicative.
- **Collapse of the banks**: the banks of the channel collapse only when they exceed the angle of repose (30°). In real
  reservoirs the side slopes of flushing channels vary from nearly vertical in consolidated deposits to as low as 2.5 %
  in poorly consolidated ones, and sand deposits stand in near-vertical walls when drawn down and collapse when
  submerged again (Atkinson 1996). The channel width and the capacity recovered by flushing come out on the small side
  for this reason (see "Width of the channel cut by flushing" above).
- **The gravel budget and the deposit below the dam are sensitive to details of the computation**: how much gravel
  passes the dam and how much deposits below it change with details such as how the ledger of fines in the bed treats
  deposits thinner than the exchange layer. In computations with the same terrain and inflow that change only this
  treatment, the gravel that passed the dam in full-open flushing becomes 0.14 instead of 0.11 million m³, the deposit
  below the dam 11,100 instead of 610 m³, and the gravel that passed the dam of the wide reservoir 0.062 instead of 0.041
  million m³ (the gravel in the reservoir then decreases by 0.014 million m³ instead of increasing) (developer.md
  §84.24, in Japanese). Read the deposit below the dam in the table and the increase of gravel in the wide reservoir
  with this range in mind.
- **The chain of yearly flushing covers only 5 years (4 flushes)**: it does not reach the capacity that can be kept in
  the long run (the sustainable capacity).

## How to run

```bash
cd examples/reservoir_sediment
make            # inputs and settings (same as part 1)
make flush      # compute the cases of part 2 (also computes the base case of part 1 they start from; make -j4 flush runs 4 at a time)
make figs       # draw the figures
```

The cases of part 2 start from the saved state `save_base/` of the base case of part 1 (the wide reservoir from the
saved state of `wide`, the yearly flushing from `a1s` in turn). A case that continues and saves again first copies
`save_<source>/` to `save_<case>/` so as not to overwrite the source (Makefile). On one thread, each 48-hour flushing
case takes about 45 minutes, the two cases of the wide reservoir about 3 hours together, and the chain of yearly
flushing about 2.5 hours (a guide from the computer this example was made on).

## References

- Suetsugu, T. (2022): Current state and future issues of dam sedimentation, Suiri Kagaku (Water Science), No. 388,
  pp. 23–56 (in Japanese).
- Atkinson, E. (1996): The feasibility of flushing sediment from reservoirs. Report OD 137, HR Wallingford, UK.
- Lai, Y. G., Huang, J. V. and Greimann, B. P. (2021): Best practices of numerically simulating hydraulic flushing –
  progress report. Technical Report No. ENV-2021-121, U.S. Bureau of Reclamation.
