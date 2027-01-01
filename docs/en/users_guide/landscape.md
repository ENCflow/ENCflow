# Erosion of slopes and landforms over long times (primer on landscape evolution)

> English mirror of docs/users_guide/landscape.md. The Japanese file is the master copy.

[Back to the sediment and landform chapter](geomorph.md) | [Back to the user's guide index](../users_guide.md) | [Guide map (from the phenomenon to the features)](geomorph_guide.md) | [River sediment and bed change](river_sediment.md)

**"Why are hills round when mountains are sharp? How do valleys form?" We look for the answers in the difference
between the rate of uplift and the rate of erosion.**

This page is a primer for people who want to compute the soil washed away by rain, or the changing shape of cliffs,
valleys and mountains. Fields lose soil in every heavy rain, channels are carved into slopes of volcanic ash, the edge
of a plateau moves back: such changes take anything from a single rainfall to millions of years, and all of them are
part of one stream, in which rock turns into soil and the soil is carried downhill. The page explains in order what
words such as "weathering", "creep", "rill", "incision" and "balance" refer to, where each of them matters, and how
each is handled on a computer. At the end we look at how ENCflow computes them.

How much of the rain runs over the ground is explained in the [primer on rainfall-runoff](runoff_guide.md), the
conditions under which sand and gravel move on the bed of a river in the [primer on river
sediment](river_sediment.md), and wet slopes that collapse as a mass in the [primer on slope failures and debris
flows](debris_flow.md). How to write the settings is described in the [sediment and landform
chapter](geomorph.md#hillslope-creep-f_creep), and the equations and the basis of the default values in the
[explanation of sediment transport](sediment.md#2-hillslope-creep-f_creep).

If you are in a hurry, [the figure of section 1](#balance), the section on the process you are interested in
([rain](#rain), [creep](#creep), [valleys](#valley), [rivers and rock](#bedrock)) and [section 10](#encflow) are
enough.

**Contents**

1. [Landforms follow the difference between uplift and erosion](#1-landforms-follow-the-difference-between-uplift-and-erosion)
2. [Rain knocks grains loose, gathers into flow and carries soil away](#2-rain-knocks-grains-loose-gathers-into-flow-and-carries-soil-away)
3. [Soil moves slowly downhill even without flowing water](#3-soil-moves-slowly-downhill-even-without-flowing-water)
4. [Rock turns into soil, and a balance sets the soil thickness](#4-rock-turns-into-soil-and-a-balance-sets-the-soil-thickness)
5. [Valleys grow where water gathers](#5-valleys-grow-where-water-gathers)
6. [A river cuts rock with its gravel](#6-a-river-cuts-rock-with-its-gravel)
7. [Cliffs retreat, limestone dissolves](#7-cliffs-retreat-limestone-dissolves)
8. [The leading process in each situation](#8-the-leading-process-in-each-situation)
9. [What is difficult on a computer](#9-what-is-difficult-on-a-computer)
10. [ENCflow adds up the processes and speeds up only the clock of the ground](#10-encflow-adds-up-the-processes-and-speeds-up-only-the-clock-of-the-ground)
11. [Limits of this kind of computation](#11-limits-of-this-kind-of-computation)
12. [Summary](#12-summary)
- [Addendum: similar words sorted out](#addendum-similar-words-sorted-out)

<a id="balance"></a>

## 1. Landforms follow the difference between uplift and erosion

A mountain looks motionless, but its rock keeps rising from below while it is being worn away from above.

![The eight processes that move the ground, and a comparison of their rates](../../figs/landscape_overview_en.svg)

The height of the ground changes by addition and subtraction.

```math
\frac{\partial z}{\partial t} = U - E
```

$`z`$ is the height of the ground, and $`\partial z/\partial t`$ on the left is the rate at which it changes. $`U`$ is
the rate at which the ground rises from below (**uplift**), and $`E`$ the rate at which the surface is worn away
(**erosion**). Where eroded soil settles, the rate of deposition is added.

- If $`U`$ is larger, the ground becomes higher.
- If $`E`$ is larger, it becomes lower.
- If the two are equal, the height and the shape stay the same although the rock keeps being replaced. This page calls
  this state **balance**.

The steeper a slope, the faster it is eroded. A mountain that has been uplifted is eroded faster as it becomes
steeper, and in time it approaches the balance. What decides the shape of mountains and hills is **how steep they have
to be for erosion to remove all that is uplifted**.

### How fast is it?

| Rate of what | Change of height in 1 year (mm) | In 1 million years |
|---|---|---|
| Uplift in Japan (last 100,000 years)[^hataya03] | from 0.2 or less in some areas to about 3 in the Hida Mountains | up to about 3 km |
| Erosion of high mountains[^montgomery07] | 0.1–10 and more | 100 m–10 km |
| Erosion of soil-covered hills[^montgomery07] | 0.001–1 | 1 m–1 km |
| Erosion of old, flat continents[^montgomery07] | less than 0.0001 to 0.01 | 10 cm–10 m |
| Limestone dissolving[^gabrovsek09] | 0.02–0.1 | 20–100 m |
| Rock turning into soil[^montgomery07] | 0.017 (median) | 17 m |
| Erosion of grassland and woodland[^montgomery07] | 0.013 (median) | 13 m |
| Erosion of ploughed fields[^montgomery07] | 1.5 (median) | 1.5 km |

1 mm per year makes 1 km in a million years. The erosion rates measured in 1,149 river basins around the world have a
median of 0.05 mm per year.[^portenga11] The Hida Mountains rise more than 50 times as fast.

### The eight processes that move the ground

| Number in the figure | Process | What moves the ground | Section |
|---|---|---|---|
| 1 | uplift | forces deep underground | this section |
| 2 | weathering | water, frost and living things turn rock into soil | [4](#soil) |
| 3 | creep | weight: the soil moves downhill little by little | [3](#creep) |
| 4 | erosion by rain | raindrops, and the thin water flowing over the ground | [2](#rain) |
| 5 | growth of valleys | water that has gathered | [5](#valley) |
| 6 | incision | the gravel of a river strikes the rock | [6](#bedrock) |
| 7 | retreat of cliffs | weight: rock that has lost its support falls | [7](#cliff) |
| 8 | dissolution | water dissolves the rock | [7](#cliff) |

This page uses the following hill as its example. The values are for explanation and do not describe a real place.

> **The example hill**: a hill covered with soil, 50 m from the ridge to the valley. The valley floor keeps falling at
> a rate of 20 mm in 1,000 years. Seen from the valley floor, this is the same as a hill rising at that rate.

<a id="rain"></a>

## 2. Rain knocks grains loose, gathers into flow and carries soil away

### The work of the water changes down the slope

![The four zones of raindrop splash, sheet flow, rills and gullies, and the force of the flow on the ground](../../figs/landscape_rain_en.svg)

| Zone | What moves the soil | The mark it leaves |
|---|---|---|
| Raindrop splash | raindrops knock grains of soil loose; on a slope, more of them fly downhill than uphill | hardly visible |
| Sheet flow | a flow a few mm deep carries the loosened grains; it is still too weak to cut the ground | the surface is lowered evenly |
| **Rills** | the flow gathers in narrow channels and starts to cut their beds | channels that ploughing erases |
| **Gullies** | rills join and cut deep | valleys that ploughing cannot erase |

### Two reasons why water starts to run over the ground

- **Rain falls faster than it can soak in.**[^horton45] This happens on hardened fields and on slopes covered with
  fine volcanic ash. In heavy rain, water runs anywhere on the slope.
- **The soil is already full of water.**[^dunne70] In low ground near a valley and in hollows of a slope, the
  groundwater rises to the surface. Even light rain then runs off without soaking in.

On slopes covered with grass or trees, nearly all the rain soaks in. Observations in a small basin in the
north-eastern USA showed that much of the water that reaches the river in heavy rain comes from a narrow area beside
the river, where water runs for the second reason.[^dunne70] Which of the two reasons makes the water run decides
where the soil is eroded.

### Near the ridge, the flow cannot cut the ground

The force of the flow on the ground is $`\tau = \rho g h S`$ ($`\rho`$ is the density of water, $`g`$ the strength of
gravity, $`h`$ the water depth and $`S`$ the slope). Suppose that 50 mm of rain falls in 1 hour on a bare slope of
0.2, that 10 mm soaks in, and that the remaining 40 mm runs off. At 50 m from the ridge, this gives the following
(trial calculation; roughness coefficient $`n`$ = 0.05).

| How the water flows | Water depth | Force on the ground |
|---|---|---|
| spread evenly and thinly | 3.0 mm | 5.9 Pa |
| 10 times as much water, gathered in a rill | 12 mm | 23 Pa |

If the soil starts to move at 3 Pa (an assumed value), evenly spread water cannot move the soil within 16 m of the
ridge. This is why a strip without rills remains along the ridge.[^horton45]

There, it is the raindrops that move the soil. A raindrop 2 mm across falls at 6.5 m per second.[^gunn49] Rain of 50
mm per hour gives about 0.3 J of energy to every 1 m² of the ground each second. The flow on this slope gives the same
energy at a point 13 m down from the ridge (trial calculation).

**Water that has gathered cuts harder than water spread thinly.** Water gathers where the ground has been cut a little
and cuts it further, so a rill, once it has formed, keeps growing.

### Plants are the best protection

Grass and fallen leaves catch the raindrops and slow the flow, and roots hold the soil together. If the soil loss of
bare ground is 1, that of grassland is about 1/100 and that of forest about 1/1,000.[^fao96]

Ploughed fields lose 1.5 mm of soil per year, 90 times as much as is newly made from rock (medians in the table of
section 1). 1 mm of soil on 1 ha is 10 m³, or about 13 t. Making the 15 cm of soil lost in 100 years anew from rock
takes 9,000 years.

<a id="creep"></a>

## 3. Soil moves slowly downhill even without flowing water

### Up at right angles, straight down

![How soil moves downhill little by little, how a step becomes round, and a section through a hill](../../figs/landscape_creep_en.svg)

On slopes covered with grass or trees, water hardly ever flows over the ground. Even so, the soil moves downhill. Soil
that swells, because it freezes or takes up water, rises at right angles to the slope; when it shrinks, it settles
straight down. Each time, the grains end up a little further downhill. The soil dug up by moles and earthworms, and
the soil torn up by the roots of falling trees, also drops mostly on the downhill side. This slow movement is called
**creep**.

On gentle slopes, the amount that moves is proportional to the slope.[^culling60]

```math
q = D\,S
```

$`q`$ is the amount of soil that crosses a line 1 m wide in 1 year (m³/yr/m), and $`S`$ is the slope. $`D`$ is a
coefficient that differs from place to place, 0.001 to 0.05 m² per year.[^fernandes97] If $`D`$ is 0.005 m²/yr, 1 L of
soil per year crosses a width of 1 m on a slope of 0.2.

### Corners become round

Creep carries much soil where the ground is steep and little where it is gentle. It therefore **rounds off corners**.
A step 5 m high becomes gentler as follows (panel (b) of the figure; $`D`$ = 0.005 m²/yr).

| Time since the step formed | Slope at the steepest point |
|---|---|
| 1,000 years | 0.63 |
| 10,000 years | 0.20 |
| 100,000 years | 0.063 |

The slope of 0.63 after 1,000 years is steeper than the limiting slope (about 0.6) described just below. On such steep
ground the soil moves faster than the proportional formula says, so a real step becomes gentle sooner.

Old shore steps cut by waves and steps made by faults become round in good agreement with this calculation, which
gives a clue to their age.[^hanks84] The shape, however, tells only the product of $`D`$ and the number of years. One
of the two has to be known from another source.

### Why hills are round and mountains are sharp

For the example hill to follow the valley floor without changing its shape, all the soil that leaves the slope above,
$`E\,x`$, has to pass the point at the distance $`x`$ from the ridge. To carry more soil further from the ridge, the
slope has to be steeper further from the ridge.

```math
S = \frac{E\,x}{D}
```

The section is therefore round and becomes steeper little by little away from the ridge. In the example hill, the
slope at the foot is 0.2 and the ridge is 5 m high (panel (c) of the figure; $`D`$ = 0.005 m²/yr).

As the slope becomes steeper, the moving soil increases much faster than in proportion, and close to a certain slope
it runs down as if collapsing.[^roering99] Slopes steeper than that hardly ever form. Taking 0.6 (about 31°) as this
limiting slope, we compare where it is reached (trial calculation).

| Erosion rate $`E`$ | Where the slope reaches 0.6 | What it looks like |
|---|---|---|
| 20 mm in 1,000 years (the example hill) | 150 m from the ridge | round down to the foot |
| 1 mm in 1 year (a high mountain) | 3 m from the ridge | only the top of the ridge is round; the rest is straight and steep |

**Hills are round and mountains are sharp because they are eroded at different rates.**

### Hills are slow to change

When the rate at which the valley floor falls has changed, the time until the shape of the hill is in balance again is
roughly the square of the length of the slope divided by $`D`$.[^fernandes97] For the example hill, it is about
200,000 years (taken as $`4L^2/(\pi^2 D)`$, where $`L`$ is the length from the ridge to the valley). The shape of a
hill today may therefore keep traces of a climate or a depth of the valley different from those of today.

<a id="soil"></a>

## 4. Rock turns into soil, and a balance sets the soil thickness

![Soil thickness and the rate at which soil forms; the thickness in balance](../../figs/landscape_soil_en.svg)

Soil forms as water, frost, roots and living things break down the rock below little by little. This is called
**weathering**. The thicker the soil, the weaker the changes that reach the rock, and the slower new soil
forms.[^heimsath97]

```math
P = P_0\,e^{-H/H_*}
```

$`P`$ is the rate at which soil forms, $`H`$ the soil thickness, and $`P_0`$ the rate on bare rock. Each time the
thickness grows by $`H_*`$, the rate is divided by 2.7.

Where the soil becomes thinner, new soil forms faster; where it becomes thicker, more slowly. The thickness of the
soil therefore settles **where soil forms as fast as it is lost**. With $`P_0`$ of 50 mm in 1,000 years and $`H_*`$ of
0.5 m, the result is as follows.

| Erosion rate (in 1,000 years) | Soil thickness in balance |
|---|---|
| 5 mm | 1.15 m |
| 20 mm (the example hill) | 0.46 m |
| 40 mm | 0.11 m |
| 50 mm or more | no soil remains, and the rock is exposed |

**Rock is visible on steep mountains because they are eroded faster than soil can form.** Once the soil is gone, creep
has nothing left to carry. From then on, the rate is set by how fast the rock turns into soil, or by the forces that
break the rock itself (sections 6 and 7).

<a id="valley"></a>

## 5. Valleys grow where water gathers

### Digging and filling

![Water that digs a valley, and creep that fills it. The strength of the creep decides whether there are valleys](../../figs/landscape_valley_en.svg)

A hollow collects the water of its surroundings. Water that has gathered cuts hard, so the hollow becomes deeper and
collects water from a still wider area. Creep, on the other hand, drops the soil of the surroundings into the hollow
and fills it.

- A small hollow collects little water, and the soil around it arrives quickly, so it **fills up**.
- A large hollow collects much water, and the soil takes a long time to arrive, so it **grows into a valley**.

The size that separates the two is set by the ratio of the rate at which water digs to the rate at which creep fills,
and the spacing of the valleys is proportional to this size.[^perron09] Panel (b) of the figure shows the same
mountain computed with a small model (our own trial calculation). On the mountain with weak creep, valleys line up
about 50 m apart; with creep 15 times as strong, no valleys form.

### Steep upstream, gentle downstream

The water of a river increases downstream. The more water there is, the gentler the slope on which the bed can be cut
at the same rate. The long profile of a river in balance is therefore steep upstream and gentle downstream (panel (c)
of the figure). In the river of the figure (trial calculation), the slope is 0.086 at 1.5 km from the head of the
river and 0.013 at 15 km.

In many rivers, the slope is inversely proportional to the 0.4 to 0.6 power of the area upstream (the **drainage
area**).[^flint74][^snyder00] For the same area, the slope is steeper where the uplift is faster.[^snyder00] This is
why the slopes of rivers can be used to look for places of fast uplift.

In streams steeper than 0.03 to 0.1, however, this relation hardly holds. The reason is thought to be that debris
flows take over the leading part in cutting the valley.[^stock03]

<a id="bedrock"></a>

## 6. A river cuts rock with its gravel

### Gravel is both a tool and a cover

![The amount of gravel and how the rock is cut, the rate of cutting, and a step that moves upstream](../../figs/landscape_bedrock_en.svg)

Water alone hardly cuts hard rock. What cuts the rock is the sand and gravel that come down the river. They bounce,
strike the rock and wear it down. In rock with many cracks, the gravel loosens the cracks and the flow pulls off whole
blocks.[^whipple00] When a river cuts down into the rock of its bed, this is called **incision**.

Gravel has two roles.[^sklar01]

- **Tools**: the more gravel there is, the more often the rock is struck.
- **Cover**: when there is too much, it settles on the bed and protects the rock.

If the number of tools is proportional to the amount of gravel, and the covered share of the bed is not cut, the rate
at which the rock is cut takes the following form.[^sklar04]

```math
\frac{E}{E_{\max}} = 4\,r\,(1 - r)
```

$`E`$ is the rate at which the rock is cut, and $`E_{\max}`$ the rate when it is cut fastest. $`r`$ is the amount of
gravel supplied divided by the amount that the flow can carry. **The rock is cut fastest when half of the bed is
covered** (panel (b) of the figure). When a cliff collapses upstream and the gravel increases, the cutting of the rock
can therefore become faster or slower.

### The work is done only on flood days

On ordinary days, a river does not move its gravel, and the rock lies under the gravel that has settled. In an example
calculated with the values of a river in the western USA, the rock is cut only during floods, on about 16 days a year.
The rate during that time would add up to 20 mm if it lasted a whole year, but the average over the year is 0.9
mm.[^sklar04][^sklar06]

### A step moves upstream

The lower end of a river drops when the sea level falls, when a fault slips, or when the large river it joins cuts
down. A step then forms there. Being steep, the step is cut quickly, and it moves upstream. With a formula in which
the slope and the amount of water set the power of the flow to cut rock,[^howard94] lowering the lower end of the
river in the figure by 100 m gives the following (trial calculation).

| Time since the lower end dropped | Position of the step |
|---|---|
| 10,000 years | 1.0 km from the mouth |
| 50,000 years | 4.5 km |
| 200,000 years | 13.4 km |

The river and the slopes above the step do not know yet what has happened downstream. A waterfall, or a slope that
changes suddenly part of the way up a valley, may be the sign of a change that happened tens of thousands of years ago
and is still on its way.

<a id="cliff"></a>

## 7. Cliffs retreat, limestone dissolves

### A cliff retreats and stays upright

![The retreat of a cliff with a hard cap, and the dissolution of a limestone plateau](../../figs/landscape_cliff_en.svg)

Where hard rock lies on top of soft rock, the soft rock below wears away first; the hard rock overhangs, loses its
support and falls. Because this is repeated, the cliff does not become gentler but retreats upright. The fallen rock
piles up at the foot of the cliff (**talus**) and protects the soft rock below. How much of the fallen rock remains
affects the shape of the cliff and the lifetime of the plateau.[^glade17]

A plateau with a flat top and steep cliffs (a **mesa**) becomes smaller from its edges in this way, and in the end it
turns into a thin tower of rock and disappears.

### Limestone dissolves in proportion to the water that soaks in

Limestone dissolves in water that contains carbon dioxide. The thickness that dissolves is set by the amount of water
that enters the rock and by the concentration to which the rock dissolves in it.[^white84]

```math
E = \frac{c}{\rho_r}\,W
```

$`c`$ is the mass of rock that dissolves in 1 m³ of water, $`\rho_r`$ the density of the rock, and $`W`$ the depth of
water that soaks in per year. If 1 m of water soaks in per year and 1 L of it dissolves 100 mg, the result is 0.04 mm
in a year and 40 m in a million years.

Where the water gathers in cracks, only that part of the rock dissolves deeply. It becomes a bowl-shaped hollow (a
**doline**, or sinkhole), and the water disappears underground. What is left undissolved becomes towers and pillars.

<a id="scenes"></a>

## 8. The leading process in each situation

The lengths of time are our own guide values.

| Situation | Leading process | Supporting part that is easily forgotten | Time until the change is visible |
|---|---|---|---|
| Heavy rain on bare fields and construction sites | raindrops and rills | plant cover, size of the soil grains | a single rainfall to several decades |
| Slopes with a layer of volcanic ash, slopes after a wildfire | water flowing over the ground; it soaks in more slowly than before | debris flows, in which water and soil move together as a mass | a few months to a few years |
| Hills of mudstone where no grass grows (**badlands**) | raindrops, rills, dry collapse | creep, cracks in the ground | a few years to tens of thousands of years |
| Plateaus with a cap of hard rock | collapse of the cliffs | how fast the fallen rock is cleared away | several thousand to several million years |
| Hills covered with soil | creep and weathering | how fast the valley floor falls | 10,000 to 1 million years |
| Mountain valleys | incision by the river | uplift, gravel that arrives from the slopes, collapse of the slopes | 10,000 to 10 million years |
| Limestone plateaus | dissolution | how the water gathers, collapse of cavities | 10,000 to several million years |

Even within one mountain, the leading process changes from place to place: creep on the ridges, gathered water and
debris flows at the heads of the valleys, and the gravel of the river on the valley floors.

<a id="numerics"></a>

## 9. What is difficult on a computer

**1. The time scales differ by 13 orders of magnitude.** The flow is solved in steps of 0.1 s, but a hill changes over
100,000 years. Solved as it is, this would take 30 trillion steps. A way is needed to speed up the change of the
landform alone.

**2. The processes work on different days.** Uplift, weathering and creep work every day, and incision by rivers only
on flood days. If only floods are computed one after another, there is too little uplift and weathering. It has to be
decided how many days of uplift go with 1 day of flood.

**3. The cell size sets the width of the valleys.** Computations divide the land into small pieces. When it is divided
like a checkerboard, one of the squares is called a **cell**, all of them together the **grid**, and the length of the
side of a cell the **cell size**. A rill is some tens of centimetres wide, and a small stream a few metres. On a coarse
grid, the flow becomes wide, shallow water and its power to cut is weakened. On a finer grid, it gathers in narrow
threads and cuts deep. Sometimes **the answers do not approach a single one even when the grid is refined**.

**4. The coefficients are known only as averages over long times.** The $`D`$ of creep alone has a range of a factor
of 50. The amount of soil washed away by rain changes by orders of magnitude with the soil grains, the way they clump
together, and the plants. A computation that has not yet been matched to the records of the site is an estimate of the
order of magnitude.

**5. The initial shape is not known.** The arrangement of valleys and ridges changes with small irregularities at the
start, but the average shape hardly changes.[^howard94] Compare averages of the spacing, the depth and the slope, not
the positions of single valleys.

**6. A single map of heights cannot represent overhangs and caves.** Each place can have only one height. The
overhangs of cliffs and the cavities underground are replaced by separate rules.

<a id="encflow"></a>

## 10. ENCflow adds up the processes and speeds up only the clock of the ground

ENCflow has a feature for each process, and you switch on only the ones you use. Every feature moves the height of the
ground, the soil thickness, or both, so their effects add up.

![The clock of the water and the clock of the ground, and the surfaces that each feature moves](../../figs/landscape_step_en.svg)

| Process | Feature | Idea | Flow of water |
|---|---|---|---|
| Uplift ([section 1](#balance)) | [`f_uplift`](geomorph.md#long-term-landform-evolution-f_wthr--f_uplift) | raises the ground and the rock surface by the same amount | not needed |
| Erosion by raindrops and rills ([section 2](#rain)) | [`f_wash`](geomorph.md#hillslope-erosion-f_wash) and `f_suspend` | in cells with water, loosens the soil according to the intensity of the rain and the force of the flow. The flow carries the loosened soil and drops it where the flow is slow | needed |
| Creep ([section 3](#creep)) | [`f_creep`](geomorph.md#hillslope-creep-f_creep) | $`q = D\,S`$ of section 3. The faster increase on steep slopes is not included. It moves only the height of the ground and leaves the soil thickness unchanged; with `creep_hstar`, only soil moves | not needed |
| Weathering ([section 4](#soil)) | [`f_wthr`](geomorph.md#long-term-landform-evolution-f_wthr--f_uplift) | with the formula of section 4, lowers only the rock surface and makes the soil thicker | not needed |
| Valleys in cliffs where no water is seen on the ground ([section 5](#valley)) | [`f_splash`](geomorph.md#dry-slope-erosion-f_splash) | on slopes where all the rain soaks in, erodes according to the rain, the slope and how sharply the ground is hollowed. The eroded soil leaves the computation. **Our own formula** | rain and [infiltration](gwflow.md) |
| Incision by rivers ([section 6](#bedrock)) | [`f_rockinc`](geomorph.md#bedrock-incision-by-flowing-water-f_rockinc) and `f_fluvial` | adds the pulling off of blocks and the wear by gravel, and takes off the covered share | needed |
| Retreat of cliffs ([section 7](#cliff)) | [`f_rockfall`](geomorph.md#rockfall-and-talus-f_rockfall) | lets cliffs higher than a limit collapse, and piles the fallen rock at their foot | not needed |
| Dissolution of limestone ([section 7](#cliff)) | [`f_dissol`](geomorph.md#limestone-dissolution-f_dissol) | lowers the ground in proportion to the amount of water that soaks in | [groundwater](gwflow.md) or rain |

### The clock of the water and the clock of the ground

The ground is updated once in several steps of the water computation (`dt_geomorph`; every step if it is not given).
With `morfac`, one update counts as that many times its length. With `morfac = 100`, the ground advances by 100 days
in 1 day of the water computation. The clock of the rain and the flow is not speeded up: 1 hour of rain remains 1 hour
of rain.

With only uplift, weathering and creep, the flow of the water does not have to be solved, so `morfac` can be larger
than 1 million. The upper limit follows from how long one update may be before the creep computation becomes unstable.
In computations where flowing water carries the soil, keep the height moved in one update well below the water depth.

### Symbols, settings and output

| Symbol | Setting | Output |
|---|---|---|
| height of the ground $`z`$ | `f_ztype = 1` with `fn_z` | `Z0001…` (`f_out_z = 1`) |
| soil thickness $`H`$ | `sd0` (uniform), or `f_sdtype = 1` with `fn_sd` (distribution) | `Sd0001…`. The rock surface is Z − Sd |
| uplift rate $`U`$ | `uplift0` (mm per year). The multiplier for each place is `fn_uplift` | included in the height of the ground |
| creep coefficient $`D`$ | `creep_d` (m²/s). 0.005 m²/yr is 1.6 × 10⁻¹⁰ | included in the height of the ground |
| rate at which soil forms $`P_0`$, scale of the thickness $`H_*`$ | `wthr_p0` (mm in 1,000 years), `wthr_sdstar` (m) | included in the soil thickness |
| rate at which a river cuts rock | `rock_kp`, `rock_tauc` (pulling off), `rock_beta` (wearing down), `rock_hstar` (cover) | `Ri0001…` (total thickness of rock cut) |
| soil carried by the flow | `wash_kr`, `wash_kf`, `susp_d50` | `Hs0001…` (`f_out_hs = 1`) |
| concentration of dissolved rock $`c`$ | `dissol_ceq` (mg/L) | the amount of rock dissolved is printed at the end of the run |

### How the difficulties are dealt with

| Difficulty (section 9) | What ENCflow does | Details |
|---|---|---|
| 1 time scales | `morfac` speeds up the ground alone. If that is not enough, continue from a saved state | [run control](geomorph.md#run-control-common-to-all-processes), [restart](restart.md) |
| 2 different working days | compute only the floods, and give the coefficients of uplift, weathering and creep converted to flood time (C below) | [mountain_valley](../../../examples/mountain_valley/en/README.md) |
| 3 width of valleys | give the length over which the effect of a groove spreads (`spl_lc`, `wet_lw`). For rivers, match the cell size to the width of the river | [badland](../../../examples/badland/en/README.md), [badland_storm](../../../examples/badland_storm/en/README.md) |
| 4 coefficients | the defaults are near the middle of the range in the literature, or provisional values. Adjust them to records | [basis of the defaults](sediment.md#8-parameters-and-the-basis-of-their-defaults) |
| 5 initial shape | compute several initial surfaces with different random numbers, and compare averages of spacing and depth | [badland](../../../examples/badland/en/README.md) |
| 6 overhangs | cliffs collapse at a limiting height (`rf_hc`). There is also a rule that counts the length by which the base has been cut back (`rf_uc`) | [rockfall and talus](sediment.md#rockfall-and-talus-f_rockfall) |

### Choosing the settings

| Situation | Settings | Reason |
|---|---|---|
| Soil that leaves a bare slope in one heavy rain | A. `f_wash = 1`, `f_suspend = 1`, rain, [infiltration](gwflow.md) | solved together with the flow of the water. `morfac` stays 1 |
| A step or a ridge becomes round | B. `f_creep = 1`, `morfac` | no water is needed |
| Thickness of the soil on a slope | B with `f_wthr = 1` and `creep_hstar` | only soil moves, and it stops where the rock is bare |
| A river cuts into rock, a step moves upstream | `f_fluvial = 1`, `f_rockinc = 1`, water and gravel from upstream | start with a river one cell wide |
| Mountains and valleys over long times | C. The two rows above (soil thickness, incision by a river) plus `f_uplift = 1`, with the coefficients converted to flood time | the river works only during floods |
| Valleys that grow in a cliff where all the rain soaks in | `f_splash = 1`, `spl_cb` (how much more strongly hollows are eroded), `spl_lc`, rain, [infiltration](gwflow.md) (at a rate larger than the intensity of the rain) | it does not act where water stands deeper than 1 mm. `spl_lc` sets the spacing of the valleys |
| Plateau with a cap of hard rock | the row above plus `spl_strata`, `f_rockfall`, `f_creep` | how easily the rock is eroded changes with height |
| Limestone plateau | `f_dissol = 1`, groundwater | dolines also need settings for the holes underground ([karst](../../../examples/karst/en/README.md)) |

For **one rainfall on a bare slope** (A), start from the following settings. The slope falls towards the east, and
water and soil leave through the eastern side.

```
&list_sysparam
  dt          = 0.05       ! a thin flow needs small steps (s)
  fn_boundary = '-'        ! reads &list_bound_edge below; without it water and soil do not leave
  fn_geomorph = '-'
  fn_precip   = '-'
  f_out_z     = 1          ! height of the ground
  …
/
&list_geoinfo
  rn0 = 0.05               ! roughness coefficient n
  sd0 = 0.5                ! thickness of the soil that can be eroded (m)
  …
/
&list_bound_edge
  f_bc_e = 1               ! foot of the slope: water and soil leave here
/
&list_precip
  prtype = 1
  prval(1:2,1) =  0.0, 50.0    ! time (min), intensity of the rain (mm/h)
  prval(1:2,2) = 60.0, 50.0    ! the same intensity for 1 hour
  prval(1:2,3) = 60.1,  0.0
  prval(1:2,4) = 9999.0, 0.0
/
&list_geomorph
  f_suspend = 1            ! the flow carries the loosened soil
  susp_d50  = 0.0002       ! size of the soil grains (m)
  f_wash    = 1            ! erosion by raindrops and thin flow
/
```

With 50 mm of rain on a slope 50 m long with a gradient of 0.2, and without letting any of it soak in, the ground is
lowered by 1.6 mm on average. This is 16 m³ per ha: one rainfall takes away what a ploughed field loses in a year.
Changing the settings one at a time gives the following (trial calculation; cells of 1 m; average from 2 to 46 m from
the ridge).

| What is changed | Lowering of the ground (mm) |
|---|---|
| original settings | 1.60 |
| cell size of 0.5 m / 2 m | 1.60 / 1.60 |
| slope of 0.1 | 0.98 |
| slope length of 100 m | 2.44 |
| the same 50 mm, gently over 2 hours / hard in 30 minutes | 1.04 / 2.47 |
| soil grains of 0.5 mm / 0.1 mm | 0.32 / 8.4 |
| roughness coefficient of 0.3 (meant as grass) | 4.6 |
| erosion coefficients 1/100, entrainment coefficient halved | 0.18 |

- **The effects of the rain, the slope and its length can be read from the result.** The stronger the rain and the
  steeper and longer the slope, the more soil is lost. The cell size makes no difference.
- **The amount cannot be taken as it is.** Halving the size of the soil grains made it 5 times as large. With 0.05 mm,
  the soil makes up 40 % of the water, an impossible concentration, and a warning appears. The soil of a field moves
  in clumps, so choose `wash_kr`, `wash_kf` and `susp_esa` to match recorded amounts, not the size of the grains.
- **Grass cannot be represented by the roughness coefficient.** With a coefficient 6 times as large, the water became
  deeper, the force on the ground grew, and the erosion became 3 times as large. In reality, the grass takes up the
  force, which does not reach the soil. Represent the protection by grass with smaller values of `wash_kr`, `wash_kf`
  and `susp_esa`. Each of these three has a single value for the whole domain, so bare ground and grassland cannot be
  told apart in one computation.
- **Do not read the results right next to the lower side.** Soil settles in about the last 4 cells. This is an
  artefact of the outlet of the water.

For **a step that becomes round** (B), start from the following settings.

```
&list_sysparam
  dt          = 100.0      ! no water, so it can be large (s)
  tt          = 100000.0   ! 1,000 updates
  fn_geomorph = '-'
  f_out_z     = 1
  …
/
&list_geomorph
  morfac  = 3.156e6        ! one update of 100 s counts as 10 years
  f_creep = 1
  creep_d = 1.584e-10      ! 0.005 m²/yr
/
```

Computed for 10,000 years with cells of 1 m, a step 5 m high came out nearly the same as in the calculation of section
3 (trial calculation).

| Time since the step formed | Slope at the steepest point (ENCflow / calculation of section 3) | Largest difference in height |
|---|---|---|
| 1,000 years | 0.637 / 0.631 | 13 mm |
| 10,000 years | 0.200 / 0.199 | 1.3 mm |
| 100,000 years (one update counts as 20 years) | 0.063 / 0.063 | 0.1 mm |

If one update is too long, the run stops at the start and shows the limit. With cells of 1 m and $`D`$ = 0.005 m²/yr,
the limit is 60 years. Halving the cell size makes it 1/4.

For **mountains and valleys over long times** (C), first decide how time is counted. Suppose, for example, that a
flood that cuts the rock occurs on only 1 day a year. Only the floods are computed. The coefficients of uplift,
weathering and creep are written multiplied by 365, so that they do the work of 1 year in 1 day of flood.

| Quantity | Value in calendar time | Value written in the settings |
|---|---|---|
| uplift | 1 mm in 1 year | `uplift0 = 365` |
| rate at which soil forms $`P_0`$ | 50 mm in 1,000 years | `wthr_p0 = 18250` |
| creep coefficient $`D`$ | 0.005 m²/yr | `creep_d = 5.8e-8` |
| 1,000 years | 1,000 days of flood | 10 days of the water computation and `morfac = 100` |

The discharge of the river, the gravel and the coefficients of the rock are written with their values during the
flood, unchanged. The example [mountain_valley](../../../examples/mountain_valley/en/README.md) can serve as a model:
it uses this conversion to run uplift, weathering, creep and incision together. It takes the floods as 300 seconds a
year, multiplies the coefficients by about 100,000, and computes 200,000 years.

### Seeing it in examples

![Valleys growing from small irregularities in a cliff without flowing water](../../../examples/badland/en/figs/main_maps.png)

*An example that gives nothing but rain to the steep cliff at the edge of a plateau
([badland](../../../examples/badland/en/README.md)). The four upper panels show the landform over time, seen from
above: from small irregularities, valleys grow with an even spacing and extend into the plateau. Below are a section
along the cliff, and sections along a valley floor and a ridge.*

| Example | When something is changed | What it shows |
|---|---|---|
| The same cliff ([badland](../../../examples/badland/en/README.md)) | **A case with a difference.** Raising `spl_lc` from 1 m to 2 m widens the spacing of the valleys from 5.4 m to 10.8 m. If it is not given, narrow channels line up at a spacing of 3 cells | the length that is given sets the spacing of the valleys. If none is given, the grid sets it |
| Adding water that flows over the ground ([badland_storm](../../../examples/badland_storm/en/README.md)) | **A case with a difference.** On a flat plateau, the relief of the cliff face falls from at most 8.0 m to 0.7 m | `f_splash` stops in cells covered with water. Adding a process does not always increase the erosion |
| Roundness of hills ([badland_round](../../../examples/badland_round/en/README.md)) | **A case with a difference.** When the creep coefficient is raised from 0 in three steps, the steepest slope of a hill 24 m high falls from 4.1 to 1.6, 1.0 and 0.6 | as in section 3, the ratio of erosion to creep decides whether a hill becomes sharp or round |
| Amount of gravel and the rock ([bedrock_cover](../../../examples/bedrock_cover/en/README.md)) | **A case with a difference.** With the wear alone, the rock is cut fastest when the gravel is 40 to 60 % of the amount that can be carried | agrees with the formula of section 6 within 2.2 % |
| A step in a river ([bedrock_cover](../../../examples/bedrock_cover/en/README.md)) | **A case with no difference.** Even with gravel in the flow, the distance that the step moves upstream changes only from 9.2 m to 8.4 m | above the step the flow is fast, and no gravel settles |
| A mountain valley ([mountain_valley](../../../examples/mountain_valley/en/README.md)) | **A case with a difference.** When soil arrives from the slopes, the balanced slope of the river steepens from 0.029 to as much as 0.037 downstream | with more gravel, the river has to be steeper to carry it and still cut the rock |
| The cell size in the same valley | **A case with a difference.** Going from 4 m to 2 m lowers the slope of the river to 0.016–0.023 | the river is one cell wide, so its width is halved as well. Choose the cell size as the width of the river |

### Limits that remain with this computation

- **`f_splash` is our own formula.** The shape and the spacing of the valleys have been checked against linear theory,
  but the rate of erosion has not been compared with real cliffs.
- **If `f_wash` and `f_suspend` are speeded up, the soil in the water and the change of the ground no longer agree.**
  Only the ground is speeded up, not the soil that the flow carries. Compute a single rainfall with `morfac = 1`.
- **On steep slopes, creep is slower than in reality.** This is because the sudden increase near the limiting slope of
  section 3 is not included. Treat steep places separately, with the [collapse to the angle of
  repose](geomorph.md#bank-retreat-and-collapse) (`f_repose`) or as [slope failures](debris_flow.md).
- **The width of a river in rock does not change.** Sideways cutting of the rock by the river is not included, so a
  river one cell wide always stays one cell wide.
- **The landforms over long times have not been compared with real mountains and valleys.** What has been checked is
  the agreement with theoretical formulas and the budget of the soil ([Verification and
  validation](../validation.md)).

<a id="limits"></a>

## 11. Limits of this kind of computation

As long as the height of the ground is represented by a single map and the formulas of the processes are added up, the
following cannot be known.

- **Why, and how fast, the mountains rise.** The uplift is not an answer but a value that is given. The rise of the
  ground because erosion has made it lighter is not included either.
- **The future position of each single valley.** It changes with small irregularities at the start. What can be stated
  are averages of the spacing, the depth and the slope.
- **The climate and the plants of the past.** In a computation over tens of thousands of years, the intensity of the
  rain and the plant cover change too. A computation that keeps the values of today answers the question "What if the
  conditions of today continue?"
- **Soil and sand carried by the wind.** On dry fields and on plateaus without grass, the wind can matter as much as
  water.
- **Paths of water underground that carry soil away from inside.** The ground suddenly caves in.
- **Frozen soil that thaws and flows.** On slopes in cold regions, it moves faster than creep.
- **The paths along which single rocks roll down.** The retreat of a cliff is represented by its average rate.

<a id="summary"></a>

## 12. Summary

- Landforms change with **the difference between the rate of uplift and the rate of erosion**. When the two are equal,
  the shape does not change although the rock keeps being replaced.
- Rain knocks grains loose, gathers into flow and cuts rills. **Water that has gathered cuts harder than water spread
  thinly.** Grass reduces the loss to about 1/100.
- Creep carries soil in proportion to the slope and **rounds off corners**. Hills are round and mountains are sharp
  because they are eroded at different rates.
- The soil thickness is set by **the balance between the rate at which rock turns into soil and the rate at which soil
  is lost**. Where the erosion is fast, the rock is exposed.
- Valleys grow where water gathers. Creep fills the small hollows.
- A river cuts rock with its gravel. Gravel is **both a tool and a cover**. A change downstream moves upstream as a
  step.
- ENCflow adds up the features for the processes, and `morfac` speeds up only the clock of the ground. In long
  computations that include incision by rivers, **convert the coefficients of uplift, weathering and creep to flood
  time**.

[Back to the figure of section 1](#balance) · [A guide map to sediment and landform change](geomorph_guide.md) ·
[Sediment and landform chapter](geomorph.md) · [Explanation of sediment transport](sediment.md) · [Example
badland](../../../examples/badland/en/README.md) · [Example
mountain_valley](../../../examples/mountain_valley/en/README.md)

---

<a id="words"></a>

## Addendum: similar words sorted out

### A.1 Weathering, erosion, incision and denudation

| Word | Meaning |
|---|---|
| weathering | rock breaks down where it is and becomes soil. Being carried away is not included |
| erosion | soil or rock is worn away and carried off |
| incision | a river cuts down into its bed. Widening to the sides is called lateral erosion |
| dissolution | rock dissolves in water and disappears |
| denudation | the lowering of the ground as a whole: erosion, dissolution and collapse in masses taken together |

### A.2 Names for the erosion by rain

| Word | Meaning |
|---|---|
| splash erosion | raindrops knock grains of soil loose |
| sheet erosion | a flow spread thinly lowers the surface evenly |
| rill erosion | narrow channels cut the ground. They are small enough to be erased by ploughing |
| gully erosion | valleys too large to be erased by ploughing cut the ground |
| hillslope erosion | `f_wash` of ENCflow. Of the four above, it has the formulas for splash erosion and sheet erosion, and where the flow gathers it can also carve channels |

### A.3 Creep, landslides and slope failures

In all of them, soil moves down by its weight, but the speeds differ. In **creep**, the grains move one by one, a few
mm or so per year, and corners become round while the slope keeps its form. In a **landslide** of the slow kind, the
ground slides gradually as one mass, a few cm to a few m per year (a few m per day when it is fast). In a **slope
failure**, it collapses at once, within seconds to minutes. Slope failures are the subject of the [primer on slope
failures and debris flows](debris_flow.md). The orders of magnitude of the speeds are our own guide values.

### A.4 The empirical formula for the yearly loss, and the computation of this page

For the loss of soil from fields, an empirical formula called the **USLE** (Universal Soil Loss Equation) is widely
used. It multiplies factors for the rain, the soil, the length and the gradient of the slope, the crop and the
conservation measures, and gives the average loss over many years.[^usle78] It gives only the amount that leaves the
slope. The amount lost in one rainfall, the erosion of gullies and the amount that settles on the way are not covered.

Computation A of this page finds the places that are eroded and the places where soil settles from the depth and the
flow at each place during one rainfall. The formulas are different, so the factors of the USLE cannot be put directly
into `wash_kr` and the other coefficients. The answer of the USLE can be used to check the amount that computation A
gives on average over the rain of many years.

### A.5 Balance, steady state and equilibrium

"Steady state", "equilibrium" and "balance" all refer to a state that does not change with time, but what it is that
does not change differs from case to case. The balance of this page means that **the height and the shape do not
change**. The rock and the soil keep moving. The [balance](river_sediment.md#bed) of the primer on river sediment
refers to the state in which the height of the river bed does not change: the sand that enters equals the sand that
leaves.

### A.6 Uplift and the rise of the ground

Uplift is the rise of the rock. The height of the ground increases only by the uplift minus the erosion. Even if a
survey measures the change of the height of the ground above sea level, this alone does not tell the rate of uplift.

The **base level** (base level of erosion) is the height below which a river cannot cut. For a river that flows into
the sea it is the sea level, and for a tributary the bed of the river it joins.

### A.7 Slopes set by the formation of soil, and slopes set by the power to carry it

On slopes where the power to carry soil is larger than the rate at which rock turns into soil, the soil is thin, and
the rate at which the ground is lowered is set by the rate at which soil forms (**weathering-limited**). On slopes
with thick soil, in contrast, it is set by the power to carry (**transport-limited**). When the rain becomes stronger,
the erosion increases on transport-limited slopes, but changes little on weathering-limited slopes.

### A.8 Names on this page and in the documents of ENCflow

| Name on this page | Documents and settings of ENCflow |
|---|---|
| height of the ground, soil thickness | ground elevation `z`, soil thickness (thickness of the erodible layer) `sd` |
| rock surface | bedrock surface, base of the soil layer (`z − sd`) |
| rate at which soil forms from rock $`P_0`$ | soil production rate on bare bedrock W0 (`wthr_p0`) |
| roughness coefficient | Manning roughness coefficient `rn` |
| erosion by raindrops and rills | hillslope erosion `f_wash` |
| erosion of cliffs where no water is seen on the ground | dry-slope erosion `f_splash` |
| pulling off, wearing down, cover | plucking, abrasion, cover |
| how sharply the ground is hollowed | curvature κ, hollow amplification `spl_cb` |
| limiting height of a cliff | critical free-face height H_c (`rf_hc`) |

## References

[^hataya03]: Hataya, R., Torigoe, Y., Yanagida, M. and Satou, M. (2003): Study on distribution of uplift of inland areas and characterization of uplift/subsidence in Japan. *Abstracts of the Japan Earth and Planetary Science Joint Meeting*, Q042-P012 (in Japanese). <https://www2.jpgu.org/meeting/2003/pdf/q042/q042-p012.pdf> (the largest uplift is about 300 m in 100,000 years in the Hida Mountains; 0 to 0.2 mm per year on the Okhotsk coast, in Shikoku north of the Median Tectonic Line and in the Chugoku region)
[^montgomery07]: Montgomery, D. R. (2007): Soil erosion and agricultural sustainability. *Proceedings of the National Academy of Sciences*, 104(33), 13268–13272. doi:10.1073/pnas.0611508104. (values of Table 1 and the figures; the value for ploughed fields is the median of conventionally ploughed fields)
[^gabrovsek09]: Gabrovšek, F. (2009): On concepts and methods for the estimation of dissolutional denudation rates in karst areas. *Geomorphology*, 106, 9–14.
[^portenga11]: Portenga, E. W. and Bierman, P. R. (2011): Understanding Earth's eroding surface with ¹⁰Be. *GSA Today*, 21(8), 4–10. doi:10.1130/G111A.1. (mean erosion rates of drainage basins; mean 218 and median 54 m per million years)
[^horton45]: Horton, R. E. (1945): Erosional development of streams and their drainage basins; hydrophysical approach to quantitative morphology. *Geological Society of America Bulletin*, 56(3), 275–370. doi:[10.1130/0016-7606(1945)56[275:EDOSAT]2.0.CO;2](https://doi.org/10.1130/0016-7606%281945%2956%5B275%3AEDOSAT%5D2.0.CO%3B2) (only the bibliographic data were confirmed, the text was not checked)
[^dunne70]: Dunne, T. and Black, R. D. (1970): Partial area contributions to storm runoff in a small New England watershed. *Water Resources Research*, 6(5), 1296–1311. doi:10.1029/WR006i005p01296. (from the abstract)
[^gunn49]: Gunn, R. and Kinzer, G. D. (1949): The terminal velocity of fall for water droplets in stagnant air. *Journal of Meteorology*, 6(4), 243–248. doi:[10.1175/1520-0469(1949)006<0243:TTVOFF>2.0.CO;2](https://doi.org/10.1175/1520-0469%281949%29006%3C0243%3ATTVOFF%3E2.0.CO%3B2) (6.49 m/s at a diameter of 2 mm; the value is from a later report that reproduces the table of this paper, <https://digital.library.unt.edu/ark:/67531/metadc866998/>)
[^fao96]: Roose, E. (1996): *Land husbandry — Components and strategy*. FAO Soils Bulletin 70. <https://www.fao.org/4/t1765e/t1765e0e.htm> (plant cover factors: bare ground 1, grassland and cover crops 1/100, forest 1/1000)
[^culling60]: Culling, W. E. H. (1960): Analytical theory of erosion. *Journal of Geology*, 68, 336–344.
[^fernandes97]: Fernandes, N. F. and Dietrich, W. E. (1997): Hillslope evolution by diffusive processes: The timescale for equilibrium adjustments. *Water Resources Research*, 33, 1307–1318. (range of the coefficient, and the time until the balance is reached)
[^hanks84]: Hanks, T. C., Bucknam, R. C., Lajoie, K. R. and Wallace, R. E. (1984): Modification of wave-cut and faulting-controlled landforms. *Journal of Geophysical Research*, 89(B7), 5771–5790. doi:10.1029/JB089iB07p05771. (from the abstract)
[^roering99]: Roering, J. J., Kirchner, J. W. and Dietrich, W. E. (1999): Evidence for nonlinear, diffusive sediment transport on hillslopes and implications for landscape morphology. *Water Resources Research*, 35(3), 853–870. doi:10.1029/1998WR900090. (from the abstract)
[^heimsath97]: Heimsath, A. M., Dietrich, W. E., Nishiizumi, K. and Finkel, R. C. (1997): The soil production function and landscape equilibrium. *Nature*, 388, 358–361.
[^perron09]: Perron, J. T., Kirchner, J. W. and Dietrich, W. E. (2009): Formation of evenly spaced ridges and valleys. *Nature*, 460(7254), 502–505. doi:10.1038/nature08174. (from the abstract)
[^flint74]: Flint, J. J. (1974): Stream gradient as a function of order, magnitude, and discharge. *Water Resources Research*, 10(5), 969–973. doi:10.1029/WR010i005p00969. (from the abstract; the exponents are 0.60 to 0.63)
[^snyder00]: Snyder, N. P., Whipple, K. X., Tucker, G. E. and Merritts, D. J. (2000): Landscape response to tectonic forcing: Digital elevation model analysis of stream profiles in the Mendocino triple junction region, northern California. *Geological Society of America Bulletin*, 112(8), 1250–1263. doi:[10.1130/0016-7606(2000)112<1250:LRTTFD>2.3.CO;2](https://doi.org/10.1130/0016-7606%282000%29112%3C1250%3ALRTTFD%3E2.3.CO%3B2) (from the abstract; the exponent is about 0.43)
[^stock03]: Stock, J. D. and Dietrich, W. E. (2003): Valley incision by debris flows: Evidence of a topographic signature. *Water Resources Research*, 39(4), 1089. doi:10.1029/2001WR001057. (from the abstract)
[^whipple00]: Whipple, K. X., Hancock, G. S. and Anderson, R. S. (2000): River incision into bedrock: Mechanics and relative efficacy of plucking, abrasion, and cavitation. *Geological Society of America Bulletin*, 112(3), 490–503. doi:[10.1130/0016-7606(2000)112<490:RIIBMA>2.0.CO;2](https://doi.org/10.1130/0016-7606%282000%29112%3C490%3ARIIBMA%3E2.0.CO%3B2) (from the abstract)
[^sklar01]: Sklar, L. S. and Dietrich, W. E. (2001): Sediment and rock strength controls on river incision into bedrock. *Geology*, 29(12), 1087–1090. doi:[10.1130/0091-7613(2001)029<1087:SARSCO>2.0.CO;2](https://doi.org/10.1130/0091-7613%282001%29029%3C1087%3ASARSCO%3E2.0.CO%3B2) (from the abstract; laboratory experiments)
[^sklar04]: Sklar, L. S. and Dietrich, W. E. (2004): A mechanistic model for river incision into bedrock by saltating bed load. *Water Resources Research*, 40, W06301. doi:10.1029/2003WR002496. (the assumption that the covered share is not cut is eq. (7), and the example values are in Table 3)
[^sklar06]: Sklar, L. S. and Dietrich, W. E. (2006): The role of sediment in controlling steady-state bedrock channel slope: Implications of the saltation–abrasion incision model. *Geomorphology*, 82, 58–83. doi:10.1016/j.geomorph.2005.08.019. (the share of floods, 16 days a year)
[^howard94]: Howard, A. D. (1994): A detachment-limited model of drainage basin evolution. *Water Resources Research*, 30(7), 2261–2285. doi:10.1029/94WR00757. (from the abstract)
[^glade17]: Glade, R. C., Anderson, R. S. and Tucker, G. E. (2017): Block-controlled hillslope form and persistence of topography in rocky landscapes. *Geology*, 45(4), 311–314. doi:10.1130/G38665.1. (from the abstract)
[^white84]: White, W. B. (1984): Rate processes: chemical kinetics and karst landform development. In: La Fleur, R. G. (ed.) *Groundwater as a Geomorphic Agent*, Allen & Unwin, 227–248.
[^usle78]: Wischmeier, W. H. and Smith, D. D. (1978): *Predicting Rainfall Erosion Losses: A Guide to Conservation Planning*. USDA Agriculture Handbook 537. <https://www.ars.usda.gov/ARSUserFiles/60600505/RUSLE/AH_537%20Predicting%20Rainfall%20Soil%20Losses.pdf> (long-term average of sheet and rill erosion; the erosion of gullies, stream banks and stream beds, and deposition, are not covered)
