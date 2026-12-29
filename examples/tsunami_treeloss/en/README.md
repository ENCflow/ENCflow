# tsunami_treeloss — A tsunami scours the floor of a coastal forest, topples its trees and carries them away

English mirror of [examples/tsunami_treeloss/README.md](../README.md).

A coastal forest weakens a tsunami, but in a large tsunami the trees themselves fall and are carried away, and the
protection is lost with them. This example is a small two-dimensional computation in which a long wave whose level stays high
runs against a coastal forest 300 m by 300 m for 20 minutes. The sandy floor is scoured and the roots lose their support, the
force of the flow topples the trees, and the flow gathers where the drag has dropped, so that the loss spreads. The example
shows how the height of the wave and the state of the forest floor change the trees that remain and the flow behind the forest.
The values are chosen to make the process visible; they do not reproduce a particular tsunami or coast.

**Main results**

1. **With the same wave, the forest stays or is lost depending on whether its floor can be scoured.** With an incoming wave of
   5.9 m and a floor of bare sand, 40 % of the trees stand after 10 minutes and none after 15 minutes. On a floor protected by
   undergrowth and roots, which is not scoured, 99.9 % stand after 20 minutes.
2. **The loss spreads within minutes.** The flow gathers where trees have fallen, and the standing trees decrease from 92 % after
   8 minutes to 8 % after 12 minutes. Meanwhile the flow behind the forest is locally faster than without a forest (a maximum
   speed of 4.1 m/s against 3.5 m/s).
3. **A slightly higher wave topples the trees even without scour.** On the protected floor the remaining trees drop from
   99.9 % to 32 % when the wave rises from 5.9 m to 6.1 m. On the floor of bare sand the trees
   fall later in a lower wave: half of them are lost after 10 minutes at 5.9 m and after 17 minutes at 5.1 m, and at 4.5 m 89 %
   still stand after 20 minutes.
4. **Even if the forest stands, the flow behind it is still strong enough to wash houses away.** The forest reduces the unit
   discharge behind it by 30 %, but the measure of the fluid force U²h is 41–65 m³/s², more than the 36 m³/s² of the place where
   one third of the houses were washed away in 2011.
5. **Which trees remain, and how many, cannot be predicted.** When the wave is close to the limit, the positions of the
   remaining trees change with the small undulation of the floor, and their share with the grid size (26–56 %). The time when
   half of the trees are lost also ranges from 3 to 17 minutes, depending on the root depth and on the coefficient of the
   stem-wake turbulence.

**Contents**

