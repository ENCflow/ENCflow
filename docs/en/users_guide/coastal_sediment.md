# Sediment on coasts and at river mouths (primer on longshore drift and deltas)

> English mirror of docs/users_guide/coastal_sediment.md. The Japanese file is the master copy.

[Back to the sediment and landform chapter](geomorph.md) | [Back to the user's guide index](../users_guide.md) | [Guide map (from the phenomenon to the features)](geomorph_guide.md) | [Coastal wave field](wavefield.md)

**"Where does the sand of a beach come from, and where does it go?" We look at this with three carriers: waves, rivers
and tsunamis.**

This page is a primer for people who want to compute the erosion of sandy beaches, the landforms of river mouths, or
the sand that a tsunami leaves behind. A beach that shrinks beyond a new breakwater, a beach cut back by a storm that
takes months to recover, new land at the outlet of a river: all these changes are decided by the sand that comes in
and goes out. The page explains, in order, what words such as "longshore drift", "surf zone", "equilibrium profile",
"closure depth" and "river-mouth bar" refer to, where each matters, and how each is handled on a computer. At the end
we look at how ENCflow computes them.

The condition for sand to start moving, and the difference between rolling and suspended sand, are used here as
explained in the [primer on river sediment](river_sediment.md). The motion of the water itself, that is, the kinds of
waves and their overlap with storm surges, floods and tsunamis, is explained more fully in the
[primer on waves and currents on the coast](coastal_waves.md). How to write the settings is described in the
[sediment and landform chapter](geomorph.md#wave-driven-longshore-transport-fn_wave) and in the [coastal wave field
chapter](wavefield.md). The equations and the basis of the default values are in the [explanation of sediment
transport](sediment.md#wave-driven-longshore-transport-fn_wave) and in the [explanation of the wave field
models](wavefield_models.md).

If you are in a hurry, [the figure of section 1](#forms), the section of the carrier you are interested in
([waves](#longshore), [rivers](#delta), [tsunamis](#tsunami)) and [section 10](#encflow) are enough. Words
you do not know can be looked up in the [glossary](../glossary.md).

**Contents**

1. [The sand of a beach is always coming and going](#1-the-sand-of-a-beach-is-always-coming-and-going)
2. [Waves stir the sand, currents carry it](#2-waves-stir-the-sand-currents-carry-it)
3. [Oblique waves carry sand along the shore](#3-oblique-waves-carry-sand-along-the-shore)
4. [The shoreline moves by the difference between sand in and sand out](#4-the-shoreline-moves-by-the-difference-between-sand-in-and-sand-out)
5. [Offshore in a storm, back to the shore in calm waves](#5-offshore-in-a-storm-back-to-the-shore-in-calm-waves)
6. [Where a river meets the sea, sand falls first and the flow divides](#6-where-a-river-meets-the-sea-sand-falls-first-and-the-flow-divides)
7. [A tsunami scours the beach and carries sand inland](#7-a-tsunami-scours-the-beach-and-carries-sand-inland)
8. [What plays the main part in which situation](#8-what-plays-the-main-part-in-which-situation)
9. [What is difficult on a computer](#9-what-is-difficult-on-a-computer)
10. [ENCflow computes the sand carried by waves and currents along three routes](#10-encflow-computes-the-sand-carried-by-waves-and-currents-along-three-routes)
11. [Limits of this kind of computation](#11-limits-of-this-kind-of-computation)
12. [Summary](#12-summary)
- [Addendum: similar words sorted out](#addendum-similar-words-sorted-out)

<a id="forms"></a>

## 1. The sand of a beach is always coming and going

A beach seems to stand still, but its sand is being replaced all the time.

![Sand that comes in from rivers, cliffs and the neighbouring beach, and sand that goes out offshore and to the next beach](../../figs/coastsed_overview_en.svg)

| Sand coming in | Sand going out |
|---|---|
| sand brought by rivers, sand made as cliffs wear away | sand that falls into submarine canyons or deep water offshore and does not return |
| sand that waves bring from the neighbouring beach | sand that waves carry to the next beach |
| sand that returns after a storm from the shallows offshore | sand that a storm moves to the shallows offshore |
| sand added by people (beach nourishment) | sand blown inland by the wind, sand extracted by people |

If the amounts coming in and going out are equal, the width of the beach does not change. If less comes in or more
goes out, the line between the sea and the beach (the **shoreline**) retreats landward and the beach shrinks.

The sand and gravel coasts of Japan lost 5,059 ha to erosion in the roughly 70 years from the middle of the Meiji era
(1868–1912) to 1978, or 72 ha a year, and 2,395 ha in the roughly 15 years after that, or 160 ha a year. The main
causes are coastal structures that stopped the movement of sand along the shore, breakwaters that created areas
sheltered from the waves, less sand arriving from the rivers because of gravel mining and river structures, and
subsidence of the ground.[^mlit06]

### The three carriers that move sand

| Carrier | How it moves sand | Length of time | Section |
|---|---|---|---|
| waves | stir up the sand of the sea bed and move it along the shore, and between the shore and deeper water | hours to decades | [2](#waves) to [5](#profile) |
| rivers and tides | the flow carries sand and mud and drops them at the river mouth | months to thousands of years | [6](#delta) |
| tsunamis and storm surges | a fast, deep flow cuts the beach and carries sand inland | minutes to hours | [7](#tsunami) |

This page does not deal with the wind that carries sand and builds dunes.

This page uses the following beach as its example. The values are for explanation and do not belong to a real place.

> **The example beach**: waves 1 m high with a period of 8 seconds come from deep water to a straight sandy beach, at
> an angle of 10° from the direction perpendicular to the shore. The grain size of the sand is 0.2 mm. On stormy days
> the waves are 3 m high with a period of 10 seconds.

<a id="waves"></a>

## 2. Waves stir the sand, currents carry it

### The water under a wave moves to and fro

When a wave passes, the water itself hardly moves forward. In deep water it draws circles on the spot. The circles
become smaller with depth, and at a depth of half the wavelength the water hardly moves. In deep water the wavelength
is 100 m for waves with a period of 8 seconds and 156 m for 10 seconds.

![Movement of the water in deep water, in shallow water and in the surf zone; speed of the water at the bed; the different parts played by waves and currents](../../figs/coastsed_waves_en.svg)

Where the water is shallower than half the wavelength, the bed flattens the circles, and the water just above the bed
moves to and fro between the shore and deeper water. This movement stirs up the sand of the sea bed. On the example
beach it is as follows (trial calculation with linear wave theory and the threshold of motion of sand[^soulsby97]).

| Water depth | Speed of the water at the bed, usual waves (1 m, 8 s) | Speed of the water at the bed, storm waves (3 m, 10 s) |
|---|---|---|
| 20 m | 0.19 m/s | 0.70 m/s |
| 10 m | 0.36 m/s | 1.26 m/s |
| 5 m | 0.64 m/s | 2.18 m/s |
| depth at which sand starts to move | 21 m | 55 m |

Even the usual waves move the sand of the sea bed at a depth of 20 m.

### Moving to and fro alone does not take sand anywhere

Water that moves to and fro takes as much sand back offshore as it has carried towards the shore. Sand advances in one
direction only when one of the following is present.

- **There is a current.** It may run along the shore or back offshore, or come from the tide or a river.
- **The two directions do not balance.** In shallow water the crests of the waves become sharp and lean forward. The
  water at the bed then moves fast and briefly towards the shore, and slowly and for longer offshore. When the speed
  doubles, the sand carried by the water much more than doubles, so on balance the sand advances towards the shore.

"Waves stir, currents carry" is the basic idea for sand on the coast. A current of 0.3 m/s in 3 m of water cannot move
0.2 mm sand on its own (motion starts at 0.4 m/s). When the usual waves are present at the same place, the water at
the bed moves to and fro at 0.95 m/s, and the force that pushes the sand is 12 times that needed to start motion
(trial calculation). All that is left for the current is to carry along the sand that the waves have stirred up.

### Sand moves most where the waves break

Waves grow higher as they come into shallow water, and they break when their height reaches about 80 % of the depth.
On the example beach, waves that are 1 m high in deep water grow to 1.4 m and break in 1.8 m of water (trial
calculation with a formula that takes the breaking height as 0.78 times the depth[^am06]). The zone from where the
waves start to break to the water's edge is called the **surf zone**.

Broken waves leave three things behind.

- **Turbulence**. It lifts the sand of the bed high into the water.
- **A current along the shore** (the longshore current). Waves that arrive at an angle and break push the water along
  the shore ([section 3](#longshore)).[^lh70]
- **A rise of the water level near the shore, and a return flow offshore**. The waves push water up towards the
  shore.[^lhs64] The water that has been pushed up returns offshore close to the bed ([section 5](#profile)).

<a id="longshore"></a>

## 3. Oblique waves carry sand along the shore

When waves approach the shore at an angle, a current along the shore forms in the surf zone. At the water's edge, the
water is washed up at an angle and runs straight back down. These two carry the sand along the shore. This is
**longshore drift**.

![The longshore current driven by oblique waves and the path of the sand; wave angle and amount carried; wave height and amount carried](../../figs/coastsed_longshore_en.svg)

The closer the waves come to the shore, the more they turn to face it. Waves travel more slowly in shallower water, so
the side that enters shallow water first falls behind and the direction of the crest changes (**refraction**). Waves
that were at an angle of 30° in deep water have turned to 10° by the time they break on the example beach (trial
calculation). Even when the waves seem to come almost straight at the beach, the sand is moving along the shore.

### How much is carried

The amount of sand carried along the shore is estimated by taking it to be proportional to the power that the breaking
waves transmit along the shore.[^ki70] The estimate is called the **CERC formula**, after the American research
institute that made it widely known. Rewritten with the waves in deep water, it takes the following form.[^am06]

```math
Q = K_2\,H_0^{12/5}\,T^{1/5}\,\cos^{6/5}\alpha_0\,\sin\alpha_0
```

$`Q`$ is the amount of sand carried along the shore in one second (volume including the pores, m³/s), $`H_0`$ the
height of the waves in deep water (m) and $`T`$ the period (s). $`\alpha_0`$ is the angle of the waves in deep water,
with 0° for the direction perpendicular to the shore. $`K_2`$ is a coefficient fitted to measured amounts; its value
is 0.34.

| Waves in deep water (period 8 s, angle 10°) | Longshore drift |
|---|---|
| height 0.5 m | 1,400 m³/day |
| height 1 m | 7,600 m³/day |
| height 2 m | 40,100 m³/day |

- **When the wave height doubles, the amount becomes 5.3 times as large.** Most of the longshore drift of a year moves
  on the few days with high waves. If the wave height is 0.7 m for 11 months and 3 m for just one month, three
  quarters of the yearly amount move in that one month (trial calculation with the same period and angle).
- **The amount is largest at an angle of 42°.** At larger angles the waves graze the shore, and less of their power
  reaches it.

On beaches facing the open ocean, 100,000 to 1,000,000 cubic yards a year (80,000 to 760,000 m³) is the usual
range.[^galvin72]

Waves come from different directions depending on the day and the season. On a beach where 300,000 m³ a year move to
the right and 200,000 m³ to the left, the sum of the two (the **gross** drift) is 500,000 m³ and the difference (the
**net** drift) is 100,000 m³. The gross drift is used to estimate the sand that enters a navigation channel or a
harbour, the net drift to see which way the beach shifts over a long time.

The formula contains neither the grain size nor the slope of the beach. Use it as an estimate of the order of
magnitude.

<a id="shoreline"></a>

## 4. The shoreline moves by the difference between sand in and sand out

However large the longshore drift is, the shoreline does not move as long as the amount is the same everywhere. It
moves when the amount differs from place to place. The idea is the same as for [the rise and fall of a river
bed](river_sediment.md#bed).

![The difference between sand in and sand out; the shoreline around a groin; how a bulge is smoothed out or grows](../../figs/coastsed_shoreline_en.svg)

If the profile of the beach is taken to move forward and back without changing its shape, a single equation gives the
movement of the shoreline.[^larson87]

```math
\frac{\partial y}{\partial t} = -\frac{1}{D}\,\frac{\partial Q}{\partial x}
```

$`y`$ is the position of the shoreline (positive seaward) and $`x`$ the position along the shore.
$`\partial y/\partial t`$ is the speed at which the shoreline moves seaward, and $`\partial Q/\partial x`$ tells how
much $`Q`$ grows as one goes along the shore. $`D`$ is the height over which sand moves, from the top of the berm, the
step on the beach, down to the closure depth of [section 5](#profile). Where $`Q`$ increases in the direction of the
drift, more sand leaves than arrives, and the shoreline retreats.

> **A calculation by hand.** 200,000 m³ of sand a year enter a reach 1 km long, and 250,000 m³ leave it. The missing
> 50,000 m³ come from a beach 1 km long and 8 m high, so the shoreline retreats by 50,000 ÷ (1,000 × 8) = 6 m in a
> year.

### The two sides of a groin or a breakwater

A **groin** or a breakwater that juts out from the shore stops the longshore drift. On the up-drift side sand piles up
and the shoreline advances; on the down-drift side no more sand arrives and the shoreline retreats. A groin that stops
all the sand, placed on a coast with a drift of 200,000 m³ a year, gives the following (trial calculation with the
solution of the equation above;[^larson87] angle of the breaking waves 5°, $`D`$ = 8 m; panel b of the figure).

| Years after construction | Advance and retreat at the groin | 1 km away |
|---|---|---|
| 1 year | 53 m | 6 m |
| 3 years | 92 m | 30 m |
| 10 years | 168 m | 94 m |

- At the groin the movement is fastest at the beginning; it doubles when the time becomes 4 times as long. Places
  farther away start to move later.
- The influence spreads further with the years. After 10 years, even the shoreline 4 km away has moved by 8 m.
- At a groin that juts out 100 m, the accumulated sand reaches the tip in about 4 years. From then on, part of the
  sand passes to the down-drift side.

Behind a breakwater placed offshore and parallel to the shore (a **detached breakwater**), the waves are weaker. The
longshore drift decreases in this shadow, so sand piles up there and the shoreline grows towards the breakwater.

### Waves at large angles make a bulge grow

Where the shoreline has a bulge, the waves arrive at different angles on its two sides. The angle becomes smaller on
the side from which the waves come and larger on the far side.

- **When the angle of the waves in deep water is below 42°**, the far side, with its larger angle, carries more sand.
  Sand is lost from the tip of the bulge, and the bulge is smoothed out.
- **Above 42°**, the angle on the far side moves still farther away from 42°, the angle that carries the most. The far
  side carries less, so sand gathers at the tip and the bulge grows.[^am06]

Some long, narrow **spits** and some rows of capes grow in this way.

<a id="profile"></a>

## 5. Offshore in a storm, back to the shore in calm waves

Sand also moves between the shore and deeper water (**cross-shore transport**).

![Profiles of a beach after a storm and after calm waves; grain size and the shape of the sea bed](../../figs/coastsed_profile_en.svg)

- **Storm**: high waves break far from the shore and drive a return flow offshore close to the bed. This flow carries
  the sand of the beach offshore, and a ridge of sand (a **longshore bar**) forms near the place where the waves
  break.
- **Calm waves**: waves that lean forward push the sand back towards the shore little by little and build a step at
  the water's edge (a **berm**).

Erosion is fast and recovery is slow. At Narrabeen–Collaroy in Australia, storms that came one after another took 20
to 32 m off the width of the beach. It recovered at 5 to 15 cm a day, which took from several months to a
year.[^phillips15] The sand of Californian beaches moves with the seasons, to the berm in summer and to the offshore
bar in winter.[^winant75] At Hasaki in Ibaraki Prefecture, Japan, sand moves offshore from winter to spring and
towards the shore in autumn.[^kuriyama02]

A shoreline measured just after a storm therefore does not tell whether the beach is shrinking in the long run. Sand
that has moved to the shallows offshore comes back. Sand lost through a difference in the longshore drift does not
come back, however long we wait.

### The shape a beach settles into: the equilibrium profile

When the same waves continue, the profile of the sea bed settles into a certain shape. This is called the
**equilibrium profile**. The profiles of many beaches are close to the following formula.[^dean91]

```math
h = A\,y^{2/3}
```

$`h`$ is the water depth and $`y`$ the distance from the shoreline. $`A`$ is set by the grain size; it is larger for
larger grains, and the sea bed is then steeper (trial calculation).

| Grain size | Depth 100 m offshore | Distance at which the depth is 5 m |
|---|---|---|
| 0.2 mm | 2.2 m | 350 m |
| 0.5 mm | 3.2 m | 190 m |
| 1 mm | 3.9 m | 140 m |

When sand is added to a beach and the new sand is finer than the original, it spreads into a gentler profile. The same
amount of sand then moves the shoreline forward only a little.

### There is a limit to the depth at which the bed changes

Even the usual waves move grains at a depth of 20 m ([section 2](#waves)). But as long as the two directions balance,
the height of the sea bed does not change. It changes visibly only where the water is shallower than a certain depth.
This depth is called the **closure depth**. A formula that estimates it from the high waves exceeded for only 12 hours
a year[^hallermeier81] gives 6 m if those waves are 3 m high with a period of 10 seconds, and 12 m if they are 6 m
high with 11 seconds (trial calculation). $`D`$ in [section 4](#shoreline) is this depth plus the height of the berm.

<a id="delta"></a>

## 6. Where a river meets the sea, sand falls first and the flow divides

![How sand settles at a river mouth, step by step, and how the shape of the mouth changes with river, waves and tide](../../figs/coastsed_delta_en.svg)

### Sand settles nearby, mud far away

When the water of a river enters the sea, it spreads sideways and suddenly slows down. Sand settles quickly and falls
just in front of the river mouth. Mud settles slowly and is carried offshore. To settle through 3 m of water, 0.2 mm
sand takes 2 minutes, and a clump of mud (taken to settle 0.5 mm per second) takes 1 hour and 40 minutes (trial
calculation).

### The river-mouth bar and the branching of the flow

The settled sand builds a shoal in front of the mouth (a **river-mouth bar**). When the shoal has risen close to the
water surface, the flow of the river divides and passes on both sides. The same happens again at the end of each
branch. This repetition produces a network of branching channels with land between them.[^wright77][^edmonds07] This
is a **delta**.

As a channel extends seaward, its path to the sea becomes longer and its slope gentler. In time the flow switches to a
shorter, steeper path and starts to build a new protrusion (a **lobe**) in another place. The Mississippi River delta
has grown while its lobe moved about once every thousand years.[^coleman98]

### River, waves and tide set the shape

The shape of a delta depends on which is strong: the sand carried by the river, the waves or the tide.[^galloway75]

| Strong | Shape | Example |
|---|---|---|
| river | juts out along the channels, with a ragged front | Mississippi River |
| waves | sand is spread to both sides, and the front becomes smooth | São Francisco River (Brazil) |
| tide | the mouth widens like a funnel, and bars line up with the flow | Ganges and Brahmaputra Rivers |

The strengths of the river and the waves can be compared through amounts of sand.[^nienhuis15]

```math
R = \frac{Q_r}{Q_w}
```

$`Q_r`$ is the amount of sand that the river delivers to the sea, and $`Q_w`$ the largest amount that the waves can
carry away to the two sides of the mouth (the maximum of the formula in [section 3](#longshore), added up for the two
sides). If $`R`$ is smaller than 1, the waves can spread all the sand of the river, and the front becomes smooth. If
it is larger than 1, sand is left over and the delta juts out along the channels. Only sand is counted, because mud
does not stay near the shore.

> **A calculation by hand.** A river delivers 50,000 m³ of sand a year to the sea. If the waves can carry at most
> 100,000 m³ a year to one side, $`R`$ = 50,000 ÷ (100,000 × 2) = 0.25, and the delta takes the shape made by waves.

The amount of mud changes the shape, too. Mud that has consolidated makes banks that resist erosion, so a small number
of long channels tends to extend seaward. The deltas of rivers rich in sand are said to tend towards a semicircular
fan with many short channels.[^orton93][^edmonds10]

<a id="tsunami"></a>

## 7. A tsunami scours the beach and carries sand inland

![Movement of sand as a tsunami rushes in, slows down inland and drains back](../../figs/coastsed_tsunami_en.svg)

The waves raised by the wind have periods of 10 to 20 seconds at most. The period of a tsunami is a few minutes to
about an hour. Its waves are far longer than the water is deep, so the water moves at the same speed down to the bed,
and the flow keeps one direction for many minutes ([primer on the shallow water equations](shallow_water.md)). Near
the coast it resembles a flood from the sea more than a wave.

- **Rushing in**: a fast, deep flow scours the beach and the dunes. The force with which a flow 3 m deep at 4 m/s
  pushes 0.2 mm sand is 100 times that needed to start motion (trial calculation). The sand travels in suspension
  rather than by rolling.
- **Slowing inland**: when the flow slows down, the sand settles. The layer of sand becomes thinner further inland. In
  the tsunami of the 2011 Tohoku earthquake, where the Sendai Plain was flooded for more than 2.5 km, layers of sand
  at least 5 mm thick reached only about 3 km from the coast. That is 57 to 76 % of the distance flooded.[^abe12]
- **Draining back**: a fast flow that has gathered in the low places scours the shore once more.

The layers of sand left behind (**tsunami deposits**) are a clue to how far the tsunamis of the past reached. The edge
of the sand layer lies short of the edge of the water, so taking the extent of the sand as the extent of the tsunami
underestimates it.

The amount of sand deposited on land is not set by the strength of the flow alone. It also depends on where there is
sand to erode, and how much.

In storm surges and high waves, too, sand is carried inland in the same way once the water goes over the dunes. This
lasts for several hours.

<a id="scenes"></a>

## 8. What plays the main part in which situation

| Situation | Main part | Length of time | What to look at |
|---|---|---|---|
| beach after a groin or a breakwater has been built | differences in the longshore drift | years to decades | advance and retreat of the shoreline, amount of sand |
| behind a detached breakwater | weakening of the waves | months to years | shape of the sand that piles up in the shadow |
| beach after a storm | return flow offshore, and waves that push towards the shore | hours to a year | width of the beach, offshore bar |
| coast that receives less sand from the river | decrease of the sand coming in | decades | retreat of the shoreline around the river mouth |
| new land at a river mouth | deposition of the sand and mud of the river, waves and tide | years to thousands of years | area of the land, number of channels, shape of the front |
| sand after a tsunami or a storm surge | entrainment by the fast flow, and settling inland | minutes to hours | thickness and extent of the sand layer |

Even for the same beach, "the shoreline in 10 years" and "how far the next storm will cut" are different problems. The
first question is answered with the differences in the longshore drift, the second with the movement between the shore
and deeper water.

<a id="numerics"></a>

## 9. What is difficult on a computer

**1. Waves are too short to be followed one by one.** Waves with a period of 8 seconds arrive 4 million times a year.
To compute the change of landforms over years, the waves have to be averaged instead of being followed one by one. The
imbalance of the to-and-fro movement and the swash at the water's edge then have to be supplied by formulas.

**2. The sand that stays is a small difference between large movements to and fro.** Compared with the sand that moves
to and fro, the sand left on balance is little. A slightly different coefficient is enough to switch the answer
between a beach that erodes and one that recovers.

**3. The surf zone is narrow.** It is tens to hundreds of metres wide. Computations divide the sea into small pieces.
When it is divided like a checkerboard, one of the squares is called a **cell** and all of them together the **grid**. A
coast goes on for kilometres, so a large area has to be computed on a grid fine enough to have several cells across the
surf zone.

**4. On a grid the shoreline becomes a staircase.** The amount of the longshore drift is set by the angle between the
waves and the shoreline. If the angle is read from the jagged edge of single cells, the directions scatter widely, and
ridges of sand grow that do not exist in reality.

**5. Average waves are not enough.** The longshore drift grows with the wave height to the power of 2.4, so a year
with waves of 0.5 m for one half and 1.5 m for the other moves 1.4 times as much sand as a year with the average of 1
m throughout (trial calculation). Mixing the days with high waves into an average underestimates the amount.

**6. Compressing time can change the answer.** Landforms change slowly, so each change is multiplied by several tens,
and a short computation of the water covers a long time ([primer on river sediment](river_sediment.md#numerics)).
Where the water itself changes, as with the tide or a storm, too large a factor changes the answer.

**7. At a river mouth, the flow of the river meets the waves.** The river flow makes the waves that run against it
higher and can even stop them. If the inside of this flow is treated in the same way as the surf zone of a beach,
impossible amounts of sand move at the river mouth.

**8. There are few records to compare with.** The height of the sand on the sea bed is difficult to measure during a
storm, and what remains is the shape of the bed before and after it. For a tsunami, too, only the layer of sand left
behind can be measured.

<a id="encflow"></a>

## 10. ENCflow computes the sand carried by waves and currents along three routes

ENCflow obtains the movement of sand on coasts and at river mouths along the following three routes. On every route,
the step that turns the difference between sand in and sand out into the height of the ground (the **ground
elevation**) is the same.

![From the deep-water waves, the sea bed and the river, along three routes, to the movement of sand and the change of the ground](../../figs/coastsed_step_en.svg)

| Route | Feature | Idea | Suited to |
|---|---|---|---|
| A, longshore drift formula | [`fn_wave`](geomorph.md#wave-driven-longshore-transport-fn_wave) | does not solve the waves. From the waves in deep water and the orientation of the shore, it sets the amount of sand along the shore with the formula of section 3 | around a groin, the front of a delta; months to years |
| B, solving the waves | [`fn_wavefield`](wavefield.md) and [`f_wfsed = 1`](geomorph.md#stirring-and-transport-by-the-coastal-wave-field-f_wfsed) | solves the refraction and breaking of the waves, and obtains the movement of sand from the currents they drive and the to-and-fro speed at the bed | storms, around breakwaters and harbours; hours to months |
| C, transport by the flow of water | [`f_fluvial = 1`](geomorph.md#bedload-f_fluvial) and [`f_suspend = 1`](geomorph.md#suspended-sediment-f_suspend) | solves the flow of rivers, tides and tsunamis, and carries rolling and suspended sand with [the same formulas as in rivers](river_sediment.md#encflow) | river mouths, tsunamis, storm surges |

A and B obtain the same movement of sand by different methods, so they cannot be used together (the run stops at the
start, so that the sand is not counted twice). C can be combined with A or with B. A delta with waves is a combination
of C and A, or of C and B.

On every route, a sea in which sand is to move is represented by ordinary cells filled with water up to the sea level.
In a sea covered by the sea mask (`fn_sw`), no sand moves ([how to represent the
sea](geomorph.md#representing-the-sea-and-where-sediment-goes-common-to-all-processes)).

### Symbols, settings and output

| Symbol on this page | Setting or output of ENCflow | Note |
|---|---|---|
| height of the waves in deep water $`H_0`$ | A: `wave_h0`, B: `wf_hm0` (m) | significant wave height ([addendum A.1](#words)) |
| period $`T`$ | A: `wave_t`, B: `wf_trep` (s) | for B, use the peak period divided by 1.1 |
| angle of the waves $`\alpha_0`$ | A: `wave_dir`, B: `wf_dir` (degrees) | the direction in which the waves **travel**, with 0 for east and 90 for north. On a coast with the sea to the south, waves that travel 10° to the west of north are 100 |
| coefficient $`K_2`$ | `wave_k2` (A) | default 0.34 |
| ratio of the breaking height to the depth | A: `wave_gamma`, B: `wf_gamma` | default 0.78 for both |
| waves that change from day to day | A: `wave_val`, B: `wf_val` | times are written in minutes |
| shoreline | the line on which the ground elevation `Z0001…` (`f_out_z = 1`) equals the sea level | the shoreline itself is not kept as a line |
| longshore drift $`Q`$ | B: with `f_wf_outdiag = 1`, add up the component along the shore from the shore seaward: `Qby…` and `Qsy…` (positive towards the south) if the coast runs north–south, `Qbx…` and `Qsx…` if it runs east–west | volume of the grains only. Divide by 0.6 for the volume including the pores |

### How the difficulties are dealt with

| Difficulty of section 9 | What ENCflow does | Explanation |
|---|---|---|
| 1, waves cannot be followed one by one | A leaves them to the formula. B solves the strength and the direction of the waves averaged over many of them. The imbalance of the to-and-fro movement is supplied with the coefficients `wfsed_facsk` and `wfsed_facas` | [the sand formulas of B](wavefield_models.md#8-action-on-sediment-f_wfsed) |
| 2, small difference | fit the coefficients to records of how the beach erodes and recovers | [how to fit the coefficients](wavefield.md#calibrating-beach-erosion-and-recovery) |
| 3, narrow surf zone | nothing is done about it. Use a grid with about 14 cells across the surf zone. In the trial calculation of the groin below, 7 cells give 30 % too little sand | — |
| 4, staircase shoreline | A reads the orientation of the shore from the depth smoothed over the length `wave_lsm`. B solves the waves and does not read the orientation of the shore | [how A reads the orientation](sediment.md#wave-driven-longshore-transport-fn_wave) |
| 5, days with high waves | give a time series of the waves. Its times are counted in the time of the landform (the default in A; `wf_clock = 1` in B) | — |
| 6, compressed time | compare runs with different `morfac` and look for a factor that does not change the answer | [acceleration](sediment.md#1-common-framework) |
| 7, river mouth | A leaves out of the surf zone the places where the velocity exceeds `wave_vmax`. B solves the change of the waves by the current with `f_wf_current = 1` | [change of the waves by currents](wavefield.md#change-of-waves-by-currents-f_wf_current) |
| 8, few records | for tsunamis there are examples compared with flume experiments. The profile of the beach and the shoreline have not yet been compared with surveys of real coasts | [verification and validation](../validation.md) |

### Choosing the settings

| Situation | Settings | Reason |
|---|---|---|
| amount of sand that piles up around a groin or a breakwater | A. `f_fluvial = 1`, `fluv_slope = 1`, `fn_wave`, `wave_lsm`, `f_repose = 1` | fast, because the waves are not solved. For amounts over months to years |
| profile of a beach cut by a storm | B. `fn_wavefield`, `wf_flow = 2`, `f_wfsed = 1`, `f_fluvial = 1`, `f_suspend = 1`. A strip one cell wide, perpendicular to the shore | solves the return flow offshore. If the coast is uniform, the profile alone is enough |
| a beach on which differences along the shore grow, such as bars, rip currents and collapsing cliffs | the same B with a width along the shore. The north and south sides are periodic for both the flow and the waves (`f_bc_n = f_bc_s = 4`, and 4 for the north and south of `wf_bc_side`) | water, sand and waves that leave in the south enter in the north, so the lateral sides do not change the results |
| waves, currents and sand around a breakwater | the same B, used in plan | solves the shadow of the waves and the currents in the shadow. The bending of the waves into the shadow (diffraction) is not included |
| land that forms at a river mouth | C. `f_fluvial = 1`, `fluv_bcfeed = 1`, `f_suspend = 1`, `f_bedfines = 1` (write `fines_la` too), `fluv_slope = 1`, `f_repose = 1`, `morfac`. Give the mud of the river with its concentration `inflow_cs` and its settling velocity `susp_wf` | the sand rolls and the mud is suspended. Sand that comes from upstream is needed, too. The pattern is in the [applications](geomorph_applications.md#2-river-mouth-deltas) |
| river mouth with waves | add A to C (`wave_vmax` is needed). Instead of `fluv_bcfeed = 1`, fix the amount of river sand (`fluv_bcfeed = 0` and `inflow_qb`), and keep the river bed on the land from being eroded with a soil depth of 0. To see the shadow of the waves and the stirring of mud by waves as well, add B instead of A | if as much sand as the flow can carry is fed in, more sand comes from the river the more the waves carry away from its mouth. A is light, but it carries mud in the same way as sand |
| sand carried by a tsunami or a storm surge | C. `f_fluvial = 1`, `fluv_slope = 1`, `f_suspend = 1`, `sed_rn`, `f_esform = 3` with `f_suspbeta = 1` (compute with `f_esform = 4` as well). `morfac` stays at 1 | the flow changes fast, so the landform alone is not sped up |

For **the surroundings of a groin** (A), start from the following settings. The land is in the north and the sea in
the south, and the offshore edge is the southern side. The groin is represented by high cells with a soil depth of
0 (`f_ztype = 1` with `fn_z`, `f_sdtype = 1` with `fn_sd`).

```
&list_sysparam
  fn_initial  = '-'        ! reads &list_initial below; without it there is no water in the sea
  fn_boundary = '-'        ! reads &list_bound_edge below; without it all four sides are walls
  fn_geomorph = '-'
  fn_wave     = '-'
  f_out_z     = 1          ! ground elevation
  …
/
&list_initial
  f_htype = 2              ! fill with water up to the sea level
  e0      = 0.0
/
&list_bound_edge
  f_bc_s = 2               ! offshore side: lets long waves out
/
&list_geomorph
  dt_geomorph = 1.0        ! interval at which the ground elevation is changed (s)
  morfac      = 40         ! speeds up the change of the landform 40 times
  f_fluvial   = 1          ! the longshore drift is added on top of this computation
  fluv_d50    = 0.0002     ! grain size of the sand (m)
  fluv_slope  = 1          ! gravity pulls the sand down the slope of the bed
  f_repose    = 1          ! collapses slopes that have become too steep
/
&list_wave
  wave_h0  = 1.0           ! height of the waves in deep water (m)
  wave_t   = 8.0           ! period (s)
  wave_dir = 100.0         ! direction of travel: 90 is north, 100 is 10 degrees west of it
  wave_lsm = 10.0          ! smoothing length of the depth (m) for the orientation of the shore. 2 cells
/
```

With these settings, a groin 120 m long was placed on the example beach (5 m grid, slope of the sea bed 1/40) and
exposed to the same waves for 2 days (trial calculation). The 2 days are time of the landform; what is computed is
1/40 of them, 72 minutes (`tt = 4320`). The amounts of sand are the differences from a run without the groin.

| Time | Sand piled up on the up-drift side | Sand lost on the down-drift side | Formula of section 3 |
|---|---|---|---|
| 0.5 days | 3,400 m³ | 3,300 m³ | 3,800 m³ |
| 1 day | 6,700 m³ | 6,600 m³ | 7,600 m³ |
| 2 days | 13,300 m³ | 12,900 m³ | 15,200 m³ |

- **The amount of sand comes to about 90 % of the formula.** The change in the height of the sea bed is also close to
  the theory of section 4: after 1 day, 100 m from the groin, the water has become 0.35 m shallower, against 0.39 m in
  theory.
- **The position of the shoreline does not agree.** After 1 day it has advanced by as much as 50 to 80 m within 20 m
  of the groin, but beyond that the sea bed only becomes shallower and the shoreline does not move. In theory (taking
  the 1.8 m moved by A as the height over which sand moves) it advances by 31 m at the groin and by 16 m at a distance
  of 100 m. The reason is that A has no computation that redistributes the sand from offshore up to the shoreline. To
  find the movement of the shoreline, divide the gain of sand per metre of shore by the height over which sand moves
  ($`D`$).
- **The amount changes with the number of cells in the surf zone.** The surf zone is 72 m wide. The 5 m grid, with 14
  cells in it, gave 90 % of the formula; a 10 m grid, with 7 cells, gave 70 %.
- **Do not read the heights cell by cell.** Ridges and troughs parallel to the shore grow even far from the groin,
  where nothing should change (about 1 m after 2 days). The 0.35 m above is an average across the surf zone.
- **Do not read the two lateral ends of the domain, either.** The lateral sides let no longshore drift through, so the
  up-drift end is eroded and sand piles up at the down-drift end. Keep the groin far from the ends.

For **the profile of a beach cut by a storm** (B), start from the following settings. West is offshore and east is
land, and the domain is a strip one cell wide, perpendicular to the shore.

```
&list_sysparam
  fn_initial   = '-'       ! reads &list_initial below
  fn_boundary  = '-'       ! reads &list_bound_edge below
  fn_geomorph  = '-'
  fn_wavefield = '-'
  f_out_z      = 1
  …
/
&list_geoinfo
  nx = 140                 ! 700 m from offshore to the land
  ny = 1                   ! computes the profile only
  dx = 5.0
  dy = 5.0
  …
/
&list_initial
  f_htype = 2
  e0      = 0.0
/
&list_bound_edge
  f_bc_w = 2               ! offshore side. The lateral sides are not written and stay walls
/
&list_geomorph
  morfac      = 5
  f_fluvial   = 1          ! rolling sand
  fluv_d50    = 0.0002
  fluv_bcfeed = 1          ! lets sand in and out at the offshore side, too
  f_suspend   = 1          ! suspended sand
  susp_d50    = 0.0002
  f_wfsed     = 1          ! the waves stir the sand, the currents they drive carry it
  wfsed_facsk = 0.1        ! coefficient of the push towards the shore. Fit it to records
  wfsed_facas = 0.1        ! the same (the second one)
/
&list_wavefield
  wf_bc_side = 1, 0, 2, 2  ! west, east, north and south sides. 1: waves enter, 2: the same coast continues
  wf_val(1:4,1) =     0, 3.0, 10.0, 0.0   ! time (min), height, period, direction (0 is towards the east)
  wf_val(1:4,2) =  1440, 3.0, 10.0, 0.0   ! the storm lasts 1 day
  wf_val(1:4,3) =  1441, 1.0,  8.0, 0.0   ! then the usual waves
  wf_val(1:4,4) = 15840, 1.0,  8.0, 0.0   ! for 10 days
  wf_clock = 1             ! counts the times in the time of the landform
  dt_wave  = 60            ! interval at which the waves are solved again (s)
  wf_flow  = 2             ! also solves the currents driven by the waves
/
```

When the storm waves act for 1 day and then the usual waves for 10 days on the profile of the example beach (depth
offshore 12 m, slope of the sea bed 1/40, slope at the water's edge 1/12), the result is as follows (trial
calculation). The days are time of the landform; what is computed is 1/5 of them (`tt = 190080`). The values are the
sand lost from the part shallower than 3 m (including the dry beach), per metre of shore.

| Coefficients of the push towards the shore (`wfsed_facsk` and `wfsed_facas`, both with the same value) | After the storm | After 10 days of usual waves |
|---|---|---|
| 0.05 | loss of 137 m³ | the loss goes on, to 215 m³ |
| 0.1 (default) | loss of 107 m³ | the loss goes on, to 138 m³ |
| 0.15 | loss of 75 m³ | recovers a little, to 60 m³ |
| 0.2 | loss of 43 m³ | recovers to the original amount |

- **The coefficients decide whether the sand comes back.** With the default of 0.1, sand goes on being lost under the
  usual waves, too. With 0.2, the loss in the storm falls to 40 %, and the original amount is back in 10 days. A real
  beach takes months to recover ([section 5](#profile)). Fit the coefficients to surveys of the coast in question,
  before and after a storm and during the recovery.
- **Only the amount comes back, not the shape.** Even with the coefficient 0.2, several ridges 1 to 2 m high remain on
  the sea bed within 120 m of the water's edge. Do not read the height of single cells; compare the amount of sand in
  an area of fixed size.
- **A step remains at the water's edge.** Cells are cut only up to the most landward one that the water reaches. The
  cell just above it is not cut at all. With the coefficient 0.1, the step is 3.4 m high after the storm and 5.8 m
  high 10 days later. Above sea level only 1 m³/m of sand is lost. On a real beach the step would collapse, and the
  waves running up would cut the beach above it, too. The loss of beaches and dunes and the retreat of the shoreline
  (7 m in this trial calculation) are therefore underestimated.
- **To look at the shape of the profile, make the strip one cell wide.** With a width of 4 cells, small differences
  between neighbouring cells grow along the shore. If the lateral sides are set to "the same coast continues" (`f_bc_n = 3`, `f_bc_s = 3`), they do not push back
  water that has started to come in, so water can keep entering through them, raise the level by several metres and stop
  the run. In a trial calculation of a storm with a wave height of 3 m and bumps of ±5 cm on the initial bed, the level
  rose by 18 m and the run stopped after a little more than 3 hours. With walls on the lateral sides (`f_bc_n = 0`,
  `f_bc_s = 0`; they are also walls when these lines are left out) the run goes on to its end, but in a strong storm a
  seaward flow forms along the walls and carries extra sand away. On a strip 4 cells wide the sand lost was 1.05 times that
  of a strip one cell wide in a storm with 2 m waves (1.3 times when the initial bed had bumps of ±5 cm), and 2.7 times in a
  storm with 3 m waves.
- **When the strip has a width, make the north and south sides periodic** (`f_bc_n = 4`, `f_bc_s = 4`, and 4 for the north and
  south of `wf_bc_side`). Water, sand and waves that leave in the south enter in the north. In the same two storms, the sand lost
  on a strip 4 cells wide was 1.01 times that of a strip one cell wide (1.04–1.05 times with bumps of ±5 cm). Add copies of the 3
  opposite rows at both ends of the grid data ([periodic lateral
  sides](wavefield.md#making-the-lateral-sides-periodic-f_bc--4)).
- **With the angle-of-repose avalanching (`f_repose = 1`), the step collapses.** It collapses until the slope to the
  next cell is 30°, and the sand above it is lost, too. With the coefficient 0.1, the amount of sand lost after the
  storm does not change, and 10 days later it only rises from 138 to 144 m³/m, but 32 m³/m of sand above sea level is
  gone after the 10 days and the shoreline has retreated by 26 m. Do not trust the shape of the few cells at the
  water's edge, though. With the coefficient 0.05, a pillar of sand one cell wide, rising 2.4 m above the sea, stood
  next to a hole 4.4 m deep at the end of the storm. The reason is that in a very shallow cell at the water's edge the
  sand becomes denser than the formulas allow ([restrictions of the coastal wave
  field](wavefield.md#waves-and-sediment)).
- **On the 5 m and the 2.5 m grid, the sand lost in the storm differs by only 1 %** (coefficient 0.1).
- **Read the messages at the end.** `suspended volume fraction exceeded 0.1` tells you that the sand became too dense
  in some cells. It does not appear in the runs of the table above. In a run in which it appears, do not read the
  landform at the water's edge. `… was limited to what the cell holds in N cell-steps` counts how often the sand
  leaving a very shallow cell was reduced to what the cell held. It appears a few times in the runs of the table
  above, too, but hardly changes the result (the height of the sea bed differs by 0.2 mm at most).
- **Do not read the cells next to the offshore edge.** Spurious sand piles up in the cells that touch the offshore
  side. Keep that side at a depth where the height of the sand changes little (12 m in the example).

For **the sand carried by a tsunami** (C), set the sand as follows. The settings of the flow are [the same as for a
flood by a tsunami](boundary.md), and the sea is represented by ordinary cells, not by the sea mask.

```
&list_sysparam
  fn_geomorph = '-'        ! reads &list_geomorph below
  f_out_z     = 1
  …                        ! the other settings are those of the tsunami flow
/
&list_geomorph
  f_fluvial  = 1           ! rolling sand. morfac is not written (it stays at 1)
  fluv_d50   = 0.0002
  fluv_slope = 1           ! makes grains roll more easily down a slope
  f_suspend  = 1           ! suspended sand
  susp_d50   = 0.0002
  f_esform   = 3           ! entrainment formula. Compute with 4 as well and look at the range
  f_suspbeta = 1           ! settling rate from the sand profile over the depth; goes with f_esform = 3
  sed_rn     = 0.012       ! grain roughness: leaves the drag of grass and houses out of the force
  f_repose   = 1
/
```

The soil depth (`sd0`, or `f_sdtype = 1` with `fn_sd`) tells where there is sand to erode. Set it to 0 on roads
and levees.

### Seeing it in examples

![A delta without waves compared with a delta under oblique waves](../../../examples/delta/en/figs/wave_cmp.webp)

*Example in which oblique waves are added to the delta of the same river (stage 4 of
[examples/delta](../../../examples/delta/en/README.md)). Left: without waves. Right: with waves (A). Middle: for
reference, a run without the length over which the depth is smoothed to read the orientation of the shore
(`wave_lsm`). In the right panel, a spit grows straight on the northern side of the river mouth (its outer part is mud alone). The
front of the sand platform is a straight line almost parallel to the crests of the waves; at the time shown (1,500
hours) the sand pushed out by the main channel of the river protrudes about 50 m beyond it at the mouth. Whether a spit
forms depends on a term of ENCflow's own that smooths small irregularities (`wave_bslp`, on by default). The narrow
ridges offshore are an apparent pattern: they appear because the formula for the shore is also applied to the mud that
has settled offshore ([notes of the example](../../../examples/delta/en/README.md#notes)).*

| Example | When something is changed | What it shows |
|---|---|---|
| delta under oblique waves (stage 4 of [delta](../../../examples/delta/en/README.md)) | **A case with a difference.** When waves are added, the front becomes a straight line almost parallel to the crests of the waves, and a spit grows on the side towards which they travel (its outer part is mud alone). The land becomes 1.2 times as large (the gain is muddy land) | the waves can carry 10 times as much as the river delivers ($`R`$ = 0.1), so the sand is spread to both sides |
| the same waves computed with A and with B (stage 5 of [delta](../../../examples/delta/en/README.md)) | **A case with a difference.** The area of the land with B is 29 % of that with A. Switching off the swash-zone transport in B reduces it further, to about 70 % | compared with the computation without waves, the land is 1.2 times as large with A and a third as large with B. A carries mud along the shore in the same way as sand and fills the shallows; B stirs the mud and keeps it from settling. The choice of the formulas changes the area of the land by a factor of more than 3 |
| delta of a river rich in mud (stage 2 of [delta](../../../examples/delta/en/README.md)) | **A case with a difference in part.** With more mud, the channels of the river become narrower and deeper (two channels 60-90 m wide and 0.4-0.5 m deep against one 58 m wide and 0.85 m deep), and finger-like protrusions line the edge under water. The raggedness of the edge of the land does not change (0.21 and 0.22, the irregularity of the edge divided by its mean size) | only the channels and the edge under water change in the direction described in section 6. The bird-foot shape of the Mississippi River does not appear |
| delta with a tide, computed with acceleration (stage 7 of [delta](../../../examples/delta/en/README.md)) | **A case with a difference in part.** When `morfac` is lowered from 240 to 120 and 60, the amount of sediment deposited changes by less than 1 %. The flats that appear at low tide grow by a fifth (42, 47 and 51 thousand m²). The course of the river water differs from run to run | the amount deposited can be read even with a factor of 240. Allow for an error of about 20 % in the area of the flats. The position of the channels does not settle on one answer when the factor is lowered, so do not read it |
| tsunami and a coastal levee ([tsunami_deposit](../../../examples/tsunami_deposit/en/README.md)) | **A case with a difference.** A levee 6.2 m high reduces the sand left on the lowland to 18 %. When the settings of the sand are changed, the amount of sand varies by a factor of more than 3, but the share left with the levee stays between 14 and 21 % | the ratio with and without a measure can be stated with more confidence than the amount of sand itself |
| tsunami flume experiments ([tsunami_dune](../../../examples/tsunami_dune/en/README.md)) | Compared with experiments. With `f_esform = 2`, the amount of sand carried inland is 0.6 to 1.1 times the measured one, it settles 5.4 m too far inland on average, and the concentration of sand in the water is 40 % of the measured one or less. With `f_suspbeta = 1` and `f_esform = 3` together, the concentration becomes 0.9 to 1.0 times the measured one, but the amount is 1.5 to 2.6 times in 6 of the 9 experiments | no setting has been found that matches the amount, the position and the concentration all together |

### Limits that remain with this computation

- **A moves only the sand where the water is shallower than the depth at which the waves break.** On the example beach
  this is a height of 1.8 m, about a quarter of the $`D`$ (8 m) of section 4, so for the same amount of sand the sea
  bed within it rises and falls about 4 times as fast as in reality. The shoreline moves only right beside the groin,
  as in the trial calculation above. Compare amounts of sand (m³), not heights or distances.
- **A does not compute the movement between the shore and deeper water.** Neither the erosion by a storm nor the berm
  appears. The shadow of the waves is set only by the direction from which they come; the waves that bend into the
  shadow are not included.
- **The answer of B is set by the coefficients of the push towards the shore.** Before they have been fitted to
  records, a run cannot tell whether a beach will stay or disappear.
- **B does not solve the bending of the waves into the shadow (diffraction), either.** The blurred edge of the shadow
  behind a breakwater is a numerical error ([representing waves](wavefield.md#representing-waves-and-the-domain)).
- **B does not solve the swash at the water's edge.** `f_wfswash = 1` adds one formula for it, but it acts only in the
  cells right next to the shoreline ([swash-zone transport](wavefield.md#swash-zone-transport-f_wfswash)).
- **There is only one grain size.** Tsunami sand that becomes finer further inland, or coarse grains that gather at
  the water's edge, cannot be represented.
- **It has not yet been compared with surveys of the shoreline or the profile of real coasts.** The comparisons made
  are with theoretical formulas and flume experiments.

<a id="limits"></a>

## 11. Limits of this kind of computation

As long as the computation uses a flow averaged over the depth and averaged waves, the following cannot be
represented.

- **Deep scour at the tip of a groin or at the foot of a sea wall.** It is made by a three-dimensional flow in which
  the water swirls and dives (the same as around the bridge piers in [Bars, meanders, banks and
  levees](river_banks.md#limits)).
- **Sand carried by the wind.** Sand blown from the beach to the dunes belongs to a separate budget. In computations
  over many years, estimate it separately and subtract it as sand going out.
- **Erosion of rock cliffs.** How fast the waves batter rock and bring it down cannot be obtained from formulas for
  the movement of sand.
- **Deposited mud that is compacted by its own weight and sinks.** The ground of a delta can go on sinking after it
  has been deposited.
- **The difference in weight between river water and sea water.** The flow in which the light river water spreads over
  the sea at a river mouth needs a computation with two layers, one above the other.
- **The position of the shoreline decades from now.** The longshore drift is set by the height and the direction of
  the waves to come. The result is not a forecast but a value for the waves that were given. Give several series of
  past waves and show the range.

<a id="summary"></a>

## 12. Summary

- A beach grows and shrinks with **the sand that comes in and goes out**. If less sand comes in, the shoreline
  retreats even if nothing else changes.
- **Waves stir the sand, and currents carry it.** Oblique waves carry sand along the shore. The amount grows with the
  wave height to the power of 2.4.
- The shoreline moves where the longshore drift **differs from place to place**. A groin piles up sand on the up-drift
  side and starves the down-drift side.
- Sand that a storm has moved offshore comes back over months. **Sand lost through the longshore drift does not come
  back.**
- At a river mouth, sand falls first and forms a shoal, and the flow divides. The shape of a delta changes with **the
  relative strengths of river, waves and tide**.
- A tsunami scours the beach within minutes and carries sand far inland. **The edge of the sand layer lies short of
  the edge of the water**.
- ENCflow has three routes: the longshore drift formula (`fn_wave`), solving the waves (`fn_wavefield` and `f_wfsed`),
  and transport by the flow of water (`f_fluvial` and `f_suspend`).

[Back to the figure of section 1](#forms) · [Guide map (from the phenomenon to the features)](geomorph_guide.md) ·
[Sediment and landform chapter](geomorph.md) · [Coastal wave field](wavefield.md) · [Applications by
phenomenon](geomorph_applications.md) · [Example delta](../../../examples/delta/en/README.md) · [Example
tsunami_deposit](../../../examples/tsunami_deposit/en/README.md)

---

<a id="words"></a>

## Addendum: similar words sorted out

### A.1 Values that represent the height and the period of waves

Waves at sea vary in height and in period. The highest third of the waves is picked out, and the mean of their heights
is called the **significant wave height**. $`H_{m0}`$, which is obtained from the distribution of the strength of the
waves, has nearly the same value in deep water. When observations and forecasts of the sea speak of "the wave height",
they usually mean the significant wave height. The highest wave can be nearly twice as high.

| Name of the period | Meaning |
|---|---|
| significant wave period | mean period of the waves picked out for the significant wave height |
| peak period $`T_p`$ | the period at which most of the strength of the waves is concentrated |
| energy period $`T_{m-1,0}`$ | mean weighted by the strength of the waves; for waves of the usual form, about 0.9 times the peak period |

### A.2 The direction of waves

The "wave direction" of observations and forecasts is the direction the waves **come from**. A "southerly wave" comes
from the south and travels north. In the settings of a computation, the direction of **travel** is often written
instead, and ENCflow does so, too. If the two are mixed up, the sand moves the opposite way.

### A.3 Four currents near the shore

| Word | Meaning |
|---|---|
| longshore current | a current along the shore, driven by oblique waves |
| undertow (return flow) | water that the waves have pushed to the shore and that returns offshore close to the bed; found everywhere along the shore |
| rip current | a narrow, fast flow offshore; it gathers at the gaps of a bar, for example |
| tidal current | a current that changes direction with the rise and fall of the tide |

### A.4 Longshore drift and cross-shore transport

Sand that moves along the shore is longshore drift, and sand that moves between the shore and deeper water is
cross-shore transport. Differences in the longshore drift make the changes of the shoreline that go on for years, and
cross-shore transport makes the changes of storms and seasons. The word "drift" is used both for the moving sand
itself and for the amount that moves in a year.

### A.5 Names of bodies of sand

| Word | Where it is |
|---|---|
| longshore bar | an underwater ridge parallel to the shore |
| berm | a step above the water's edge |
| spit | a long, narrow body of sand that extends from the land into the sea |
| tombolo | sand that has piled up behind an island or a detached breakwater and joined it to the shore |
| river-mouth bar | a shoal of sand in front of a river mouth; a body of sand that closes the river off from the sea is called by the same name |

### A.6 Names of the parts of a beach

| Word | Range |
|---|---|
| surf zone | from where the waves start to break to the water's edge |
| swash zone | where the waves run up and down; wet and dry in turn |
| foreshore | from the water's edge at low tide to the height that the waves usually reach |
| backshore | landward of the foreshore; the waves reach it only in storms |

### A.7 The depth at which sand starts to move, and the closure depth

The "depth at which sand starts to move" of [section 2](#waves) is the depth at which the grains begin to move; on the
example beach it is 21 m even for the usual waves. The "closure depth" of [section 5](#profile) is the limit down to
which the height of the sea bed changes visibly; it is 6 m. The latter is the one used to compute the shoreline. A
"limiting depth of movement" (in Japanese *idō genkai suishin*) can mean the former or the latter depending on the
publication, so check which of the two is meant.

### A.8 Tsunamis, storm surges and high waves

| Word | What causes it | How long it lasts |
|---|---|---|
| high waves | waves raised by the wind have become high | about 10 seconds for one wave; they go on as long as the storm |
| storm surge | low air pressure and strong wind raise the sea surface itself | several hours |
| tsunami | movement of the sea floor, or sediment that has collapsed, sets the whole body of sea water in motion | a few minutes to 1 hour for one wave |

### A.9 Terms on this page and in the documents of ENCflow

| On this page | In the documents and settings of ENCflow |
|---|---|
| height of the waves in deep water $`H_0`$ | offshore significant wave height `wave_h0`, `wf_hm0` |
| coefficients of the push towards the shore | skewness coefficient `wfsed_facsk`, asymmetry coefficient `wfsed_facas` |
| currents driven by the waves | wave-driven flow `wf_flow` |
| orientation of the shore | shoreline orientation |
| shadow of the waves | shadow, exposure 0 |
| ratio $`R`$ of the strengths of river and waves | $`Q_r/Q_w`$. There is no setting or output for it; obtain it by hand from the values given |

## References

[^mlit06]: Coast Office, River Bureau, Ministry of Land, Infrastructure, Transport and Tourism, Japan (2006): Present state and problems of coastal erosion. Material 2 of the technical panel on coastal protection (in Japanese). <https://www.mlit.go.jp/river/shinngikai_blog/past_shinngikai/kaigandukuri/gijutsu-kondan/shinshoku/shiryou02.pdf> (5,059 ha in the roughly 70 years from the middle of the Meiji era to 1978, 2,395 ha in the roughly 15 years to 1992; list of the main causes)
[^soulsby97]: Soulsby, R. L. (1997): *Dynamics of Marine Sands: A Manual for Practical Applications*. Thomas Telford, London. (threshold of motion of sand, and formulas for the force with which waves and currents push the bed)
[^am06]: Ashton, A. D. and Murray, A. B. (2006): High-angle wave instability and emergent shoreline shapes: 1. Modeling of sand waves, flying spits, and capes. *Journal of Geophysical Research*, 111, F04011. doi:10.1029/2005JF000422. (the CERC formula written with the waves in deep water, and the angle at which bulges grow)
[^lh70]: Longuet-Higgins, M. S. (1970): Longshore currents generated by obliquely incident sea waves: 1. *Journal of Geophysical Research*, 75(33), 6778–6789. doi:10.1029/JC075i033p06778. (from the abstract)
[^lhs64]: Longuet-Higgins, M. S. and Stewart, R. W. (1964): Radiation stresses in water waves; a physical discussion, with applications. *Deep-Sea Research*, 11, 529–562.
[^ki70]: Komar, P. D. and Inman, D. L. (1970): Longshore sand transport on beaches. *Journal of Geophysical Research*, 75(30), 5914–5927.
[^galvin72]: Galvin, C. J. (1972): A gross longshore transport rate formula. *Proceedings of the 13th International Conference on Coastal Engineering*, 953–970. doi:10.9753/icce.v13.47. ("Typical rates for oceanfront beaches range from 10⁵ to 10⁶ yd³/yr"; volume including about 40 % of pores)
[^larson87]: Larson, M., Hanson, H. and Kraus, N. C. (1987): Analytical solutions of the one-line model of shoreline change. *Technical Report* CERC-87-15, US Army Corps of Engineers. (the solution for a groin that stops the sand is eq. (64); the time at which the sand reaches the tip is eq. (66))
[^phillips15]: Phillips, M. S., Turner, I. L., Cox, R. J., Splinter, K. D. and Harley, M. D. (2015): Bringing back the sand: beach recovery following storm erosion. *NSW Coastal Conference 2015*. <https://www.coastalconference.com/2015/papers2015/Matthew%20Phillips%20Full%20Paper.pdf> (loss of width 20–32 m in one series of storms, recovery 0.05–0.15 m/day)
[^winant75]: Winant, C. D., Inman, D. L. and Nordstrom, C. E. (1975): Description of seasonal beach changes using empirical eigenfunctions. *Journal of Geophysical Research*, 80(15), 1979–1986. doi:10.1029/JC080i015p01979. (from the abstract)
[^kuriyama02]: Kuriyama, Y. (2002): Medium-term bar behavior and associated sediment transport at Hasaki, Japan. *Journal of Geophysical Research*, 107(C9), 3132. doi:10.1029/2001JC000899. (from the abstract)
[^dean91]: Dean, R. G. (1991): Equilibrium beach profiles: characteristics and applications. *Journal of Coastal Research*, 7(1), 53–84.
[^hallermeier81]: Hallermeier, R. J. (1981): A profile zonation for seasonal sand beaches from wave climate. *Coastal Engineering*, 4, 253–277. doi:10.1016/0378-3839(80)90022-8. (formula as given under "Closure depth" in the Coastal Wiki; the original paper was not checked)
[^wright77]: Wright, L. D. (1977): Sediment transport and deposition at river mouths: a synthesis. *Geological Society of America Bulletin*, 88, 857–868.
[^edmonds07]: Edmonds, D. A. and Slingerland, R. L. (2007): Mechanics of river mouth bar formation: implications for the morphodynamics of delta distributary networks. *Journal of Geophysical Research*, 112, F02034. doi:10.1029/2006JF000574. (from the abstract)
[^coleman98]: Coleman, J. M., Roberts, H. H. and Stone, G. W. (1998): Mississippi River delta: an overview. *Journal of Coastal Research*, 14(3), 698–716.
[^galloway75]: Galloway, W. E. (1975): Process framework for describing the morphologic and stratigraphic evolution of deltaic depositional systems. In: *Deltas: Models for Exploration*, Houston Geological Society, 87–98.
[^nienhuis15]: Nienhuis, J. H., Ashton, A. D. and Giosan, L. (2015): What makes a delta wave-dominated? *Geology*, 43(6), 511–514. doi:10.1130/G36518.1.
[^orton93]: Orton, G. J. and Reading, H. G. (1993): Variability of deltaic processes in terms of sediment supply, with particular emphasis on grain size. *Sedimentology*, 40, 475–512.
[^edmonds10]: Edmonds, D. A. and Slingerland, R. L. (2010): Significant effect of sediment cohesion on delta morphology. *Nature Geoscience*, 3, 105–109. doi:10.1038/ngeo730.
[^abe12]: Abe, T., Goto, K. and Sugawara, D. (2012): Relationship between the maximum extent of tsunami sand and the inundation limit of the 2011 Tohoku-oki tsunami on the Sendai Plain, Japan. *Sedimentary Geology*, 282, 142–150. doi:10.1016/j.sedgeo.2012.05.004.
