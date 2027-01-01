# Sediment carried by rivers and the change of the bed (primer on bed load, suspended load and wash load)

> English mirror of docs/users_guide/river_sediment.md. The Japanese file is the master copy.

[Back to the sediment and landform chapter](geomorph.md) | [Back to the user's guide index](../users_guide.md) | [Guide map (from the phenomenon to the features)](geomorph_guide.md) | [How the equations are solved (sediment transport)](sediment.md)

**"When do the sand and gravel of a river bed start to move, how much is carried, and how does this change the bed?"
We look at this for each of the three ways in which sediment is carried.**

This page is a primer for people meeting the computation of river sediment for the first time. Even in a river that
seems to carry nothing but water, sand rolls along the bed and fine grains float in the water. This sediment fills
reservoirs, lowers the bed at the foot of levees and bridges, and leaves mud in the town after a flood. The page
explains, in order, what words such as "bed load", "suspended load", "wash load", "Shields number" and "armouring"
refer to, in which situations each matters, and how each is handled on a computer. At the end we look at how ENCflow
computes them. Equations do appear, but the notation is explained from the start and no knowledge of hydraulics is
assumed. How to write the settings is described in the [sediment and landform chapter](geomorph.md#bedload-f_fluvial),
and the equations and the basis of the default values in [Sediment transport, hillslope and long-term
processes](sediment.md).

If you are in a hurry, [the figure of section 1](#modes), [section 5](#bed) and [section 9](#encflow) are enough.
Words you do not know can be looked up in the [glossary](../glossary.md).

**Contents**

1. [Three ways a river carries sediment](#1-three-ways-a-river-carries-sediment)
2. [When grains start to move: drag on the bed against the weight of the grains](#2-when-grains-start-to-move-drag-on-the-bed-against-the-weight-of-the-grains)
3. [Rolling or floating: settling velocity against the strength of the eddies](#3-rolling-or-floating-settling-velocity-against-the-strength-of-the-eddies)
4. [How much is carried: the capacity and the actual amount](#4-how-much-is-carried-the-capacity-and-the-actual-amount)
5. [Why the bed rises and falls](#5-why-the-bed-rises-and-falls)
6. [When grains of different sizes are mixed](#6-when-grains-of-different-sizes-are-mixed)
7. [What plays the main part in which situation](#7-what-plays-the-main-part-in-which-situation)
8. [What is difficult on a computer](#8-what-is-difficult-on-a-computer)
9. [ENCflow computes the sand moving on the bed and the sediment in the water separately](#9-encflow-computes-the-sand-moving-on-the-bed-and-the-sediment-in-the-water-separately)
10. [Limits of this kind of computation](#10-limits-of-this-kind-of-computation)
11. [Summary](#11-summary)
- [Addendum: similar words sorted out](#addendum-similar-words-sorted-out)

<a id="modes"></a>

## 1. Three ways a river carries sediment

Depending on the size of the grains (the **grain size**) and the strength of the flow, a river carries sediment in
three ways.

- **Bed load**: gravel and coarse sand move forward by rolling, sliding and hopping along the bed. The bed supports
  the weight of the grains, and they move only in a thin layer just above it.
- **Suspended load**: fine sand travels in the water, held up by eddies. Grains that settle back to the bed and grains
  newly lifted from it are constantly exchanged.
- **Wash load**: silt and clay are carried off with the water. They settle so slowly that they hardly return to the
  bed.

![Three ways a river carries sediment, and how the concentration differs with height](../../figs/riversed_modes_en.svg)

The three are kept apart because **what sets the amount is different**. Bed load and suspended load are grains of the
bed that have started to move. If we know which grains the bed consists of and how strong the flow is, we can estimate
the amount. Wash load consists of fine grains that are hardly found in the bed. Its amount is set by how much flows in
from the slopes upstream, and it cannot be related to the strength of the flow on the spot.[^einstein50] However
closely we examine the bed, it does not tell us this amount, so it is given from the records of turbidity meters or
water samples.

### How amounts are expressed

The amount of sediment carried is called the **transport rate** and is expressed as the volume of grains that passes a
cross-section in one second (m³/s). The value per metre of river width (m²/s) is the **transport rate per unit
width**. Sediment suspended in the water is sometimes also expressed as a **concentration** (the amount of grains
contained in 1 m³ of water).

One thing to watch is that there are two ways of counting the volume: the volume of the grains alone (**solid
volume**), and the volume after deposition, which includes the pores (**bulk volume**). In deposited sand, about 40 %
is pores.

| The same amount expressed in three ways | Value |
|---|---|
| Solid volume | 1 m³ |
| Bulk volume (40 % pores) | 1 ÷ 0.6 = 1.67 m³ |
| Mass (grain density 2650 kg/m³) | 2.65 t |

Amounts from surveys and dredging are often given as bulk volume, the answers of transport formulas as solid volume,
and measured concentrations as mass. Mixing them up gives errors of a factor of 1.7 or 2.65. The values on this page
are solid volumes unless stated otherwise.

This page uses the following river as its example. It is the same river as in the [guide
map](geomorph_guide.md#scales).

> **The example river**: a river 30 m wide and 2 m deep with a velocity of 1 m/s (discharge 60 m³/s) and a slope of
> 1/3000. In a flood, the depth becomes 4 m and the velocity 1.6 m/s (discharge 190 m³/s).

<a id="threshold"></a>

## 2. When grains start to move: drag on the bed against the weight of the grains

The flow drags on the bed and pulls the grains downstream. This force is the **bed shear stress**. The grains tend to
stay where they are by their own weight. As long as the bed shear stress is small they do not move; once it exceeds a
certain threshold, they start to move. The ratio of the two forces is the **Shields number** (dimensionless bed shear
stress).

```math
\tau_* = \frac{\tau}{(\rho_s - \rho)\,g\,d} = \frac{u_*^2}{s\,g\,d}
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`\tau_*`$ | Shields number | none |
| $`\tau`$ | bed shear stress: the force with which the flow drags on 1 m² of the bed (also called tractive force) | N/m² |
| $`u_*`$ | friction velocity (also called shear velocity): $`\tau`$ expressed in the form of a velocity, $`u_* = \sqrt{\tau/\rho}`$ | m/s |
| $`\rho_s`$, $`\rho`$ | density of the grains (2650 for quartz) and of the water (1000) | kg/m³ |
| $`s`$ | submerged specific gravity of the grains, $`(\rho_s - \rho)/\rho`$; 1.65 for quartz | none |
| $`g`$ | acceleration of gravity, 9.81 | m/s² |
| $`d`$ | grain size | m |

**How to read the symbols.** The numerator is the force with which the flow drags on 1 m² of the bed. The denominator
is the weight, in water, of 1 m² of a layer of grains of thickness $`d`$. Being a ratio of two forces, the number has
no unit. The friction velocity has the unit of a velocity, but it is not the speed of the water; it is another way of
expressing the bed shear stress. It is about one twentieth to one tenth of the mean velocity (0.08 m/s for a velocity
of 1 m/s in the example river).

The value at the threshold of motion is called the **critical Shields number**. From coarse sand to gravel it is about
**0.05**.[^shields36] It is not one fixed value: the values found for gravel-bed rivers range from 0.03 to 0.086,
depending on how they were measured.[^bm97]

### Estimating the largest movable grain from depth and slope

In a flow whose depth and velocity do not change from place to place, the bed shear stress balances the component of
the weight of the water along the river. With the depth $`h`$ and the slope of the river $`I`$, this gives
$`\tau = \rho g h I`$. Putting it into the equation above and solving for the grain size at which $`\tau_* = 0.05`$
gives a very simple guide.

> **Largest movable grain ≈ 12 × depth × slope**

| River | Depth | Slope | Friction velocity | Largest movable grain |
|---|---|---|---|---|
| Example river (usual flow) | 2 m | 1/3000 | 0.08 m/s | 8 mm |
| Example river (flood) | 4 m | 1/3000 | 0.11 m/s | 16 mm |
| Large lowland river | 10 m | 1/10000 | 0.10 m/s | 12 mm |
| Gravel-bed river in flood | 3 m | 1/500 | 0.24 m/s | 7 cm |
| Steep torrent in flood | 1 m | 1/50 | 0.44 m/s | 24 cm |

In the example river, gravel of 10 mm does not move in the usual flow and moves only in floods. **This threshold is
why a river bed is quiet most of the time and changes greatly in floods.**

To obtain the Shields number from the velocity, Manning's roughness coefficient $`n`$ is used (a number for how
strongly the roughness of the bed and the vegetation resist the flow; 0.029 in the example river), in the following
form.

```math
\tau_* = \frac{n^2\,V^2}{s\,d\,h^{1/3}}
```

$`V`$ is the depth-averaged velocity. The bed shear stress grows with the square of the velocity. The effect of the
depth is weak: at the same velocity, shallower water drags somewhat more strongly.

<a id="float"></a>

## 3. Rolling or floating: settling velocity against the strength of the eddies

Whether a grain that has started to move rolls or floats is decided by a second contest. The grain tends to settle,
and the eddies in the flow tend to lift it. The speed at which eddies lift grains is about the same as the friction
velocity, so **settling velocity ÷ friction velocity** tells the two apart. Textbooks write this ratio divided by 0.4,
which is the **Rouse number**.

| Settling velocity ÷ friction velocity | Rouse number | How the grains travel[^whipple04] |
|---|---|---|
| above 1 | above 2.5 | bed load |
| 0.5–1 | 1.2–2.5 | about half roll and half float |
| 0.3–0.5 | 0.8–1.2 | mostly suspended load |
| below 0.3 | below 0.8 | travel with the water |

Combined with the threshold of section 2, this gives a chart from which the way a grain travels can be read from its
size and the strength of the flow.

![How grains travel, divided by grain size and friction velocity](../../figs/riversed_regime_en.svg)

*The circles in panel (c) are grains of 0.02, 0.2, 0.5, 1 and 10 mm in the example river (usual flow).*

- **It differs from grain to grain in the same river.** In the example river, silt of 0.02 mm travels with the water,
  sand of 0.5 mm partly rolls and partly floats, and sand of 1 mm rolls.
- **It differs from river to river for the same grain.** Sand of 1 mm rolls in the example river and floats in a steep
  torrent. We cannot say "it is sand, so it is bed load".
- **Fine grains float as soon as they start to move.** At the lower left of the chart, the boundaries of "at rest" and
  "with the water" almost coincide. For grains finer than 0.1 mm there is no stage of rolling along the bed.

The chart was made from formulas for loose grains. In mud with much clay the grains stick together, so it takes a
stronger flow than in the chart to set them in motion.

Grains that travel "with the water" are not always wash load. Whether they are wash load depends on **whether the bed
contains such grains**. Where the bed contains plenty of 0.1 mm sand, the amount lifted from it is set by the strength
of the flow, so this sand is computed as suspended load ([addendum A.1](#words)).

### Suspended grains are most concentrated near the bed

The concentration of suspended grains differs with height (panel (b) of the figure in section 1). In a trial
calculation for the example river, silt of 0.02 mm has nearly the same concentration from the surface to the bed. For
sand of 0.2 mm, the concentration near the bed is 6 times the average over the depth. **The turbidity of water taken
at the surface does not tell us the amount of sand.** The amount that settles is also set by the concentration near
the bed, so a computation that uses only the depth-averaged concentration underestimates the settling.

<a id="amount"></a>

## 4. How much is carried: the capacity and the actual amount

### A flow has a capacity

When the bed has plenty of grains, the amount a flow carries is set by the strength of the flow. This amount is called
the **capacity** (transport capacity). For bed load, many formulas have been made from flume experiments. The best
known is the formula of Meyer-Peter and Müller.[^mpm48]

```math
\frac{q_b}{\sqrt{s\,g\,d^3}} = 8\,(\tau_* - \tau_{*c})^{3/2}
```

$`q_b`$ is the bed-load transport rate per unit width (m²/s), and $`\tau_{*c}`$ is the critical Shields number. The
left-hand side is the transport rate divided by a term made from the grain size, so that it has no unit. According to
the formula, the transport grows with the power 1.5 of the excess over the threshold.

When the flow is strong enough, the threshold can be neglected. The formula then becomes
$`q_b \approx 8\,u_*^3/(s\,g)`$: **the transport is proportional to the cube of the velocity and hardly depends on the
grain size**. The table shows a trial calculation of the amount the example river can carry in one day if its bed
consists only of the grain in question (bed load: the formula above with a threshold of 0.05; suspended load: the
simplified formula of van Rijn[^vanrijnsimple]).

| Grain | Usual flow | Flood | Flood ÷ usual flow |
|---|---|---|---|
| gravel 10 mm (bed load) | 0 | 410 m³ | — |
| coarse sand 1 mm (bed load) | 540 m³ | 1700 m³ | 3 times |
| fine sand 0.2 mm (suspended load) | 820 m³ | 5800 m³ | 7 times |

![How the capacity changes with the velocity, and the distance needed to reach it](../../figs/riversed_capacity_en.svg)

Panel (a) shows how the capacity changes when the velocity of the flood changes a little. Only 10 % more velocity
gives 1.4 times the coarse sand, 1.5 times the fine sand, and twice the gravel, which is close to its threshold. **In
sediment computations, a small error of the flow computation shows up several times as large.**

### The amount carried is not always the capacity

In the following three cases, the amount actually carried is smaller than the capacity.

- **There are no grains to move on the bed.** On bare rock, on revetments and on beds covered with coarse grains, the
  flow has nothing to carry even if it has capacity to spare.
- **The distance is still too short.** Suspended load needs a distance of travel until the grains have been lifted and
  have spread through the water.
- **Nothing arrives from upstream.** Of the wash load, only what arrives is carried. This is usually far below the
  capacity.

The distance of the second case follows from the difference between entrainment and settling. Let $`E`$ be the amount
lifted from 1 m² of the bed in one second, and $`D`$ the amount that settles on it. The difference can be written in
the following form.

```math
E - D = w_s\,(C_e - C)
```

$`w_s`$ is the settling velocity, $`C`$ the present concentration, and $`C_e`$ the concentration that corresponds to
the capacity. If the water is clear (if $`C`$ is small), grains are lifted; if there are too many grains in the water,
they settle. In this way $`C`$ approaches $`C_e`$, and the distance over which the difference shrinks to about one
third is **depth × velocity ÷ settling velocity** (panel (b) of the figure).

| Grain | Distance in the example river (usual flow) |
|---|---|
| fine sand 0.2 mm | 80 m |
| fine sand 0.1 mm | 240 m |
| silt 0.02 mm | 5.6 km |

In a river, the concentration of sand changes almost in step with the flow on the spot. The concentration of silt
remembers what happened kilometres upstream. This long distance is also why mud reaches deep into reservoirs.

### How well the formulas do

The answers of transport formulas are far more uncertain than those of flow computations. Take the capacity of the
example river for coarse sand (540 m³ in the usual flow).

- **With another formula**: the formula of Ashida and Michiue,[^ashida72] often used in Japan, gives 780 m³, 1.5 times
  as much.
- **Counting only the part that acts on the grains**: besides the friction on the surface of the grains, the
  resistance of a river includes the resistance caused by waves of sand on the bed (dunes) and by vegetation. Only the
  former moves the grains. If only the part that matches the roughness of the grains is used, the answer is 42 m³,
  less than one tenth.

Which of these is used changes the order of magnitude of the answer. A study that compared 12 bed-load formulas with
many measurements found none that always gave good results.[^gomez89] The basic rule of sediment computations is to
**fit them to measured changes of the bed before using them**. Where there are no measurements to fit, show the range:
place several computations with different formulas and grain sizes side by side.

<a id="bed"></a>

## 5. Why the bed rises and falls

The height of the bed is decided not by how much is carried but by **the difference between the amount that enters and
the amount that leaves**. We divide the river into short reaches and keep an account of the sand.

> amount deposited on the bed of a reach = amount entering from upstream − amount leaving downstream + amount settling
> − amount entrained

Written as an equation, this is the **Exner equation** (the continuity equation of the bed).[^exner25]

```math
(1 - \lambda)\,\frac{\partial z}{\partial t} = -\frac{\partial q_b}{\partial x} - (E - D)
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`z`$ | height of the bed | m |
| $`\lambda`$ | porosity of the deposited sediment (fraction of pores, about 0.4) | none |
| $`q_b`$ | bed-load transport rate per unit width | m²/s |
| $`x`$ | position along the flow | m |
| $`E`$, $`D`$ | amounts entrained from and settling on 1 m² of the bed (per second) | m/s |

**How to read the symbols.** $`\partial z/\partial t`$ is the speed at which the bed rises; multiplied by
$`(1-\lambda)`$ it becomes the volume of the grains alone. $`\partial q_b/\partial x`$ is how much the bed load
increases in the downstream direction. If it increases downstream, more leaves the reach than enters it, so the bed
falls. This is why there is a minus sign.

> **Example by hand.** Suppose that in the example river (usual flow) 540 m³ of 1 mm sand arrives per day. If all of
> it deposits in a reach 1 km long, the bed rises by 540 ÷ 0.6 ÷ (30 × 1000) = 0.03 m, that is 3 cm, per day.

### Where sediment deposits and where the bed is eroded

Sediment deposits where the capacity decreases downstream, and the bed is eroded where it increases.

![Situations in which the bed rises and in which it falls](../../figs/riversed_bed_en.svg)

| Situation | What happens |
|---|---|
| The river width changes | In a short reach where the depth hardly changes, twice the width means half the velocity. The capacity of the whole width falls to one quarter, and the rest deposits (estimate from the cube of the velocity) |
| Valley mouth | The slope eases, the capacity falls, and the sediment piles up in the shape of a fan (alluvial fan) |
| Upstream of a dam | In the pool the flow becomes deep and slow. Gravel and sand stop at the inlet and build forward (a delta); mud travels to the far end before it settles. The large dams of the world are estimated to lose 26 % of their original capacity by 2050[^perera23] |
| Downstream of a dam | The pool holds back the sediment, so clear water erodes the bed. Below 21 dams in the USA the bed fell by about 0 to 7.5 m, most of it in the first 10 to 20 years[^ww84] |
| A pit dug in the bed | The pit traps the sand, so downstream of it no sand arrives and the bed is eroded. At the upstream edge the flow drops into the pit and speeds up, and the erosion works its way upstream |

### The bed moves towards a slope in balance

Where sediment has deposited, the slope becomes steeper and the capacity grows. Where the bed has been eroded, the
opposite happens. In this way the bed approaches **the slope at which the capacity balances the amount arriving from
upstream**. If half as much sand enters at the same discharge, the slope in balance is about half as steep (0.53 to
0.57 times in a trial calculation that assumes a flow uniform along the river). Downstream of a dam, the bed falls
most just below the dam: we see a river that no longer receives sand on its way to a gentler slope. The slope of the
upper surface of the sediment deposited in a reservoir is likewise the slope that just carries the arriving sediment.
If the original river had capacity to spare, this surface is gentler than the original river.

Reaching the balance takes a long time. For the slope of a 10 km reach of the example river to change from 1/3000 to
1/6000, 250,000 m³ (bulk) of sand has to move. If the sand falls short by 270 m³ per day (half of the original
amount), this takes at least one and a half years with the usual flow alone. In a real river the next flood or
construction work comes before the balance is reached, so the bed is always on its way.

<a id="mixture"></a>

## 6. When grains of different sizes are mixed

So far we have assumed a single grain size. Real river beds are mixtures from sand to gravel. When sizes are mixed,
two things happen.

**First, the sizes become more alike in how easily they move.** Small grains hide behind large ones and become harder
to move, while large grains stick out into the flow and become easier to move (the **hiding effect**). If the formula
of section 2 is applied to each size separately, the small grains move too much and the large ones too little, so the
threshold of motion is corrected with the ratio of the grain sizes.[^egiazaroff65]

**Second, the surface of the bed becomes coarser** (**armouring**).

![How armouring develops](../../figs/riversed_armor_en.svg)

Where no sediment arrives from upstream, the fine grains, which move easily, are carried away first, and the coarse
grains, which are hard to move, remain on the surface. Once coarse grains cover the surface, the fine grains below are
protected and erosion slows down. This is one of the reasons why the bed downstream of a dam falls quickly at first
and then settles. The cover breaks when a flood larger than the ones before arrives.

In a computation, a thin layer in which grains are exchanged (the **exchange layer**) is placed at the surface of the
bed, and the fractions of the grains in it are accounted for size by size.[^hirano71] The difference from a
computation with a single grain size shows in situations such as the following.

- A bed of mixed sand and gravel that no longer receives sediment, as downstream of a dam
- A gravel-bed river in which the grain size of the surface changes with every flood
- Places where coarse and fine grains deposit apart (the inlet of a reservoir, an alluvial fan, the outside and the
  inside of a bend)

<a id="scenes"></a>

## 7. What plays the main part in which situation

It is not always necessary to compute all three ways of transport. Choose only those that matter for what you want to
know. The last two columns are our own guide, derived from the sections so far.

| Situation | Main way of transport | Input to settle first | May be left out at first |
|---|---|---|---|
| Gravel-bed river in the mountains | bed load | grain size, amount arriving from upstream | suspended load, wash load |
| Flood in a sand-bed river on a plain | suspended load and bed load | grain size of the sand, amount of sand at the inlet | wash load |
| Sedimentation of a reservoir | bed load at the inlet, wash load farther in | amount of sediment entering per year, settling velocity of the mud | fine division into size classes |
| Downstream of a dam | bed load | mixture of the grains, depth to the rock | wash load |
| Mud left by a flood | wash load | concentration of the flood water, settling velocity of the mud | bed load |
| Around a levee breach | suspended load and bed load | grain size of the sand, erodible depth | wash load |
| Whether turbid water reaches a water intake | wash load | concentration of the turbid water and how long it lasts | change of the bed |

How much of the yearly load travels in suspension differs greatly from river to river. In gravel-bed rivers, the
suspended share grows with the size of the drainage basin, and in large basins the bed load is about 1 %. In sand-bed
rivers, bed load can make up 30 to 50 % even in large basins.[^turowski10] Nor is it always the larger amount that
changes the bed. Wash load, even in large amounts, hardly changes the bed of a fast-flowing river.

Changes across the width of the river, such as the growth of bars and the collapse of banks, are covered in the primer
[Bars, meanders, banks and levees](river_banks.md).

<a id="numerics"></a>

## 8. What is difficult on a computer

Computing the change of a bed means repeating "solve the flow → obtain the transport → move the bed". Every step has
its pitfalls.

**1. Errors of the flow are multiplied.** The capacity changes with the third to fourth power of the velocity (section
4), so even if the water level is right, a velocity that is off by 10 % puts the transport off by 30 to 50 %. Before
adding sediment, check a computation of the flow alone against both water levels and velocities.

**2. Only part of the resistance moves the grains.** The roughness coefficient used in the flow computation contains
the resistance of dunes and vegetation. If it is put into a transport formula as it is, the amount is overestimated
greatly. In the example river the difference was more than a factor of 10 (section 4).

**3. The sediment arriving at the inlet is not known.** If no sediment is supplied at the inlet of the computation,
the bed there keeps being eroded. If too much is supplied, sediment keeps depositing. Both are results of the inlet
setting, not the phenomenon we want to see. The influence of the inlet spreads downstream with time. At the outlet,
too, a setting that does not let sand leave makes it deposit just upstream. Keep the area of interest away from the
inlet and the outlet, and do not read the results near them.

**4. The time scales are too far apart.** The flow changes within seconds, the bed within days to years. Computing 10
years while solving the flow second by second is a heavy task, so only the change of the bed is sped up
(**acceleration** of the landform change). This is permissible only as long as the change of the bed is still much
slower than the change of the flow. In a gentle flow whose water surface hardly moves, the speed at which a low bump
of the bed travels downstream can be estimated as $`3\,q_b/\{(1-\lambda)\,h\}`$, which is 70 m per day for the example
river in flood. Sped up 100 times it becomes 0.08 m/s, one twentieth of the velocity of 1.6 m/s.

**5. The bed becomes wavy.** If the bed moves too much in one update, it overshoots and swings back again and again,
and neighbouring **cells** (the small squares into which the river is divided, like a checkerboard; all of them together
are called the **grid**) become high and low in turn. The amount moved per update needs an upper limit.

**6. Some places cannot be eroded.** Rock, and the ground under revetments, cannot be eroded. If more is removed than
the soil that is left, soil that does not exist flows downstream and the total amount of sediment no longer adds up.

**7. Deep channels become too narrow.** The flow gathers in a cell that has been eroded deeply, and erodes it further.
In a real river the side slopes of such a channel collapse, the channel widens, and there it settles. If the collapse
of the side slopes is not part of the computation, the channel stays one cell wide and keeps getting deeper.

<a id="encflow"></a>

## 9. ENCflow computes the sand moving on the bed and the sediment in the water separately

ENCflow divides the computation of sediment into two parts: the bed load, which moves along the bed (`f_fluvial`), and
the sediment in the water (`f_suspend`). You add only the part you need to the flow computation ([shallow water
equations](shallow_water.md)).

| Way of transport | Feature | Idea |
|---|---|---|
| Bed load | [`f_fluvial = 1`](geomorph.md#bedload-f_fluvial) | the capacity of the flow on the spot is assumed to move at once |
| Suspended load | [`f_suspend = 1`](geomorph.md#suspended-sediment-f_suspend) | the concentration is carried with the water, and the difference between entrainment and settling is exchanged with the bed |
| Wash load | `f_suspend = 1` and the [ledger of fines](geomorph.md#ledger-of-fines-in-the-bed-f_bedfines) `f_bedfines = 1` | the same computation, starting from a bed without such grains. Only what has deposited is entrained again |
| Grains of different sizes | `f_fluvial = 1` and [mixed grain sizes](geomorph.md#mixed-grain-sizes-f_bedmix) `f_bedmix = 1` | the grains are divided into 2 to 8 sizes, and their fractions in the surface layer are accounted for |

### Order within one update

![Order within one update of ENCflow](../../figs/riversed_step_en.svg)

1. **Solve the flow.** The depth and the velocity are obtained. Sediment suspended in the water is carried to the
   neighbouring cells within the flow computation, with the same discharge as the water.
2. **Move the bed load.** For every link between neighbouring cells (8 directions: the four sides and the four
   diagonals), $`\tau_*`$ is obtained from the velocity and the depth, and the transport formula gives the capacity.
3. **Exchange the suspended load.** In every cell, the difference between entrainment and settling is moved between
   the water and the bed.
4. **Move the bed.** At the end of each of steps 2 and 3, the bed `z` and the thickness of the erodible soil (**soil
   depth**) `sd` rise or fall by the same amount, the difference between what enters and what leaves.

The next flow is solved on the changed bed. Steps 2 to 4 can be taken at an interval set with `dt_geomorph` instead of
at every time step of the flow computation.

### Symbols, settings and output

| Symbol on this page | Setting or output of ENCflow | Note |
|---|---|---|
| $`d`$ | `fluv_d50` (bed load), `susp_d50` (suspended load) | written in m. The defaults are 0.01 (gravel) and 0.0002 (fine sand) |
| $`\tau_{*c}`$ | `fluv_tausc` | default 0.05 |
| $`n`$ | roughness coefficient of the flow computation | `sed_rn` to use only the part acting on the grains |
| $`q_b`$ | formula chosen with `f_qbform` | 1: Ashida and Michiue (default), 2: Meyer-Peter and Müller |
| $`w_s`$ | `susp_wf` (m/s) | if omitted, it is obtained from the grain size with the formula of Rubey.[^rubey33] Always give it for mud |
| $`C_e`$ | formula chosen with `f_esform` | 4 for river sand, 1 for mud |
| $`C`$ | thickness of the sediment in the water `Hs0001…` (`f_out_hs = 1`) | the solid volume expressed as a thickness per 1 m² of water surface. Divided by the depth it is the concentration |
| $`\lambda`$ | `fluv_porosity` | default 0.4 |
| $`z`$ | ground elevation `Z0001…` (`f_out_z = 1`) | the change of the bed is `Z0001… − Z0000` |
| soil depth (thickness of the erodible soil) | `sd0` (uniform), or `f_sdtype = 1` with `fn_sd` (distribution) | must be written. Places where a distribution is 0 cannot be eroded (rock, revetments) |
| bed load arriving from upstream | `fluv_bcfeed`, `inflow_qb` | 0 if omitted |
| suspended load and mud arriving from upstream | `inflow_cs`, `inflow_qs`, `inflow_cs_eq` | 0 if omitted (clear water) |

### How the difficulties are dealt with

| Difficulty of section 8 | What ENCflow does | Explanation |
|---|---|---|
| 1, errors of the flow | nothing. Check a computation of the flow alone first | [primer on the flow computation](shallow_water.md) |
| 2, resistance that moves the grains | by default the whole resistance acts on the grains (which gives too much transport). To use only the part acting on the grains, choose from the grain roughness `sed_rn`, `f_taupart = 2`, which removes the resistance of dunes, and `f_taupart = 1` for shallow gravel-bed rivers | [Effective shear and resistance partition](geomorph.md#effective-shear-and-resistance-partition) |
| 3, inlet and outlet | at the inlet, `fluv_bcfeed = 1` supplies as much sand as the flow there can carry and so keeps the height of the bed at the inlet. If there are measurements, give the amounts with `inflow_qb` and `inflow_cs`. At the outlet, the bed load also leaves if the edge is an [edge boundary](boundary.md#edge-boundaries-list_bound_edge) (free outflow, or long-wave radiation, which lets waves pass out without reflecting them). However, a free outflow does not fix the height at the outlet, so in a gentle river the bed near the outlet is scoured and falls. In a river whose water level is known, choose long-wave radiation and give the level | [Segment inflow](boundary.md#segment-inflow-list_bound_inflow), [bed at open edges](sediment.md#bed-update-exner-equation) |
| 4, length of time | acceleration factor `morfac`, one value shared by all sediment processes. It also speeds up the changes at the start of the computation, before the flow has settled, so let the flow settle first | [Run control](geomorph.md#run-control-common-to-all-processes) |
| 5, wavy bed | the amount by which the transport in one direction moves the bed in one update is kept to `fluv_dzmax` (default 5 cm), and the number of times this limit acted is printed at the end. The bed load is distributed over the 8 directions along the discharge of the water (default), so a checkerboard pattern hardly grows even in a steep river | [Bed update](sediment.md#bed-update-exner-equation) |
| 6, places that cannot be eroded | erosion goes no further than the soil depth. Where that is not enough, the outgoing transport is reduced, so that the total amount is kept | same as above |
| 7, narrow channels | numerical errors could smear the suspended load sideways and dig extra sand from the edges of a channel; this is suppressed by default (`f_scalar_flux`). For the entrainment, choose the river transport formula `f_esform = 4`. The collapse of side slopes is covered by `f_repose = 1`, but only for the part steeper than the angle of repose (the steepest angle at which heaped sand stays up) | [Limits given in the chapter](geomorph.md#what-it-cannot-do-and-the-limits-of-accuracy) |

### Representing the wash load

There is no separate feature for the wash load. Choose one of the following three according to what you want to know.

| What you want to know | Settings | What happens |
|---|---|---|
| Where mud deposits and is washed away again (reservoirs, deltas) | `f_suspend = 1`, `f_esform = 1`, the settling velocity of the mud `susp_wf`, the concentration of the inflow `inflow_cs`, `f_bedfines = 1`, the thickness of the layer in which mud mixes with the grains of the bed `fines_la` (must be written; a few cm to 0.1 m), `fines_frac0 = 0` | the original bed is taken to contain no such grains. Only mud that has settled is entrained when the flow becomes stronger |
| The upper limit of the deposit (mud that does not move again once it has settled) | the settings above, with an impossibly large value (such as 1e9) for `susp_tausc` | nothing is entrained. The concentration of the water falls only by what settles |
| When turbid water arrives, and at what concentration | carried as a substance of the [water quality](wq.md) computation `fn_wq`, with the settling velocity given by `wq_vs` (m/day) | the height of the bed does not change. Mixing and dispersion can be computed as well ([primer on advection and dispersion](advection_dispersion.md)) |

For mud, the settling velocity computed from the grain size is too small. In natural water, fine grains stick together
(flocs) and settle faster. Give a value of about 0.0001 to 0.001 m/s directly ([handling of
mud](geomorph.md#suspended-sediment-f_suspend)).

### Choosing the settings

| Situation | Settings | Reason |
|---|---|---|
| Bed change of a gravel-bed river | `f_fluvial = 1`, `fluv_d50` of 0.02 to 0.1, `fluv_bcfeed = 1` | bed load plays the main part. Keeps the bed at the inlet |
| Steep torrent shallower than 10 times the size of the gravel | `f_taupart = 1` in addition to the above | if the resistance of boulders and steps is not removed, the transport can come out 2 to 3 orders of magnitude too large[^nitsche11] |
| Flood in a sand-bed river | `f_fluvial = 1`, `f_suspend = 1`, `f_esform = 4` | much of the sand is suspended. Uses a formula fitted to river measurements |
| Sedimentation of a reservoir | `f_fluvial = 1`, `f_suspend = 1` (mud; write `susp_wf`), `f_bedfines = 1` (write `fines_la`), `morfac` of about 100 | treats gravel and mud as different grains. The change takes years, so it is accelerated |
| Downstream of a dam | `f_fluvial = 1`, `f_bedmix = 1` (write the grain sizes `bmix_d` and their shares `bmix_frac0`; supply no sediment) | to see how the surface becomes coarser and the bed stops falling |

In every situation, add `fluv_slope = 1` to the bed load (`f_fluvial = 1`). It is the effect of gravity pulling the
sand down where the bed is inclined. Without it, a front of sand advancing into deeper water advances unevenly from
row to row ([bedload](geomorph.md#bedload-f_fluvial)).

For one flood in a sand-bed river, start from the following settings. The discharge is assumed to be given by the
first [segment inflow](boundary.md#segment-inflow-list_bound_inflow).

```
&list_sysparam
  fn_boundary = '-'     ! reads &list_bound_inflow below
  fn_geomorph = '-'     ! reads &list_geomorph below
  f_out_z     = 1       ! writes the height of the bed
  f_out_hs    = 1       ! writes the amount of sediment in the water
  …
/
&list_geoinfo
  sd0 = 5.0             ! soil depth (thickness of the erodible soil, m)
  …
/
&list_bound_inflow
  inflow_cs_eq(1) = 1   ! the inflowing water contains as much suspended load as its flow can carry
  …
/
&list_geomorph
  f_fluvial   = 1       ! bed load
  fluv_d50    = 0.0005  ! sand of the bed, 0.5 mm
  fluv_bcfeed = 1       ! supplies just enough bed load to keep the bed at the inlet
  fluv_slope  = 1       ! gravity pulls the sand down the slope of the bed
  f_suspend   = 1       ! suspended load
  susp_d50    = 0.0002  ! suspended sand, 0.2 mm
  f_esform    = 4       ! river transport formula
/
```

Running the flood of the example river with these settings in a straight channel 1.5 km long (5 m cells) shows the
following (trial calculation).

- **Halfway along the river, the concentration of sand agrees with the calculation by hand.** The computation gives
  0.9 g/L, and the calculation by hand with the same formula as in the table of section 4 gives 0.93 g/L.
- **Near the inlet, the concentration becomes too high.** These settings bring in water with the concentration that
  the flow in the inlet cells can carry. No water enters through the end cells next to the two banks, so the flow
  crowded towards the centre and sped up, and the concentration became 2.3 g/L. The surplus sand deposited just beyond
  the inlet and raised the bed by 0.2 m per hour, and it took about 1 km for the concentration to approach the value
  halfway along.
- **With [prescribed water-level cells](boundary.md#prescribed-water-level-cells-list_bound_stage) at the outlet, sand
  deposits at 1.3 m per hour.** The suspended sand leaves, but the bed load stops in those cells. When the outlet edge
  was set to long-wave radiation (`f_bc_e = 2`) and the water level given with `bc_eta_e`, the bed load left as well
  and the bed hardly moved. At this boundary the water level becomes higher than the given value by "discharge per
  metre of river width ÷ √(acceleration of gravity × depth)" (about 1 m here), so subtract this amount from the value
  you give.

Once it runs, place computations with `fluv_d50` and `susp_d50` multiplied by 0.7 and by 1.4, and a computation with
`sed_rn` added (it changes the bed load only; it has no effect on the suspended load of `f_esform = 4`), side by side,
and look at the range of the bed change (the factors are our own guide).

### Seeing it in examples

![Example of the sedimentation of a reservoir. Profiles of the bed after 1 to 20 years, and the delta after 20 years](../../../examples/reservoir_sediment/en/figs/profile.png)

*Example in which 20 years of sediment deposit in a reservoir
([examples/reservoir_sediment](../../../examples/reservoir_sediment/en/sedimentation.md)). Gravel (10 mm) builds a
delta at the inlet, which advances, while mud travels far into the reservoir and deposits along the original valley
floor. The shape reflects what we saw in section 4: the finer the grains, the longer the distance over which the
concentration changes.*

| Example | When something is changed | What it shows |
|---|---|---|
| Twenty years of a reservoir ([reservoir_sediment](../../../examples/reservoir_sediment/en/sedimentation.md#loss-of-capacity-and-the-effect-of-the-operating-level-and-of-fines)) | **A case with a difference.** With the same amount of sediment but a larger share of mud, the remaining capacity falls from 39 % to 33 % | gravel also deposits above the water level of the pool, whereas mud deposits in the deep part that stores the water. Not only the amount but also the shares of the grain sizes matter |
| Grid spacing for the same reservoir ([same example](../../../examples/reservoir_sediment/en/sedimentation.md#check-of-the-grid-spacing)) | **A case with no difference.** Between 20 m and 10 m, the amount deposited after 5 years differs by 0.4 % and the position of the shoulder of the delta (the edge between its flat top and its steep front) by 6 m | amounts that follow from the account of what enters and leaves do not depend on the grid. The slope of the front of the delta is set by the grid and by how the front collapses |
| A 1/100 model of a river ([joganji_flume](../../../examples/joganji_flume/en/README.md#bed-change)) | **A case with a difference.** With a single grain size, 56 % of the area changes by more than 5 mm. With three sizes it is 40 %, close to the measured 41 % | the change is held down because coarse grains are hard to move |
| Where the same model changes (same as above) | **A case with no difference.** The correlation with the measurement is 0.19 with three grain sizes, no better than with a single size (0.21) | dividing the grain sizes does not tell where the bed is eroded, because the computed gathering of the flow does not match |
| Resistance acting on the grains in the same model ([same example](../../../examples/joganji_flume/en/README.md#settings)) | **A case with a difference.** If the part acting on the grains is set to 30 % or 50 %, the estimated transport becomes 1/20 to 1/5 and falls short of the measured outflow of sediment | whether to divide the resistance is decided by comparison with measurements. Dividing it is not always right |
| A meandering river ([meander](../../../examples/meander/en/README.md)) | **A case with a difference.** If no sand is supplied at the inlet, the bed falls by 0.52 to 0.95 m in 200 hours. With a supply equal to the capacity, it falls by 0.03 to 0.13 m | the setting at the inlet decides the bed of the whole domain |

### Limits that remain with this computation

- **Bed load is always assumed to move at capacity.** The distance between the place where gravel starts to move and
  the place where it comes to rest is not counted. In steep torrents where this distance is longer than the grid spacing,
  the transport changes more abruptly than in reality.
- **Suspended load is carried at the depth-averaged concentration.** The higher concentration near the bed can only be
  put into the coefficient of the settling (`f_suspbeta = 1`) and into the part that drifts to the inside of a bend
  (`susp_secflow = 1`).
- **By default there is one grain size each for the bed load and the suspended load.** With mixed grain sizes, the bed
  load can be divided into up to 8 sizes, but only the finest one is suspended.
- **The formula for the suspended load of rivers is accurate only to the order of magnitude.** Compared with the
  concentration of sand in the Mississippi River in flood,[^holmes96] even `f_esform = 4` gives 3 to 9 times the mean
  of the measurements. `f_esform = 3` gives about 100 times
  ([explanation](sediment.md#river-transport-formula-f_esform--4)).
- **With `morfac` above 1, the total amount of sediment including the suspended load is not strictly conserved.** Only
  the side of the bed is accelerated. Compare with a computation in which `morfac` is halved, and make sure that the
  result does not change.
- **There is only one comparison with a survey of a real river, the site of a levee breach on a large river**
  ([breach_mississippi](../../../examples/breach_mississippi/en/README.md)). The change of the bed of a whole river
  over many years has not been compared yet.

<a id="limits"></a>

## 10. Limits of this kind of computation

Whatever formula is chosen, the following cannot be represented as long as the flow is depth-averaged and the
transport comes from empirical formulas.

- **Deep holes around bridge piers and spur dikes.** They are dug by the downward flow in front of the pier and by
  vortices in the shape of a horseshoe, which a depth-averaged flow cannot represent.
- **The shape of dunes and ripples.** Waves of sand whose height is a fraction of the depth do not fit into the grid.
  Their resistance is given as part of the roughness coefficient.
- **The plunging of turbid water.** Water with a high load of sediment is heavier than clear water and creeps along
  the bottom of a reservoir. A depth-averaged concentration cannot represent this movement.
- **The hardening of mud.** Deposited mud becomes denser with time and harder to erode. The threshold of entrainment
  changes with time, so a single value cannot represent it.
- **Very dense flows.** When the sediment exceeds a few % of the volume of the water, the weight and the resistance of
  the flow change. Flows such as debris flows are solved with other equations (primer [Slope failures and debris
  flows](debris_flow.md)).
- **What the bed is like at the start.** The layers of different grain sizes below the bed, and the depth to the rock,
  are usually known only from a few boreholes. The answer of the computation cannot be more accurate than this
  uncertain input.

<a id="summary"></a>

## 11. Summary

- Sediment is carried in three ways: **bed load** rolls along the bed, **suspended load** floats in the water and is
  exchanged with the bed, and **wash load** is carried off with the water. The amounts of the first two are set by the
  grains of the bed and the strength of the flow, that of the last by what arrives from upstream.
- **Whether a grain moves** depends on whether the ratio of the bed shear stress to the weight of the grain (the
  Shields number) exceeds 0.05, and **whether it floats** depends on the ratio of the settling velocity to the
  friction velocity. The largest movable grain can be estimated as 12 × depth × slope.
- The capacity grows **with the cube of the velocity, or faster**. Small errors of the flow become large errors of the
  sediment.
- What changes the bed is not the amount carried but **the difference between the amounts that enter and leave**. The
  bed slowly approaches the slope at which the arriving amount and the capacity balance.
- Where grains of different sizes are mixed, the fine grains leave first, the surface becomes coarser, and erosion
  slows down.
- In ENCflow you add only what you need of bed load (`f_fluvial`) and suspended load (`f_suspend`). The sediment
  supplied at the inlet and the treatment of the resistance acting on the grains affect the result greatly. Place
  computations with different formulas and grain sizes side by side and show the range.

[Back to the figure of section 1](#modes) · [Guide map to sediment and landform change](geomorph_guide.md) · [Primer
on bars, meanders, banks and levees](river_banks.md) · [Sediment and landform chapter](geomorph.md) · [Explanation of
sediment transport](sediment.md) · [Example reservoir_sediment](../../../examples/reservoir_sediment/en/README.md)

---

<a id="words"></a>

## Addendum: similar words sorted out

### A.1 There are two ways of dividing the sediment load

The sediment load can be divided by **how it moves** or by **where it comes from**. Which of the two is used differs
from one publication to another.

| Division | Class | Meaning[^einstein50] |
|---|---|---|
| By motion | bed load | moves in a layer about two grains thick on the bed, rolling, sliding and sometimes hopping |
| | suspended load | moves above that layer, supported by the water. Wash load belongs here too |
| By origin | bed-material load | consists of grains of the sizes found in the bed: the bed load, and the suspended load lifted from the bed |
| | wash load | consists of grains finer than those of the bed |

The sum (total load) is the same either way. On this page, "suspended load" means only the bed-material part of what
moves in suspension. A "suspended sediment concentration" measured from water samples also contains the wash load.

### A.2 Words for the bed shear stress

| Word | Meaning |
|---|---|
| bed shear stress, tractive force | the force $`\tau`$ with which the flow drags on 1 m² of the bed (N/m²) |
| friction velocity, shear velocity | $`\tau`$ expressed in the form of a velocity, $`u_* = \sqrt{\tau/\rho}`$ (m/s) |
| Shields number, dimensionless bed shear stress | $`\tau`$ divided by the weight of the grains, $`\tau_*`$ |
| critical shear stress | $`\tau`$ when the grains start to move. In dimensionless form it is $`\tau_{*c}`$ |
| effective shear stress | the part of the resistance of the flow that acts on the surface of the grains, without the resistance of dunes and vegetation |

### A.3 Words for the grain size

| Word | Meaning |
|---|---|
| $`d_{50}`$ (median grain size) | half of the grains by weight are finer than this size. Used when one value has to stand for all |
| $`d_{90}`$ | 90 % of the grains by weight are finer than this size. A guide to the coarse grains of the bed |
| $`d_m`$ (mean grain size) | the mean of the sizes, weighted by the share of each size in the weight |
| settling velocity | the speed at which a grain settles in still water. It depends on the size and shape of the grain and on the water temperature |

The limits between gravel, sand, silt and clay are given in the [addendum of the guide map](geomorph_guide.md#words).

### A.4 The words of this page and of the ENCflow documents

| Word on this page | In the documents and settings of ENCflow |
|---|---|
| capacity | bed-load capacity, equilibrium concentration |
| settling velocity $`w_s`$ | settling velocity $`w_f`$ (`susp_wf`) |
| difference between entrainment and settling | exchange with the bed |
| supplying just enough sand to keep the bed at the inlet | capacity feed (`fluv_bcfeed = 1`) |

## References

[^einstein50]: Einstein, H. A. (1950): The bed-load function for sediment transportation in open channel flows. *U.S. Department of Agriculture Technical Bulletin*, 1026. <https://ageconsearch.umn.edu/record/156389> (definitions of bed load, suspended load, bed-material load and wash load)
[^shields36]: Shields, A. (1936): Anwendung der Ähnlichkeitsmechanik und der Turbulenzforschung auf die Geschiebebewegung. Mitt. Preuss. Versuchsanst. Wasserbau Schiffbau, 26, Berlin. (the original was not checked; 0.05 is the value that later publications use as representative from coarse sand to gravel)
[^bm97]: Buffington, J. M. and Montgomery, D. R. (1997): A systematic analysis of eight decades of incipient motion studies, with special reference to gravel-bedded rivers. *Water Resources Research*, 33(8), 1993–2029. doi:10.1029/96WR03190. (values for the median grain size: 0.052–0.086 when the threshold is found by extrapolating transport rates, 0.030–0.073 when it is judged by eye; from the abstract)
[^whipple04]: Whipple, K. (2004): Essentials of sediment transport. MIT OpenCourseWare, lecture notes of 12.163 Surface Processes and Landscape Evolution. <https://ocw.mit.edu/courses/12-163-surface-processes-and-landscape-evolution-fall-2004/dc535399a0dd27a3a3987c050c535a2c_4_sediment_transport_edited.pdf> (classes by the Rouse number; the ratio of the settling velocity to the friction velocity was converted with κ = 0.4)
[^mpm48]: Meyer-Peter, E. and Müller, R. (1948): Formulas for bed-load transport. *Proc. 2nd Meeting IAHSR*, Stockholm, 39–64. (the original was not checked; the threshold of the original formula is 0.047. The form of the formula was confirmed in the lecture notes of Whipple 2004 above)
[^vanrijnsimple]: van Rijn, L. C.: Simple general formulae for sand transport in rivers, estuaries and coastal waters. <https://www.leovanrijn-sediment.com/papers/Formulaesandtransport.pdf> (critical velocity, eq. (3.5); suspended transport, eq. (6.3a). The original paper is van Rijn 2007, *J. Hydraul. Eng.*, 133(6), 668–689)
[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59. (the trial calculation uses the form in which the effective shear stress equals the total shear stress)
[^gomez89]: Gomez, B. and Church, M. (1989): An assessment of bed load sediment transport formulae for gravel bed rivers. *Water Resources Research*, 25(6), 1161–1186. doi:10.1029/WR025i006p01161. (the text was not checked; the conclusion of the comparison of 12 formulas is as cited in Barry et al. 2004)
[^exner25]: Exner, F. M. (1925): Über die Wechselwirkung zwischen Wasser und Geschiebe in Flüssen. *Sitzungsber. Akad. Wiss. Wien, Math.-Naturwiss. Kl.*, 134, 165–204. (the original was not checked)
[^perera23]: Perera, D., Williams, S. and Smakhtin, V. (2023): Present and future losses of storage in large reservoirs due to sedimentation: a country-wise global assessment. *Sustainability*, 15(1), 219. doi:10.3390/su15010219. (47,403 dams in 150 countries; the total capacity is estimated to fall from 6.3 to 4.7 trillion m³; from the abstract)
[^ww84]: Williams, G. P. and Wolman, M. G. (1984): Downstream effects of dams on alluvial rivers. *U.S. Geological Survey Professional Paper*, 1286. doi:10.3133/pp1286. (287 cross-sections downstream of 21 dams; from the abstract)
[^egiazaroff65]: Egiazaroff, I. V. (1965): Calculation of nonuniform sediment concentrations. *J. Hydraul. Div. ASCE*, 91(HY4), 225–247. doi:10.1061/JYCEAJ.0001277. (the original hiding function; the original text has not been seen, as cited in Ashida and Michiue 1972)
[^hirano71]: Hirano, M. (1971): River-bed degradation with armoring. *Proc. JSCE*, 195, 55–65 (in Japanese). doi:10.2208/jscej1969.1971.195_55. (the idea of the exchange layer and the continuity equation of each size class)
[^turowski10]: Turowski, J. M., Rickenmann, D. and Dadson, S. J. (2010): The partitioning of the total sediment load of a river into suspended load and bedload: a review of empirical data. *Sedimentology*, 57(4), 1126–1146. doi:10.1111/j.1365-3091.2009.01140.x. (from the abstract)
[^rubey33]: Rubey, W. W. (1933): Settling velocities of gravel, sand, and silt particles. *American Journal of Science*, 25(148), 325–338. (the original was not checked; the formula has the same form as in [the explanation of sediment transport](sediment.md#4-suspended-sediment-f_suspend))
[^nitsche11]: Nitsche, M., Rickenmann, D., Turowski, J. M., Badoux, A. and Kirchner, J. W. (2011): Evaluation of bedload transport predictions using flow resistance equations to account for macro-roughness in steep mountain streams. *Water Resour. Res.*, 47, W08513. doi:10.1029/2011WR010645.
[^holmes96]: Holmes, R. R., Jr. (1996): Sediment transport in the lower Missouri and the central Mississippi Rivers, June 26 through September 14, 1993. *U.S. Geological Survey Circular*, 1120-I. <https://pubs.usgs.gov/publication/cir1120I> (measurements of suspended sediment during the 1993 flood)