- [What happened to real coastal forests](#what-happened-to-real-coastal-forests)
- [Section and wave](#section-and-wave)
- [When a tree is lost](#when-a-tree-is-lost)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Spread by the settings and sensitivity](#spread-by-the-settings-and-sensitivity)
- [Using it with other conditions](#using-it-with-other-conditions)
- [What this model cannot represent and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Related documents](#related-documents)

## What happened to real coastal forests

After the tsunami of the 2011 Tohoku earthquake the following was reported for coastal forests in Miyagi and Fukushima
Prefectures.

- **Many trees were uprooted, and some were carried away.** In a national forest on the coast of Soma City, Fukushima (about
  60 ha, mainly black pines more than 100 years old), a wave estimated at 10 to 12 m washed away 15 % of the forest, uprooted
  or tilted 70 % and broke 15 % at the trunk or the foot (Yumoto and Mori). As a possible cause of the wash-out the report
  names a large drop of the strength of the sand layer, on which the force of the wave and the buoyancy then acted.
- **The large pieces of driftwood came from scoured ground.** In a survey of 13 coastal forests most of the broken trees
  stayed inside the forest, and the large driftwood came from the scoured ground behind the seawalls and on the down-slopes
  of the dunes (Tanaka 2012).
- **Where the groundwater was shallow, trees were carried away whatever their size.** On the Sendai Plain, trees where the
  groundwater was less than about 1 m deep were uprooted and carried away regardless of their size (Watanabe et al. 2014).
- **In places the standing and the fallen trees formed rows.** In the pine forests on the coast of Sendai Bay the rows were
  almost perpendicular to the shoreline. The proposed mechanism is that a gap left by fallen trees works like a hollow, more
  water enters it, and further trees fall (Nagashima 2012).

Of these, the example computes the loss of the support of the roots by the scour of the floor, and the gathering of the
flow where trees have fallen. The drop of the strength of the sand and the buoyancy are not included.

## Section and wave

![Section, coastal forest, and water surfaces with the forest standing and without a forest](figs/setup.svg)

The terrain is the 1.5 km around the coast of the section of [tsunami_deposit](../../tsunami_deposit/en/README.md). Along the
coast (300 m) it is uniform except for a small undulation of the forest floor. x is the distance from the shoreline,
positive landward; elevations are relative to the still water level.

| Part | Ground | Thickness of erodible sand |
|---|---|---|
| Sea (x = −600 to 0 m) | 3 m deep, rising at 1/200 | 5 m |
| Beach and beach ridge (0 to 180 m) | elevation 0 → 3 m, falling to 2 m on the landward side | 3 m |
| Inside and behind the forest (180 to 480 m) | elevation 2 → 1.5 m | 3 m |
| Plain (480 to 900 m) | elevation 1.5 to 1.8 m | 0 (soil) |

- **Wave**: a long wave keeps entering at the offshore end (x = −600 m) for 20 minutes. The offshore side is the
  radiation condition of long waves (`f_bc_w = 2`). With its reference level `bc_eta_w` above the still water level, a wave
  about half as high as the reference level keeps entering, and the waves reflected by the shore and the forest leave
  ([Boundary conditions](../../../docs/en/users_guide/boundary.md#edge-boundaries-list_bound_edge)). The base run uses 10.5 m.
  The water level at the offshore end rises slowly from 4.5 m at the start to 6.2 m after two and a half minutes, before the
  wave reflected by the shore comes back. Below, the level at the offshore end after 2 minutes (5.9 m in the base run) is called
  the height of the incoming wave. The wave reaches the forest after about 80 s and is reflected by the shore and the forest;
  after 5 minutes the water level on the seaward side of the forest is 8.8 m, and inside the forest the water is 6 m deep and
  moves at 2.5 m/s. Only the highest stage of the inflow of a tsunami is represented; the backwash is not treated.
- **Coastal forest** (x = 150 to 450 m): trees 20 cm thick, 0.1 per m². The trees are higher than the tsunami, and the flow does
  not pass over the crowns.
- **Undulation of the floor**: an irregular undulation with a standard deviation of 0.15 m and an extent of about 30 m is
  added to the mean ground (with a fixed random seed).
- **Other sides**: free outflow at the landward end (x = 900 m), walls at the two sides along the coast.

There are four cases, which differ in the trees and the forest floor.

| Case | Trees | Forest floor |
|---|---|---|
| `loss` | fall and are carried away | bare sand (scoured) |
| `loss_floor` | fall and are carried away | protected by undergrowth and roots (not scoured; sand thickness 0) |
| `stand` | never lost | bare sand |
| `none` | no forest | bare sand |

## When a tree is lost

[Trees washed out and overturned](../../../docs/en/users_guide/vegloss.md) (`fn_vegloss`) examines in each cell whether the moment M
of the flow at the foot of one tree exceeds the strength that is left in the roots. For trees whose trunks reach above the water:

```math
\frac{1}{4}\,\rho\,C_D\,d\,(Uh)^2 \;>\; M_c\left(1 - \frac{\Delta z}{D_{root}}\right)
```

U is the speed, h the depth, d the diameter of the trunk, $`C_D`$ its drag coefficient, $`M_c`$ the moment that uproots
the tree on ground that has not been scoured, $`\Delta z`$ the depth of the scour and $`D_{root}`$ the root depth. The left side
depends only on the unit discharge $`q = Uh`$, so q tells whether a tree falls. The trees of this example fall at
q = 22 m²/s where the ground has not been scoured, and at 0.7 times as much, 16 m²/s, where it has been scoured by half of
the root depth.

In a cell that lost its trees the drag of the forest drops to 20 %. The flow passes faster there, the surrounding water
gathers, and a stronger flow hits the trees that follow on the landward side.

## Settings of the computation

The grid is 5 m (300 × 60 cells), the time step 0.15 s and the computed time 20 minutes. Manning's roughness is 0.025 in the
sea and 0.030 on land. The settings of the sand are those of the base run of tsunami_deposit (grain size 0.2 mm, the
Itakura-Kishi formula, grain roughness 0.012), with the shear that the
[turbulence in the wakes of stems](../../../docs/en/users_guide/sediment.md#turbulence-in-the-wakes-of-stems-fn_vegturb) adds to
the sand. Without it the floor would hardly be scoured, because the flow inside the forest is slow. The suspended sand is carried
with the discharges of the water computation (`f_scalar_flux = 0` in `&list_enc`). The default 1 suppresses the numerical mixing of
sediment with the neighbouring rows in flows oblique to the grid ([numerical diffusion §3.5](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-flux)).
The wave and the coast of this example are uniform along the shore except for the small undulations of the forest floor, and with 1
the fraction and the time of the broken trees and the inundation depth of `loss` are the same.

| Quantity | Value | Basis |
|---|---|---|
| Diameter, number per area and drag coefficient of the trunks | 0.2 m, 0.1 per m², 1.25 | same assumption as tsunami_deposit ($`C_D a`$ = 0.025 1/m) |
| Uprooting moment $`M_c`$ | 30.6 kN·m (`vl_mcrit`) | mean formula of pull-down tests, 76.4 d² (d in cm; River Environment Research Institute 2012) |
| Root depth $`D_{root}`$ | 1 m on average (`fn_vl_droot`) | assumption. The roots reach down to the groundwater, which does not follow the small undulation, so they are deeper where the floor is high and shallower where it is low |
| Remaining share of the drag | 0.2 (`vl_resid`) | lowering the drag coefficient of broken trees from 1.0 to 0.2 agrees with the marks of the water depth (Tanaka 2012) |
| Coefficient of the stem-wake turbulence $`c_t`$ | 0.0042 (`fn_vegturb`) | formula from flumes with arrays of cylinders (Tanino and Nepf 2008; Tseng and Tinoco 2021) |
| Volume of the standing wood | 0.019 m³/m² (`fn_dwstock`) | assumed tree height 12 m and form factor 0.5. Lost trees become [driftwood](../../../docs/en/users_guide/driftwood.md) and drift |

## How to run

```bash
cd examples/tsunami_treeloss
make                # links to the program, input and parameter files
make -j4 run        # 4 cases
make -j4 sens       # 29 cases with other wave heights, forest floors, root strengths and so on
make figs           # figures (Japanese and English) and tables
```

Each case runs on one thread, and `-j` cases run side by side. On a computer with four cores (Intel Xeon, 2.3 GHz) and four
cases at a time, `make run` takes about 6 minutes and `make sens` about one hour, of which the 2.5 m grid of `loss_dx25` takes
about 45 minutes on one thread. All the results together take about 1.3 GB. To run a single case, pass its settings file, for example
`./encflow param_loss_h100.txt`.

## Results

### With the same wave, the scour of the floor decides

![Standing trees and speed over time](figs/maps.webp)

**When the front hits.** The wave reaches the forest after 75 to 80 s and passes it in about 60 s. The unit discharge of the
front is close to the 22 m²/s that topple a tree at the seaward edge of the forest and weakens on its way through it, to
16 m²/s at the landward edge. Trees fall only in the first row on the seaward edge (5 m wide): all of them on the floor of bare
sand, which the front also scours, and those of 3 of the 60 cells on the protected floor.

**Afterwards, if the floor is not scoured.** The unit discharge inside the forest settles at 14 to 16 m²/s and does not reach
the 22 m²/s that topple a tree. With the protected floor (`loss_floor`) 99.9 % of the trees still stand after 20 minutes.

**If the floor is scoured.** On the floor of bare sand (`loss`) the turbulence of the stem wakes scours a little less than
1 mm per second, on average 0.22 m after 5 minutes and 0.39 m after 8 minutes. Once the support of the roots has dropped to about
half, a flow of the same strength topples the trees. Where they have fallen the flow gathers, the unit discharge
rises to 18 to 19 m²/s (22 m²/s in places), and the trees that follow fall one after another. The standing trees decrease
from 92 % after 8 minutes to 40 % after 10 and 8 % after 12 minutes, and after 15 minutes none is left. The trees fell at
a scour of 0.35 to 0.55 m and a unit discharge of 16 to 20 m²/s (both are the 10 to 90 % range of the cells that lost
their trees).

The scour of the floor is deeper with a forest than without. After 20 minutes it is 1.0 m on average in `stand`, where the
trees stay, and 0.38 m in `none`, without a forest. The speed inside the forest is 50 to 70 % of that without a forest, but
the turbulence of the stem wakes acts on the sand.

### Wave height and the trees that remain

![Share of standing trees over time](figs/standing.svg)

The offshore reference level is varied so that the incoming wave is 4.5 to 6.6 m high. The trees that remain are given in % of
the trees at the start, and the times count from the start of the computation.

| Incoming wave (m) | Offshore reference level (m) | Floor of bare sand: trees left after 5 / 10 / 15 / 20 min | Half of them lost after | Scour when the trees fell (median) | Protected floor: trees left after 5 / 20 min |
|---:|---:|---|---:|---:|---|
| 4.5 | 8 | 100 / 98 / 98 / 89 | more than 20 min | 0.78 m | — |
| 5.1 | 9 | 98 / 98 / 86 / 19 | 17.5 min | 0.65 m | — |
| 5.6 | 10 | 98 / 93 / 5 / 0 | 12.0 min | 0.53 m | — |
| 5.9 | 10.5 | 96 / 40 / 0 / 0 | 9.7 min | 0.45 m | 100 / 100 |
| 6.1 | 11 | 0 / 0 / 0 / 0 | 2.3 min | 0.04 m | 32 / 32 |
| 6.4 | 11.5 | — | — | — | 2 / 2 |
| 6.6 | 12 | 0 / 0 / 0 / 0 | 1.7 min | 0 m | 0 / 0 |

- **With a low wave the trees fall after the floor has been scoured.** The lower the wave, the smaller the moment of the flow and
  the deeper the scour that the trees withstand, so they are lost later. When the incoming wave drops from 5.9 to 5.1 m, the
  time until half of them are lost grows from 10 to 17 minutes. How long the strong flow lasts matters as much as the height
  of the wave.
- **With a high wave the force of the front alone topples the trees.** From 6.1 m upwards the front knocks the trees down on its
  way through the forest, when the floor has been scoured by only a few centimetres.
- **On the protected floor the line between standing and falling is sharp.** When the incoming wave rises from 5.9 to 6.1 m, the
  trees that remain drop from 99.9 to 32 %, and at 6.6 m none is left. The seaward edge of the forest decides. At 5.9 m the
  unit discharge of the front at the edge just fails to reach the 22 m²/s that topple a tree. At 6.1 m all the trees at the
  edge fall, and a flow that has not been weakened keeps hitting the trees behind them.

### Strips that remain on the protected floor

![Strips that remain on the protected floor, for different settings](figs/strips.webp)

With an incoming wave of 6.1 m (`loss_floor_h110`) the gaps on the protected floor grow with the front in the direction of the
flow, and after 4 minutes the loss stops, leaving strips along the flow. The flow gathers in the gaps: after 5 minutes the unit
discharge is 22 m²/s in the gaps and 16 m²/s inside the strips. Where the flow gathers on one side it weakens on the other, so
trees of the same strength fall in one place and stay in the next. The strips are narrow on the seaward side and wide on the
landward side (11 % of the trees stand in the seaward 50 m of the forest and 40 % in the landward 50 m). The runs with
other settings are `loss_floor_h110_<setting>_t10` (stopped after 10 minutes); the head of `make_init.py` explains `<setting>`
(in Japanese).

**The strips form because the flow gathers.** If the flow does not change when a tree falls (a hypothetical case with a
residual drag of 1), only 1 to 5 rows at the seaward edge fall and 97 % of the trees stay. If a fallen tree leaves no drag
at all (a residual drag of 0), the flow gathers even more and 1 % of the trees stay.

**The positions of the strips change with the small undulation of the floor.** In five computations with different random
undulations the share of the trees that remain is much the same, 32–36 %, but the number of the strips (2 to 4) and their
positions differ each time. Strips tend to remain landward of places where the floor on the seaward side is slightly higher
(in the seaward 50 m the floor is 8 cm higher on average), but the relation is too weak to tell the positions (correlation
coefficients of 0.1 to 0.6). On a floor without undulation the trees fall from the two side walls inward, and 65 % of the
forest remains as one block in the middle. In a forest whose root strength scatters from cell to cell, weak trees fall here
and there and 69 % remain. Neither gives strips.

**The share of the trees that remain also changes with the grid**: 56 % on a grid of 10 m, 32 % on 5 m and 26 % on 2.5 m (on
2.5 m not even strips remain in the seaward 80 m of the forest). When the height of the wave is close to the limit, the
share of the remaining trees and the number and positions of the strips cannot be used as predictions.

### The flow behind the forest

![Unit discharge, speed and depth behind the forest](figs/behind.svg)

Means over the width along the coast, 30 to 110 m behind the landward edge of the forest (x = 480 to 560 m). The columns
give the unit discharge (m²/s) / speed (m/s) / depth (m).

| Case | 5 min | 10 min | 20 min |
|---|---|---|---|
| `none` (no forest) | 18.7 / 4.0 / 4.7 | 20.3 / 3.4 / 6.0 | 20.4 / 3.4 / 6.1 |
| `stand` (trees never lost) | 14.7 / 3.8 / 3.9 | 14.4 / 2.9 / 4.9 | 14.6 / 3.0 / 4.9 |
| `loss_floor` (protected floor) | 14.7 / 3.7 / 3.9 | 14.2 / 2.9 / 4.9 | 14.2 / 2.9 / 4.9 |
| `loss` (floor of bare sand) | 14.9 / 3.8 / 3.9 | 16.7 / 3.2 / 5.2 | 18.5 / 3.2 / 5.7 |

- **While the forest stands it lowers the unit discharge by 30 %.** After 20 minutes the depth is 20 % and the speed 10 %
  smaller. Once the trees are lost the unit discharge returns to 90 % of that without a forest. The remaining 10 % is due to
  the drag that the fallen trees leave (0.2).
- **While the trees are falling, the flow is locally faster than without a forest**, because it gathers behind the gaps. The
  largest speed 9 to 12 minutes after the start is 4.1 m/s (3.5 m/s without a forest at the same time).
- **Even with the forest standing the flow behind it is strong enough to wash away houses.** U²h, a measure of the force of
  the flow, is 91 m³/s² without a forest and 65 m³/s² with the trees standing after 4 minutes. After that they
  settle at 68 m³/s² and 41–43 m³/s². Where one third of the houses were washed away in the survey area of 2011 it is estimated
  at 36 m³/s² (Tanaka 2012).

## Spread by the settings and sensitivity

In these computations one setting whose value is not established is changed at a time, with the floor of bare sand (`loss`).
The effect on the strips of the protected floor is described [above](#strips-that-remain-on-the-protected-floor).

| Case | What is changed | Remaining trees (%) after 5 / 10 / 15 / 20 min | Half of the trees lost at |
|---|---|---|---:|
| `loss` | Base (incoming wave 5.9 m) | 96 / 40 / 0 / 0 | 9.7 min |
| `loss_nt` | No stem-wake turbulence | 100 / 100 / 100 / 100 | — |
| `loss_t3` | One third of the coefficient of the stem-wake turbulence | 98 / 98 / 96 / 11 | 17.5 min |
| `loss_d05` | Mean root depth 0.5 m | 4 / 0 / 0 / 0 | 3.0 min |
| `loss_d15` | Mean root depth 1.5 m | 98 / 95 / 35 / 0 | 14.4 min |
| `loss_m10_h90` | Root strength from the lower-bound formula (9.8 kN·m), incoming wave 5.1 m | 0 / 0 / 0 / 0 | 2.1 min |
| `loss_m10_h80` | The same root strength, incoming wave 4.5 m | 50 / 36 / 18 / 1 | 5.1 min |
| `loss_b10` | Residual drag 1 (the flow does not change when a tree falls) | 98 / 84 / 4 / 0 | 11.6 min |
| `loss_s2`, `loss_s3` | Random numbers of the undulation of the floor | 92, 94 / 30, 29 / 0 / 0 | 9.2 min, 9.2 min |
| `loss_dx10` | Grid of 10 m | 96 / 34 / 0 / 0 | 9.4 min |
| `loss_dx25` | Grid of 2.5 m | 88 / 51 / 1 / 0 | 10.1 min |

- **The way the floor is scoured matters most.** Without the stem-wake turbulence the mean scour after 20 minutes is only
  0.14 m and almost all the trees stay. With one third of the coefficient, the time when half of the trees are lost rises from
  10 to 17 minutes. The coefficient comes from flume experiments with thin cylinders and has not been confirmed on a real
  forest floor.
- **The depth and the strength of the roots matter as much.** With a mean root depth of 0.5 m half of the trees are lost in
  3 minutes, with 1.5 m in 14 minutes. With the lower-bound formula for the root strength, half or more of the trees fall within
  about 5 minutes even in the low waves of 4.5 m and 5.1 m, in which the mean formula leaves 86 % or more standing after 15 minutes.
- **The gathering of the flow where trees have fallen speeds up the loss by about 2 minutes.** In the hypothetical case in which
  the flow does not change (residual drag 1) half of the trees are lost at 11.6 minutes. The floor of bare sand is scoured
  everywhere, so the trees are lost even if the flow does not gather.
- **The random numbers of the undulation and the grid matter less.** With all three sets of random numbers and
  on grids of 10, 5 and 2.5 m, half of the trees are lost at 9 to 10 minutes. On the 2.5 m grid, however, more trees fall early
  at the seaward edge (88 % stand after 5 minutes, against 96 % on the 5 m grid).

## Using it with other conditions

- **To change the trees**, change the number per area `STEM_N`, the diameter `STEM_D` and the drag coefficient `STEM_CD` in
  `make_init.py`. The drag, the coefficient of the stem-wake turbulence, the volume of the wood and the root strength change
  together. Set `vl_mcrit` and `vl_ntree` in `param.txt` to the same values by hand (`make_init.py` stops with the reason if
  they do not match). After a change of the settings run `make clean` first.
- **If it is not known whether the floor will be scoured**, put a run with scour (`loss`) next to one without (`loss_floor`)
  and read them as a range. Compute the root strength with both the mean and the lower-bound formula as well.
- **The drag left after the fall**, `vl_resid`, is 0.2 where broken trees stay inside the forest and close to 0 where the
  ground is scoured and trees are carried away with their roots.
- **If the time series of the tsunami is known**, the offshore side of this example cannot be used (the reference level is a
  constant). Prescribe the series of the offshore water level in stage cells (`&list_bound_stage`), or take it from a
  computation of a wider area by [nesting](../../../docs/en/users_guide/nest.md). Stage cells reflect the waves that come back
  from the forest, so place them away from the coast.
- **For a real coast**, give the ground level, the drag of the trees, the root depth and the thickness of the erodible sand
  as maps. On a coast with a seawall combine them with the [seawall](../../../docs/en/users_guide/geoinfo.md#seawall) of the
  terrain chapter. The scour of the landward foot of the wall by the overflow is not included, so the loss of the trees right
  behind the wall is underestimated.

## What this model cannot represent and the limits of accuracy

- **The way the trees fall has not been compared with experiments or field data.** A root strength that falls in proportion
  to the scour, and the loss of all the trees of a cell at once, are simplifications of ENCflow
  ([limits of the module](../../../docs/en/users_guide/vegloss.md#what-it-cannot-do-and-the-limits-of-accuracy)).
- **The scour of the floor is at the upper end of what can happen.** The floor of bare sand is scoured by nearly 1 m on
  average in 20 minutes. The large erosion reported for the tsunami of 2011 was mainly behind seawalls and on the
  down-slopes of dunes (Tanaka 2012), and on a transect of the Sendai Plain the sand was, on the contrary, thickest inside the
  forest, about 30 cm (Richmond et al. 2012). We have not found a report of a whole forest floor scoured by nearly 1 m. The
  formula of the stem-wake turbulence is an extrapolation of flume experiments with thin cylinders, and the protection of the
  sand by undergrowth, litter and roots is not included.
- **The wave has a steep front, and then the level stays high.** The height of a real tsunami changes over minutes to tens of
  minutes, and backwash and further waves follow. In a coastal forest in Misawa City, Aomori (tsunami height 7.4 m), the trees
  within 200 m of the beach fell and those behind them stayed (Sato et al. 2012). The wave of this example does not weaken,
  so a loss that stops halfway like this does not appear; once it has begun to spread it reaches the end of the forest.
- **The drop of the strength of the sand and the buoyancy are not included.** These two are named as the cause of the wash-out
  of the forest in Soma City. With them the trees would be lost earlier and in a weaker flow.
- **The impact of the front, of driftwood and of debris is not included.** Trees that have become driftwood only drift out;
  they do not knock down the trees on the landward side.
- **There is one kind of tree.** The diameter and the root strength are the same in the whole forest (only the root depth varies
  with the undulation). In a real forest thick trees stay and thin ones fall. The local scour around the trunks is not
  included either.
- **The strips are no evidence for the mechanism of the rows in the field.** Strips along the flow resemble the
  rows reported on the coast of Sendai Bay (Nagashima 2012). In the field, however, the distribution of alders growing in wet
  hollows is thought to have played a part, and the forest of this computation has only one kind of tree. The width and
  the spacing of the strips have not been compared with those of the rows in the field either.
- **The scour in the one or two rows at the edges of the forest depends on the grid.** The drag and the stem-wake turbulence
  change within one cell, so the first row on the seaward edge and the second row from the landward edge are scoured about twice
  as deep as those around them, and their trees are lost early (the line along the landward edge in the maps of the speed). With
  a grid of 2.5 m the same rows, counted in cells, are affected. The loss does not spread from the row at the landward edge but
  from near the seaward edge and from inside the forest.
- **The two sides along the coast are walls.** In the one or two rows next to them the discharge is off by 1 to 2 %. The
  water that enters at the offshore end carries no sand.

## References

- Nagashima, Y. (2012): In-line fallen forest damage caused by the tsunami of the 2011 off the Pacific coast of Tohoku
  Earthquake, *Bulletin of Sendai Science Museum*, 21(2), 33–38 (in Japanese, with an English abstract).
  doi:[10.24650/scsm.21.2_33](https://doi.org/10.24650/scsm.21.2_33)
- Richmond, B., Szczuciński, W., Chagué-Goff, C., Goto, K., Sugawara, D., Witter, R., Tappin, D. R., Jaffe, B., Fujino,
  S., Nishimura, Y. and Goff, J. (2012): Erosion, deposition and landscape change on the Sendai coastal plain, Japan,
  resulting from the March 11, 2011 Tohoku-oki tsunami, *Sedimentary Geology*, 282, 27–39.
  doi:[10.1016/j.sedgeo.2012.08.005](https://doi.org/10.1016/j.sedgeo.2012.08.005) (checked in the abstract)
- River Environment Research Institute (2012): 河川植生管理論 (river vegetation management), Report No. 31, pp. 52, 61–62 (in
  Japanese).
- Sato et al. (2012): 東北地方太平洋沖地震津波によるクロマツ海岸林被害と林分構造の関係 —青森県三沢市の例— (damage to a black pine
  coastal forest by the tsunami and the stand structure, Misawa City), *Journal of the Japanese Society of Coastal Forest*,
  11(2), 41–45 (in Japanese). doi:[10.60398/kaiganrin.11.2_41](https://doi.org/10.60398/kaiganrin.11.2_41) (checked in the
  abstract)
- Tanaka, N. (2012): Effectiveness and limitations of coastal forest in large tsunami: Conditions of Japanese pine trees
  on coastal sand dunes in tsunami caused by Great East Japan Earthquake, *Journal of Japan Society of Civil Engineers,
  Ser. B1 (Hydraulic Engineering)*, 68(4), II_7–II_15.
  doi:[10.2208/jscejhe.68.II_7](https://doi.org/10.2208/jscejhe.68.II_7)
- Tanino, Y. and Nepf, H. M. (2008): Lateral dispersion in random cylinder arrays at high Reynolds number, *Journal of
  Fluid Mechanics*, 600, 339–371. (Cited after Tseng and Tinoco 2021.)
- Tseng, C.-Y. and Tinoco, R. O. (2021): A two-layer turbulence-based model to predict suspended sediment concentration in
  flows with aquatic vegetation, *Geophysical Research Letters*, 48(3), e2020GL091255.
  doi:[10.1029/2020GL091255](https://doi.org/10.1029/2020GL091255)
- Watanabe, K., Ebina, H., Furukawa, K., Horigome, H., Otsuki, K., Ueno, M., Miyashita, T. and Sakamoto, T. (2014):
  Relationship of coastal forest damage in the Sendai Plain caused by the 2011 off the pacific coast of Tohoku Earthquake
  Tsunami between depth of groundwater and tree size, *Journal of the Japanese Society of Coastal Forest*, 13(1), 7–14 (in
  Japanese). doi:[10.60398/kaiganrin.13.1_7](https://doi.org/10.60398/kaiganrin.13.1_7)
- Yumoto and Mori (Iwaki District Forest Office, Kanto Regional Forest Office): Report on the damage of coastal
  disaster-prevention forests by the Great East Japan Earthquake (abstract of a presentation, in Japanese).
  [kadai6.pdf](https://www.rinya.maff.go.jp/kanto/koho/event/pdf/kadai6.pdf)

## Related documents

- [Trees washed out and overturned](../../../docs/en/users_guide/vegloss.md) (the conditions, how to choose the strength and the depth
  of the roots, limits)
- [Choosing the resistance of trees and forests](../../../docs/en/users_guide/vegetation.md) (making $`C_D a`$ from stand data)
- ["Turbulence in the wakes of stems" in the notes on sediment transport](../../../docs/en/users_guide/sediment.md#turbulence-in-the-wakes-of-stems-fn_vegturb)
- [Boundary conditions](../../../docs/en/users_guide/boundary.md) (radiation condition of long waves and its reference level)
- [Driftwood](../../../docs/en/users_guide/driftwood.md) (transport and deposition of the lost trees)
- [test/vegloss](../../../test/vegloss/en/README.md) (test of the conditions)
- [tsunami_deposit](../../tsunami_deposit/en/README.md) (how a coastal levee and a coastal forest reduce the deposits of a tsunami on
  the same section)
- [tsunami_mangrove](../../tsunami_mangrove/en/README.md) (comparison with a flume experiment in which a model forest weakens a tsunami)
