# Bars, meanders and the collapse of banks and levees (primer on the plan form of rivers and on levee breaches)

> English mirror of docs/users_guide/river_banks.md. The Japanese file is the master copy.

[Back to the sediment and landform chapter](geomorph.md) | [Back to the user's guide index](../users_guide.md) | [Guide map (from the phenomenon to the features)](geomorph_guide.md) | [River sediment and bed change](river_sediment.md)

**"Why does a river bend, how do its banks collapse, and what happens around a levee that breaks?" We look at this in
three movements: of the bed, of the banks and of the land.**

This page is a primer for people who want to compute how the form of a river changes. On a plain a river winds; at the
foot of the mountains it splits into many threads between bars. On the outside of a bend the bank is cut away, and
when a levee breaks in a flood, a deep hole and a sheet of sand are left behind it. The page explains, in order, what
the words "bar", "secondary flow", "bank erosion", "cutoff" and "scour hole" refer to, in which situations each
matters, and how each is handled on a computer. At the end we look at how ENCflow computes them.

How the sediment of a river starts to move, and how much of it is carried, is explained in the primer [River sediment
and bed change](river_sediment.md). This page continues from there. How to write the settings is described in the
[sediment and landform chapter](geomorph.md#cross-sectional-bed-shape-in-bends) and the [channel
chapter](channel.md#breach-list_channel_breach); the equations and the basis of the defaults are in the [explanation
of sediment transport](sediment.md#direction-of-transport-bend-correction) and the [explanation of
channels](channel_models.md#4-breach).

If you are in a hurry, [the figure of section 1](#forms), the section on the phenomenon you want to see
([bars](#bars), [bends](#bend), [banks](#banks), [meanders](#meander), [levee breaches](#breach)) and [section
9](#encflow) are enough. Words you do not know can be looked up in the [glossary](../glossary.md).

**Contents**

1. [The form of a river and its three movements](#1-the-form-of-a-river-and-its-three-movements)
2. [Why bars form](#2-why-bars-form)
3. [In a bend, sand settles on the inside and the outside is scoured](#3-in-a-bend-sand-settles-on-the-inside-and-the-outside-is-scoured)
4. [How banks collapse](#4-how-banks-collapse)
5. [Growing meanders or a braided river](#5-growing-meanders-or-a-braided-river)
6. [What happens around a levee that breaks](#6-what-happens-around-a-levee-that-breaks)
7. [What matters most in which situation](#7-what-matters-most-in-which-situation)
8. [What is difficult on a computer](#8-what-is-difficult-on-a-computer)
9. [ENCflow moves the bed, the banks, the land and the levees with separate features](#9-encflow-moves-the-bed-the-banks-the-land-and-the-levees-with-separate-features)
10. [Limits of this kind of computation](#10-limits-of-this-kind-of-computation)
11. [Summary](#11-summary)
- [Addendum: similar words sorted out](#addendum-similar-words-sorted-out)

<a id="forms"></a>

## 1. The form of a river and its three movements

Seen from above, rivers take three main forms: **straight rivers**, **meandering rivers** that wind from side to side,
and **braided rivers**, in which many threads run between bars.

![The three forms of a river, and the three movements: the bed becomes uneven, the bank collapses, the bar is fixed](../../figs/riverbank_forms_en.svg)

Which form a river takes depends on which of the following three movements occur.

1. **The bed becomes uneven.** Where sand piles up there is a **bar**, and where the bed is dug deep there is a
   **pool**.
2. **The banks are cut and collapse.** The flow digs away the foot (**toe**) of the bank, and the soil that
   has lost its support falls.
3. **The deposited sand becomes land.** On a bar that dries when the water falls, plants take root and fine soil
   settles. This is called the **fixation** of the bar.

With movement 1 alone, only the pattern of the bed changes; the river stays where it is. When 1 and 2 occur, the bend
grows or the river widens. When all three come together, the river moves sideways while it keeps its width (section
5). When a levee breaks, 1 and 2 also occur, but far faster (section 6).

The three movements reinforce each other. When a bar forms, the flow is pushed towards the bank. When the bank
collapses, the flow bends more and the bar grows again. The form of the ground changes the flow, and that flow changes
the ground. It is this [feedback](geomorph_guide.md#questions) that shapes a river.

This page, too, uses the following river as its example.

> **The example river**: a river 30 m wide and 2 m deep with a velocity of 1 m/s (discharge 60 m³/s) and a slope of
> 1/3000. In flood it is 4 m deep with a velocity of 1.6 m/s (discharge 190 m³/s).

<a id="bars"></a>

## 2. Why bars form

A bar is a rise of sand or gravel about as large as the river is wide. Bars form even in a river without bends. Bars
that lie alternately along the left and the right bank are called **alternate bars**. In the Alpine Rhine, gravel bars
3 to 4 m high alternate from bank to bank over a reach of 42 km between levees.[^adami16]

### Why bumps grow and why they vanish

![How bars form, and their classes by width, depth and slope](../../figs/riverbank_bars_en.svg)

Suppose that there is a small bump on the bed. The flow avoids the bump, moves to the other side and digs there. The
sand that has been dug settles a little further on and turns the flow back to the first side (panel (a) of the
figure). In this way one bump makes the next. We have explained this only as far as it can be drawn; there are also
studies that work it out from the relation between the weight of the water and the acceleration of the
flow.[^redolfi21]

Gravity, on the other hand, works to remove the bump, because the grains that roll along its side slope drift little
by little down the slope. Which of the two wins is set almost entirely by the ratio of the width of the river to its
depth (panel (b)).

- In a **narrow, deep river** the side slope of the bump is steep, so the sand moves down the slope and the bump
  vanishes.
- In a **wide, shallow river** the slope is gentle, so the bump stays and grows.

### A guide to whether bars form

While the sand of the bed is moving well (a Shields number above about 0.1), the condition for bars can be summed up
fairly well in the following single number.[^kuroki84] $`B`$ is the width of the river, $`h`$ the depth and $`I`$ the
slope of the river.

```math
\frac{B\,I^{0.2}}{h}
```

If this number is below about 7, no bars form. From about 7 to 30 there is one row of alternate bars, and above that
there are two or more rows (panel (c) of the figure; the limits are approximate values read from a figure of the
paper). The slope has little effect, so the quickest thing to remember is **width ÷ depth**.

| Slope of the river | Width ÷ depth at which bars begin to form | Width ÷ depth for two or more rows |
|---|---|---|
| 1/100 | 18 | 75 |
| 1/1000 | 28 | 120 |
| 1/5000 | 38 | 165 |

For the example river, width ÷ depth is usually 15, and 7.5 in flood. The river is deep for its width, so no bars form
where it is straight.

### In real rivers

| River | Place and discharge | The number above | Flow that was seen |
|---|---|---|---|
| Otofuke River (Hokkaido, slope 1/160, gravel) | width 100 m, 350 m³/s | 26 | meandering in one row |
| Same flood | width 120 m, 350 m³/s | 35 | meandering in two rows |
| Same flood | width 180 m, 350 m³/s | 65 | mostly two rows, three where the river is wide |
| Lower Ishikari River (Hokkaido, slope 1/3300, sand) | width 250 m, 2,000 m³/s | 7.1 | meandering in one row |
| Same reach in a great flood | width 250 m, 12,000 m³/s | 4.5 | meandering almost as above (falls in the class without bars) |

In all of these cases the form of the flow was read from aerial photographs.[^kuroki84] In the Otofuke River, **the
width of the river alone changed the number of threads** within one and the same flood. The last row, the Ishikari
River, does not agree with the classification. Even during the great flood of 12,000 m³/s the flow bent along the bars
that were already there. The arrangement of the bars in real rivers agrees with the classification when the depth is
taken not from a rare great flood but at the mean of the largest discharges of each year, or at the discharge that
just fills the low-water channel (the part in which the water usually flows).[^kuroki84]

One bar is about 2.5 to 6 river widths long (when the sand is moving well and there is one row).[^kuroki84]

<a id="bend"></a>

## 3. In a bend, sand settles on the inside and the outside is scoured

When a river bends, the water is pushed outwards. The outward push (centrifugal force) is proportional to the square
of the velocity, so it is strong for the fast flow near the surface and weak for the slow flow near the bed. The water
that has moved outwards raises the surface a little on the outside, and this slope of the surface pushes the water
back inwards. The push back is the same from the surface down to the bed.

- Near the surface the outward push wins, and the water moves outwards.
- Near the bed the inward push wins, and the water moves inwards.

The flow turns while it moves downstream, so it describes a spiral. This sideways flow is called the **secondary
flow**.

![The spiral flow in a bend, and the shape of the bed across the river](../../figs/riverbank_bend_en.svg)

Suppose that the example river bends with a radius of 200 m (trial calculation).[^bendcalc]

| Bend with a radius of 200 m | Usual (depth 2 m) | Flood (depth 4 m) |
|---|---|---|
| How much higher the surface is on the outside than on the inside | 1.5 cm | 3.9 cm |
| Angle by which the flow near the bed points inwards | 4° | 8° |
| Distance a grain moves inwards while it travels 100 m | 7 m | 14 m |

Neither the slope of the surface nor the angle is large enough to be noticed with the eye. Even so, the grains of the
bed roll over long distances, so they gather steadily on the inside. When sand settles on the inside and the outside
is scoured, the bed tilts sideways. Once it is tilted, gravity pulls the grains down the slope, that is, outwards. The
shape of the bed settles at the slope where the flow that carries the sand inwards and the gravity that pulls it
outwards balance.

When the flood of the example river runs through a bend with a radius of 200 m for 20 hours (sand of 1 mm, trial
calculation), the bed of the inner half of the river becomes about 1.3 m higher than that of the outer half (after 20
hours the tilt is still growing). Without these two effects, when the sand is carried only in the direction of the
depth-averaged flow, the difference is at most 0.1 m in the middle of the bend and 0.4 m at its end. The settings are in
section 9.

Two points need care.

- **In a sharp bend the secondary flow levels off.** The angle above is proportional to depth ÷ radius, but in a sharp
  bend it does not become that strong.[^bdv10]
- **It is not fully there as soon as the river enters the bend.** The secondary flow needs a distance of about 10 to
  20 depths to grow.[^struiksma85] In the flood of the example river this is 40 to 80 m.

<a id="banks"></a>

## 4. How banks collapse

When the outside of a bend is scoured, the toe of the bank is dug away as well. What happens next depends on whether
the soil of the bank is sand and gravel or cohesive soil.

![How a bank of sand or gravel and a bank of cohesive soil collapse](../../figs/riverbank_banks_en.svg)

In a **bank of sand or gravel** the grains roll one by one. When the slope becomes steeper than a fixed angle (the
**angle of repose**), the excess slides down and the slope returns to its former angle. The angle is about 30 to
40°.[^nilim904] Moist sand above the water stands somewhat steeper, because films of water pull the grains together.
In experiments with a sand levee it stood at 41 to 59°.[^rifai19]

A **bank of cohesive soil** stands even when it is almost vertical. When it becomes too high, the soil above falls all
at once, still in one block. In the classical calculation of the balance, which assumes that the soil slides on a
plane, a vertical bank can stand up to the following height.[^culmann]

```math
H_c = \frac{4c}{\gamma}\,\tan\!\left(45^\circ+\frac{\phi}{2}\right)
```

$`c`$ is the cohesion of the soil, $`\phi`$ the angle of internal friction and $`\gamma`$ the weight of 1 m³ of soil.
If $`\phi`$ is 25° and $`\gamma`$ is 18 kN/m³, the height is 3.5 m for a soil with a $`c`$ of 10 kPa and 1.7 m for one
with 5 kPa (trial calculation). Real banks have cracks and water pressure in the soil, so they collapse at a lower
height than this.

### Clearing the toe sets the rate of retreat

The fallen soil piles up at the toe and shields it from the flow. The next collapse does not come until the flow has
carried this soil away. What sets the rate of retreat in the long run is not how easily the bank collapses but **how
fast the flow clears the toe**.[^rinaldi08]

As for the time of the collapses, it has long been held that they come when the water level falls: the water that
supported the bank is gone, but the water in the soil has not drained yet. In a computation that combined the cutting
of the toe by the flow with the collapse of the bank, however, collapses occurred again and again while the flood was
still going on.[^rinaldi08]

### How far banks retreat

- **Mean over many years**: in the rivers of the world that are wider than 150 m, the median rate at which the banks
  move is 1.5 m per year. The wider the river, the faster its banks move.[^langhorst23]
- **A single flood**: a manual that sums up about 1,250 cases on the rivers managed by the national government of
  Japan gives the largest width that can be lost in one flood as a multiple of the height of the bank.[^mlit15]

| Width of the river ÷ height of the bank | Slope steeper than 1/300 | 1/300–1/800 | 1/800–1/1200 | Gentler than 1/1200 |
|---|---|---|---|---|
| above 50 (many rows of bars) | 35 times | 20 times | 10 times | 5 times |
| 20–50 (alternate bars) | 20 times | 15 times | 10 times | 5 times |
| 20 or less (no bars) | 10 times | 5 times | 5 times | 5 times |

The values of the table are upper limits that enclose all the cases, not means. If the banks of the example river are
4 m high, the ratio of its width to the height of the bank is 7.5, so the guide to the upper limit in one flood is 5
times the height, or 20 m. The steeper a river is and the more bars it has, the more of its banks can be cut away in
one flood.

<a id="meander"></a>

## 5. Growing meanders or a braided river

If only the outer bank retreats, the river just keeps widening. For a river to bend further while it keeps its width,
**the inner bar has to become land** by as much as the outer bank has retreated.

![What becomes of a river whose inner bar becomes land, and of one whose inner bar does not](../../figs/riverbank_meander_en.svg)

### When the inside becomes land

Sand does not pile up higher than the water surface of the flow. Two things are needed for a bar to become land.

- **There are times when the water has fallen and the bar stands above it.** In a river whose level does not rise and
  fall, the bar stays below the water surface.
- **The next flood does not wash it away.** The roots of plants and the fine soil that fills the gaps hold the sand in
  place.

Experiments have confirmed this as well. When a braided river was made in a wide flume and plants were grown on it,
the flow gathered into a single thread.[^tal07] To keep a gravel-bed river meandering in an experiment, the banks had
to be stronger than the bed, and fine soil had to fill the channels behind the bars.[^braudrick09] Meanders in land
without vegetation move about 10 times as fast as meanders in vegetated land.[^ielpi20]

### What follows where it becomes land

The bends shift downstream while they grow, because the bank is cut most not at the apex of the bend but a little
downstream of it. In time the base of the bend (the **neck**) becomes narrow, and when the water breaks through the
neck, the flow moves to the shorter way. This is a **cutoff**. When sand has blocked both ends of the bend that is
left behind, it becomes an **oxbow lake**.

- On the middle Sacramento River in California, the banks were cut back by 4.6 m per year on average from 1896 to 1974.
  The bends move downstream and are cut off from time to time.[^usgs77]
- Of five cutoffs observed on the Powder River in Montana, only one was completed in a single flood. The others took
  several floods.[^gay98]

### What follows where it does not

If the inside does not become land, the river widens by as much as the bank has retreated and becomes shallower. The
ratio of width to depth grows, so the rows of bars increase according to the classification of section 2, and the
river comes closer to a braided one. The same classification explains why the arrangement of the bars changes after a
river has been widened by construction work.

<a id="breach"></a>

## 6. What happens around a levee that breaks

The breaking of a levee (a **levee breach**) proceeds in the same way as the collapse of a bank: the toe is dug away,
the part above collapses, and the flow carries the fallen soil away. What differs is that the water falls from a much
greater height. A change that takes years on a river bank happens in tens of minutes to hours.

![From the moment the water overtops the levee until the ground around the breach has changed](../../figs/riverbank_breach_en.svg)

### Until the levee breaks

The causes fall into three groups.[^kinu16] In **overtopping** the water flows over the top (crest) of the levee, in
**seepage** the water that has soaked into and under the levee weakens its soil, and in **erosion** the flow of the
river cuts away the river side of the levee. Of the 142 places where levees broke in the East Japan Typhoon of 2019,
the main cause was overtopping at 122 (86 %).[^mlit20]

In overtopping, things proceed in the order of panel (a) of the figure. The record of the Kinu River in 2015 (Joso
City, Ibaraki Prefecture) reads as follows.[^kinu16]

| Time | What happened |
|---|---|
| 11:11 | Water is seen flowing over the levee |
| 12:04 | Scour is seen at the back of the levee (on the land side) |
| about 12:50 | The levee breaks |
| 12:52 | The breach is about 20 m wide |
| 13:36 | About 80 m |
| Final | About 200 m |

### How the breach widens

In an experiment in a full-scale channel, the breach began to widen 13 minutes after the start of the overtopping at a
discharge of 70 m³/s, and after 16 minutes at 35 m³/s. Until then only the back slope and the corner of the crest are
eroded. The widening became rapid after 23 and 32 minutes, and from then on almost all of it went **downstream**
(times read from a figure of the article).[^shimada11] The flow of the river enters the breach with its downstream
momentum and strikes hard against the downstream edge. In laboratory experiments with a sand levee, too, the breach
widened downstream, as the toe of its side was cut away and the part above collapsed again and again.[^rifai17]

### How the ground around it changes

A deep hole forms on the land side, right behind the breach. It is called a **scour hole** (*oppori* in Japanese). The
soil dug from it and the sand from the river settle further on.

| Place | Depth of the scour | Extent of the scour, and the sand that settled |
|---|---|---|
| Kinu River (2015)[^sato16] | about 1.6 m or more | The scour is up to 60 m wide. Little settled within 150–200 m of the levee; at 200–700 m there is a sheet of sand, at most about 80 cm thick near 400 m |
| Six places on the Missouri River (1993)[^schalk97] | 6–16 m | — |
| Mississippi River (1993)[^jacobson97] | up to about 20 m | About 2.2 km long, mean width 350 m. 5.2 million m³ of soil was dug away, and 14 million m³ of sediment settled on the land side |

**The scour is deep because the flow is fast and too little sand arrives.** Suppose that the water surface of the
river is 3 m higher than the ground of the land side. The flow in the breach then reaches about 4.4 m/s (trial
calculation).[^weircalc] That is 2.8 times the velocity of the example river in flood. If the amount of sediment the
flow can carry grows with the cube of the velocity, it is more than 20 times as large. Far less sand than that comes
from the river, so the ground is dug away to make up the difference. Further on, where the flow spreads and slows
down, the sand it can no longer carry settles.

**The more is dug away, the more water flows out.** In a large river whose bed is lower than the land side, the sill
of the flow goes down by as much as the ground is dug, and the outflow grows. In the case of the Mississippi River a
channel 20 m deep formed, and 20 to 30 % of the discharge of the river flowed out.[^jacobson97] The outflow is not set
by the width of the breach alone.

**The river changes, too.** Upstream of the breach the water surface drops and the flow becomes faster, so the bed is
scoured. Downstream of it the discharge is smaller and the flow weaker, so sand settles.

We try this with the flood of the example river (trial calculation). The levee between the river and a land side that
lies 2 m above the river bed is broken over a width of 70 m in the course of 1 hour. The sand of the river and the
soil of the land side are both sand of 0.25 mm. The concentration of the sand that comes from upstream stays as it was
before the breach.

| One and a half hours after the breach began | Computation with fixed ground | Computation with moving ground |
|---|---|---|
| Discharge through the breach | 126 m³/s | 161 m³/s |
| Right behind the breach | — | Scour of up to 1.9 m. It is deeper than 0.1 m as far as 70 m from the levee |
| Further on | — | 0.1–0.2 m of sand settles at 110–170 m (closer to the levee on both sides) |
| River bed | — | Up to 0.7 m of sand settles beside the breach, and up to 0.3 m is scoured just upstream |

With moving ground the outflow became about 1.3 times as large. The settings are in section 9.

### How to choose the width

The place, the time and the width of a breach are not set by the water level alone, because they also change with the
soil of the levee and with how long the water keeps flowing over it. The manual for the official maps of areas
expected to be flooded[^mlit15] takes past records as the basis. Where there are none, it obtains the final width
$`y`$ (m) from the width of the river $`x`$ (m) with the following formula (near a confluence there is another
formula).

```math
y = 1.6\,(\log_{10} x)^{3.8} + 62
```

It assumes that half of the width opens as soon as the levee breaks and that the rest opens within 1 hour. The formula
gives 69 m for the example river (30 m wide) and 112 m for a river 300 m wide. Where the levee of the Kinu River
broke, the river is about 300 m wide, and the actual width of the breach was about 200 m. Do not settle on a single
value: **compute several widths and present the result as a range**.

<a id="scenes"></a>

## 7. What matters most in which situation

| Situation | What matters most | Time span | What to look at |
|---|---|---|---|
| Wide gravel river at the foot of the mountains | Two or more rows of bars, and the shifting of the threads | One flood | Which bank the flow strikes, the width that is cut away in one flood |
| Winding river on a plain | Secondary flow, collapse of the banks, fixation of the bars | Years to decades, a little in every flood | Retreat of the outer bank, narrowness of the neck |
| Reach widened by construction work | Bars that form because the ratio of width to depth has become larger | Several floods | Position of the new bars, the bank along which the water becomes deep |
| Until a levee breaks | Overtopping water that cuts the back slope and its lowest part (the **toe**) | Tens of minutes to hours | Depth of the water over the crest, and how long it lasts |
| Around a breach | Scour by the fast flow, and deposition further on | Hours to days | Outflow, depth of the scour hole, thickness of the sand |

Problems for which one flood is enough can be computed with the movements of the bed and the banks alone. Problems
longer than a few years also need the fixation of the bars and floods that come again and again.

<a id="numerics"></a>

## 8. What is difficult on a computer

**1. The bank becomes a staircase of cells.** Computations divide the river and its banks into small pieces. When
they are divided like a checkerboard, one of the squares is called a **cell** and all of them together the **grid**.
The line of the bank follows the boundaries of the cells, so an oblique bank becomes a staircase, and its retreat, too,
goes one cell at a time. At the corners of the stairs the flow is disturbed, and holes that do not exist in reality can
form. Unless the river is about 10 cells wide, the shape of its cross-section cannot be represented (our own guide).

**2. The grid spacing fixes the slope of the bank.** When a bank 4 m high stands at 30°, its slope is 7 m long
horizontally. With cells of 5 m it is represented by one or two cells. If the difference in height between
neighbouring cells is too large, the bank collapses as soon as the computation starts and fills the river bed.

**3. The height of the bars changes with the strength of the correction.** How strongly gravity pulls the sand down a
slope is set by an empirical coefficient. If this correction is made weaker, channels keep growing narrower and
deeper; if it is made stronger, the bars vanish. It has been reported that many computations use values larger than
the strength measured in experiments in order to keep the channels from becoming too deep.[^baar19]

**4. The strength of the bank and the speed at which a bar is fixed are unknown.** Both change by orders of
magnitude with the kind of soil, the vegetation and the groundwater, and the literature has no standard values. They
are chosen to match the past movement of the banks of the river in question.

**5. Small differences grow large.** Bars, meanders and cutoffs are all phenomena in which small differences reinforce
each other and grow. Even a slight change of the grain size or of the initial bed changes the positions of the bends
and the time at which a neck is cut through. The "where" and the "when" of a single computation are not a prediction
but one example of what can happen.

**6. A levee is thinner than a cell.** Even a levee several metres high has a crest only a few metres wide. Cells of
10 m can represent neither the height of the crest nor the slopes, so the levee is replaced by a wall or by a row of
cells.

**7. The flow just after the breach depends on how the breach is given.** If the width and the depth of the breach are
given all at once, the water stored in the river comes out in one burst, and the discharge just after the breach
becomes too large.

<a id="encflow"></a>

## 9. ENCflow moves the bed, the banks, the land and the levees with separate features

What moves the bed is [bed load](river_sediment.md#encflow), `f_fluvial`. On top of it you add features, only as many
as the movements you want to see. For a levee breach, the time and the width are input; the flow through the breach
and the change of the ground around it are computed.

| Movement | Feature | Idea |
|---|---|---|
| Bars and pools in bends | [`fluv_slope = 1` and `f_secflow = 1`](geomorph.md#cross-sectional-bed-shape-in-bends) | The direction in which the sand moves is turned inwards by the secondary flow and down the slope by gravity |
| Collapse of a bank of sand or gravel | [`f_repose = 1`](geomorph.md#bank-retreat-and-collapse) | Where the slope to the next cell exceeds the angle of repose `repose_phi`, the excess is moved to the lower cell |
| Retreat of a bank of cohesive soil | [`f_berode = 1`](geomorph.md#bank-retreat-and-collapse) | The cell of the bank is lowered at a rate that depends on how far the strength of the flow at the toe exceeds a limit, and the eroded soil is placed at the toe |
| Blocks that fall from the bank | [`f_rockfall = 1`, `rf_bank = 1`](geomorph.md#rockfall-and-talus-f_rockfall), `berode_hcover` | The part above the limiting height falls. While it covers the toe, the erosion of the bank stops |
| Fixation of the bars | [`f_fixation = 1`](geomorph.md#fixation-of-inner-bank-bars) | Fixation advances while the bar is dry, and the sand moves less easily in the next flood |
| Levee | `bank0` or `fn_bank` in [`&list_channel`](channel.md#giving-the-crest) | A wall on the boundary between a channel cell and a land-side cell. It also stops the erosion of the bank |
| Levee breach | [`&list_channel_breach`](channel.md#breach-list_channel_breach) or [`fn_bedmotion`](bedmotion.md#5-application-c-breaching-a-resolved-levee) | The height of the wall, or the ground of the levee cells, is lowered with time |
| Ground around the breach | Breach + `f_fluvial = 1` + `f_suspend = 1` | The floor of the breach is scoured and filled in the same way as the river bed and the land side |

### Movement of the banks

![Cross-section of a bend, bank erosion, collapse to the angle of repose and slump blocks in ENCflow](../../figs/geomorph_bank_en.svg)

Within one update the ground is moved in the following order: the sand is carried, the banks are eroded, the slopes
steeper than the angle of repose collapse, blocks fall, and the suspended load is exchanged. Last, the fixation of the
dry bars is advanced. Both the eroded and the collapsed soil are placed in the cell at the toe and are carried as bed
load from the next update on.

### Two ways of representing a levee and its breach

![Two ways of representing a levee and its breach in ENCflow](../../figs/riverbank_levee_en.svg)

| | (a) Virtual wall | (b) Resolved levee |
|---|---|---|
| Suited to | Levees narrower than a cell; flood computations of a river basin | Cells finer than the width of the levee; the shape of the levee is contained in the ground elevation |
| How to breach it | `br_cell` for the place, `br_series` for the times and the remaining fraction of the crest | [make_breach.py](../../../examples/levee_breach/en/README.md#using-make_breachpy-for-your-own-case) makes the cells to be lowered and the times |
| Floor after the breach | The ground on the two sides at that time | Starts from the lowered height; after that the flow digs it |

### Symbols, settings and output

| Symbol or word on this page | Setting or output of ENCflow | Note |
|---|---|---|
| Strength of the secondary flow (7 × depth ÷ radius) | `sec_nstar` | Default 7. `sec_sat = 1` makes it level off in sharp bends |
| Strength of the pull of gravity | `fluv_mus`, `fluv_muk` | Defaults 1.0 and 0.45 |
| Angle of repose | `repose_phi` | Default 30° |
| Rate at which the flow erodes the bank | `berode_kb` (m/s), `berode_tausc` | `berode_kb` must be given (a calibration value) |
| Height at which blocks fall, $`H_c`$ | `rf_hc` | Must be given. The trial calculation of section 4 is the starting point. Together with `f_repose`, make it smaller than tan(angle of repose) × grid spacing (2.9 m for 30° and 5 m) |
| Time until a bar is fixed | `fix_tfix` (hours), `fix_ctau` | Both must be given. The former is a guide to the time from drying to fixation. The latter is not a time: it sets how many times higher the threshold of motion of the sand becomes where the bar is fixed (1 + `fix_ctau` times) |
| Width and time of the breach | `br_cell`, `br_series` | Times in minutes; the remaining fraction of the crest goes from 1 to 0 |
| Change of the bed and the banks | Ground elevation `Z0001…` (`f_out_z = 1`) | `Z0001… − Z0000` |
| Degree of fixation, thickness of the fallen blocks (**slump blocks**) | `Fx0001…`, `Ht0001…` | Written only when the feature is used |
| Discharge through the breach | [Flux transects](record.md#flux-transects-time-series-of-crossing-discharge) | Placed along the line of the levee |

### How the difficulties are dealt with

| Difficulty of section 8 | What ENCflow does | Explanation |
|---|---|---|
| 1, staircase of the bank | Both water and sand are exchanged with the neighbouring cells in 8 directions, along the axes and the diagonals. The deep holes at the corners of the stairs become shallower when `sec_rmax` limits the secondary flow | [Direction of transport](sediment.md#direction-of-transport-bend-correction) |
| 2, slope of the bank | Nothing. Make the initial bank gentler than the angle of repose | [Bank retreat and collapse](sediment.md#bank-retreat-and-collapse) |
| 3, strength of the correction | The coefficients of the literature are the defaults. We do not recommend making them stronger to obtain a fit | same as above |
| 4, strength of the bank, speed of fixation | Nothing. Calibrate `berode_kb` and `fix_tfix` from the past movement of the banks | [Fixation](sediment.md#fixation-f_fixation) |
| 5, small differences | Nothing. Run several computations with a changed grain size or initial bed and compare them | [Tests and examples](geomorph.md#tests-and-examples) |
| 6, thin levees | Virtual walls. They keep the height of the crest whatever the grid spacing | [Levees](channel.md#giving-the-crest) |
| 7, just after the breach | Lower the remaining fraction over time | [Limits of breaches](channel.md#limits-of-breaches) |

### Choosing the settings

| Situation | Settings | Reason |
|---|---|---|
| Bars of a straight river | `f_fluvial = 1`, `fluv_slope = 1` | Without the correction for gravity, nothing works to remove the bumps |
| Pools and bars of a winding river | Add `f_secflow = 1` to the above | The two are used as a pair. With only one of them, the slope of the bed across the river does not come to a balance |
| Retreat of a bank of sand or gravel | Add `f_repose = 1` to the above | Once the toe is scoured, the collapse alone makes the bank retreat. Do not add `berode_kb`, which would count the same retreat twice |
| Retreat of a bank of cohesive soil | Add `f_berode = 1` to the above | For a bank that falls in blocks, also `f_rockfall = 1` and `rf_bank = 1`. If `rf_hc` is too large, `f_repose` brings the slope down first and no block falls (table above) |
| Meandering over many years | Add a discharge that alternates between floods and low water, `f_fixation = 1` and `morfac` to the above | Under a constant discharge the bars are not fixed, and the river only widens |
| Flooding from a levee breach | `&list_channel`, `&list_channel_breach` (write `fn_channel = '-'` in `&list_sysparam` too) | Keep the ground fixed at first, and compare several widths and times |
| Scour and deposition around a breach | Add `f_fluvial = 1`, `fluv_slope = 1`, `f_suspend = 1` and `f_esform = 4` to the above | Most of the soil that is dug away is sand carried in suspension. The entrainment formula changes the shape of the channel |

For **one flood in a winding river**, start from the following settings.

```
&list_sysparam
  fn_enc      = '-'     ! reads &list_enc below; without it f_inflow_edge has no effect
  fn_geomorph = '-'     ! reads &list_geomorph below
  f_out_z     = 1       ! writes the height of the bed
  …                     ! the other settings are those of the flow computation
/
&list_enc
  f_inflow_edge = 2     ! keeps the bed right beside the inlet from being scoured on and on
  …
/
&list_geoinfo
  sd0 = 10.0            ! soil depth (thickness of the erodible soil, m), bed and banks alike
  …
/
&list_geomorph
  f_fluvial   = 1       ! bed load
  fluv_d50    = 0.001   ! sand of 1 mm
  fluv_bcfeed = 1       ! feeds just enough sand to hold the bed at the inlet
  fluv_slope  = 1       ! gravity pulls the sand down the slope
  f_secflow   = 1       ! the secondary flow carries the sand inwards
  f_repose    = 1       ! collapses slopes steeper than the angle of repose
/
```

When the flood of the example river runs for 20 hours with these settings through a bend of 90° with a radius of 200
m, the following can be seen (trial calculation; 5 m cells, that is, 6 cells across the bed of 30 m, coarser than the
guide of section 8).

- **The bed on the inside of the bend becomes about 1.3 m higher than on the outside** (0.9 to 1.6 m, depending on the
  place). Without `fluv_slope` and `f_secflow` the difference is at most 0.1 m in the middle of the bend and 0.4 m at its
  end. These are the values after 20 hours; the difference is still growing.
- **The width of the water surface in the bend grows from 40 m (the bed of 30 m and the slopes of the two banks) to 45 to
  47 m.** Without the two it is 40 to 41 m. The width grows because the outer toe is scoured and the bank collapses. The
  width of the straight reach upstream does not change.
- **If the initial bank is steep, it collapses as soon as the run starts.** When a bank 4.6 m high was raised within
  one cell (5 m), its slope was 43°, above the angle of repose of 30°, and 8,000 m³ collapsed in the first hour. The
  collapse went on, the bed had risen by 1.2 m on average after 20 hours, and the result is of no use. With steps of 2.3 m
  per cell (25°) the banks lost only 1,100 m³ in the first hour, and the bed rose by 3 cm on average.

For **a levee breach**, start from the following settings.

```
&list_sysparam
  fn_boundary = '-'     ! reads &list_bound_inflow below
  fn_channel  = '-'     ! reads &list_channel and &list_channel_breach below
  fn_geomorph = '-'     ! reads &list_geomorph below
  f_out_z     = 1       ! writes the ground elevation
  …
/
&list_geoinfo
  fn_rw = 'rw.txt'      ! 1 for the cells of the river, 0 elsewhere
  sd0   = 15.0          ! soil depth (thickness of the erodible soil, m), river bed and land side alike
  …
/
&list_bound_inflow
  inflow_cs(1:2,1,1) = 0.0,   3.0e-4   ! sand from upstream: (time in min, concentration by volume)
  inflow_cs(1:2,2,1) = 1.0e7, 3.0e-4   !   held at the concentration of the river before the breach
  …
/
&list_channel
  bank0 = 2.5           ! height of the levee (m), measured from the ground of the neighbouring land side
  …
/
&list_channel_breach
  br_cell(:,1)     = 53, 3, 53, 4   ! site 1: channel cell (column, row), land-side cell (column, row)
  br_series(:,1,1) = 10.0, 1.0      ! (time in min, remaining fraction of the crest)
  br_series(:,2,1) = 20.0, 0.0      !   breaks within 10 minutes
  …                                 ! list the neighbouring cells, too, for the full width of the breach
/
&list_geomorph
  f_fluvial   = 1
  fluv_d50    = 0.00025 ! sand of the river and of the land side, 0.25 mm
  fluv_bcfeed = 1
  fluv_slope  = 1       ! gravity pulls the sand down the slope
  f_suspend   = 1
  susp_d50    = 0.00025
  f_esform    = 4       ! formula for the transport rate in rivers
/
```

The table of section 6 is the result of these settings (10 m cells, with 3 cells across the river; the 40 m in the
middle break in the first 10 minutes and the remaining 30 m in the next 50 minutes).

- **Compare it with a computation on fixed ground.** Without `fn_geomorph` in `&list_sysparam` and without `inflow_cs`
  the ground stays fixed. In a river whose bed is lower than the land side, as in this example, the outflow can fall
  short even with moving ground. Add a computation on ground with an assumed scour as well, and read the outflow from
  the range (the example of the Mississippi River below).
- **Give the sand from upstream with the concentration before the breach.** `inflow_cs_eq = 1`, which brings in the
  concentration that suits the flow at the inlet, brings in too much sand, because the flow at the inlet, too, becomes
  faster when the breach lowers the water surface. In a trial calculation the bed near the inlet rose by up to 1.6 m. The
  outflow was almost the same.

### Seeing it in examples

![Example of a meandering river. Change of the bed after 100 and 200 hours in the computations with sediment feed and fixation](../../../examples/meander/en/figs/feed.webp)

*A computation that alternates between floods and low water and fixes the dry bars
([examples/meander](../../../examples/meander/en/README.md#sediment-feed-stopping-degradation-and-raising-bars-to-floodplain-level)).
The upper two panels show the state after 100 and 200 hours: land grows on the inside (brown), the outside is scoured
(blue), and the bends bulge outwards. The lower two panels are a computation that adds fine soil carried in
suspension. The river is 20 m wide at the start, and the cells are 2 m.*

| Example | When something is changed | What it shows |
|---|---|---|
| Fixation of the bars in a meandering river ([meander](../../../examples/meander/en/README.md#varying-discharge-and-fixation-the-inner-bank-becomes-land)) | **A case with a difference.** Under a constant discharge the river widens from 20 m to 30 m in 200 hours. With a varying discharge alone it becomes 26 m, and with fixation as well 24 m | Most of the smaller widening comes from halving the time of strong flow. With fixation, land stays on the inside and the river moves while keeping its width (its centre moves 17 m instead of 14 m) |
| Soil of the banks of the same river ([same example](../../../examples/meander/en/README.md#constant-discharge-outer-bank-retreat-and-widening)) | **A case with a difference.** With banks of cohesive soil it is 28 m. When blocks may fall as well, it is 31 m, no different from banks of sand (30 m) | The height set for the falling blocks can matter more than the strength of the bank |
| Shielding of the toe in the same river (same as above) | **A case with no difference.** When the falling of blocks and the cover they give to the toe are both added, the volume that the flow erodes from the banks goes from 373 m³ to 370 m³ and hardly decreases | Under these conditions the blocks protect the toe only a little |
| Cutoff of a bend ([meander_cutoff](../../../examples/meander_cutoff/en/README.md#with-a-flood-overbank-flow-cuts-shortcuts)) | **A case with a difference.** With a flood peak of 40 m³/s the bend is cut off; with 25 m³/s it is not | The amount of water that flows over the neck decides whether it can carve a short cut |
| Flooding from a levee breach ([levee_breach](../../../examples/levee_breach/en/README.md#results)) | **A case with a difference.** With overtopping alone, 100,000 m³ of water enters the land side. With a breach it is 4.79 million m³, and 2.57 million m³ if the breach comes 1 hour later | A different time of the breach can halve or double the volume of the flood |
| Laboratory experiment with a sand levee ([breach_flume](../../../examples/breach_flume/en/README.md#discharge-and-channel-level-tests-38-and-53)) | **A case with a difference.** With only the measured width given, the discharge just after the breach (60–100 s) is 1.7–2.4 times the measured one. With the height of the floor also given as measured, it is 1.2 times | The flow just after the breach is set by how much of the floor is still left |
| The same experiment after the widening (same as above) | **A case with little difference.** The discharge over 200–600 s is 0.97–1.15 times the measured one, whichever way the breach is given | Once the breach has widened fully, its discharge is set almost entirely by the flow that enters the channel (80 to 90 % of it). The way the breach is given shows in the water level of the channel rather than in the discharge |

![Example of the breach on the Mississippi River. The survey after the flood and the computed change of the bed](../../../examples/breach_mississippi/en/figs/bed.webp)

*The breach on the Mississippi River in 1993
([examples/breach_mississippi](../../../examples/breach_mississippi/en/README.md#shape-of-the-scour)). (a) is the
survey, (b) and (c) are the computation with the transport formula for rivers (`f_esform = 4`), and (d) is a computation with
another way of carrying the suspended load and another formula. The volume and the area of the scour are close to the
survey, but the deep channel comes out narrower and shorter than surveyed.*

| How the ground is given for the Mississippi River in 1993 | Discharge through the breach (ratio to the measurement) |
|---|---|
| Ground that cannot be eroded | 0.48 times |
| Ground moved by sediment transport (`f_esform = 4`; the river bed does not move, and no sand comes from upstream) | 0.71 times |
| Same moving ground, with `f_esform = 2` (Itakura–Kishi formula) and without the suppression of the sideways smearing of the suspended load (`f_scalar_flux = 0`) | 0.57 times |
| Scour measured after the flood, given from the start | 1.07 times |

In this river, whose bed is lower than the land side, the discharge fell short of the measurement even with moving
ground. Compute the discharge with both **ground that cannot be eroded** and **ground with an assumed scour**, and
present it as a range.

### Limits that remain with this computation

- **The time, the place and the width of a breach are not predicted.** In a computation in which the flow also eroded
  the levee, the width after 10 minutes was 1.1 times the measured one in the experiment with a sand levee.
  However, it becomes 0.3 to 0.5 times when the angle of collapse is changed from 33° to 60°. The direction in which
  the breach widens also differs from the measurement
  ([breach_flume](../../../examples/breach_flume/en/README.md#when-the-flow-also-erodes-the-levee)). The agreement is
  no evidence that the breach can be predicted.
- **The soil of the collapsed levee is not counted.** A virtual wall has no volume, and with a resolved levee the soil
  of the lowered part disappears. In the experiment with a sand levee, the computed floor of the breach was 3 to 8 cm
  lower than measured (the levee is 30 cm high).
- **The scour hole becomes too narrow.** In the example of the Mississippi River, the channel deeper than 5 m was half
  as wide as surveyed and two thirds as long. The process by which the sides of the channel collapse and widen it is
  not represented well enough.
- **The secondary flow becomes strong as soon as the river enters a bend.** The distance it needs to grow (section 3)
  is not counted. Where a bend is about as long as that distance, the difference between the inside and the outside is
  overestimated.
- **The bank is eroded by the depth-averaged flow at its toe.** Eddies created by the shape of the bank and water that
  seeps out of the bank above the water surface are not included.
- **The thickness of cohesive soil and the kinds of plants are not distinguished.** The strength of the banks is one
  value for the whole domain, and fixation is a single degree from 0 to 1.
- **The speed of meandering has not been compared with real rivers.** The river of the example is schematic, and even
  with the same settings the shape of the bends changes when the compiler is changed
  ([notes](../../../examples/meander/en/README.md#notes)).

<a id="limits"></a>

## 10. Limits of this kind of computation

As long as a depth-averaged flow and empirical transport formulas are used, the following cannot be represented.

- **Water inside the levee.** For breaches by seepage (piping, in which soil escapes from under the levee, and sliding
  of a slope weakened by the water that has soaked in), neither the time nor the place can be obtained.
- **How falling water digs.** The water that falls behind the levee goes almost straight down and digs deep at the
  toe. A depth-averaged flow counts only the water that moves sideways.
- **Holes at the foot of bridge piers, spur dikes and revetments.** The holes dug by the downward flow and the eddies
  that arise where the water strikes an object do not come out of the flow on the grid.
- **Overhangs and cracks of the bank.** A bank that has been undercut and juts out cannot be represented by ground
  that has only one height per cell.
- **The position of the river decades ahead.** Small differences grow (section 8), so "where the river will flow" in
  the distant future is not determined. What can be said is the tendency of the width and of the size of the bends,
  and the range of what can happen.

<a id="summary"></a>

## 11. Summary

- The form of a river is set by three movements: **the bed becomes uneven, the banks collapse, and the bars become
  land**. The three reinforce each other through the flow.
- Whether bars form is set almost entirely by **width ÷ depth**. With a slope of 1/1000 there is one row above 28, and
  there are two or more rows above 120.
- In a bend, the flow near the bed pulls the sand **inwards** and gravity pulls it down the slope (**outwards**). The
  shape of the bed settles at the slope where the two balance.
- The rate of bank retreat is set not by how easily the bank collapses but by **how fast the flow clears the toe**.
- If the inner bar becomes land, the river keeps its width and **meanders**; if it does not, the river widens and
  comes closer to a **braided** one.
- When a levee breaks, a **scour hole** is dug right behind it, and sand settles further on. In a river whose bed is
  lower than the land side, the more is dug away, the more water flows out.
- In ENCflow, the correction for bends, the collapse of the banks and the fixation of the bars are added to bed load.
  For a levee breach, give the time and the width. Compute the outflow with ground that cannot be eroded, with ground
  moved by sediment transport and with ground with an assumed scour, and present the result as a range.

[Back to the figure of section 1](#forms) · [Guide map to sediment and landform change](geomorph_guide.md) · [River
sediment and bed change](river_sediment.md) · [Sediment and landform chapter](geomorph.md) · [Levee breaches in the
channel chapter](channel.md#breach-list_channel_breach) · [Example meander](../../../examples/meander/en/README.md) ·
[Example breach_mississippi](../../../examples/breach_mississippi/en/README.md)

---

<a id="words"></a>

## Addendum: similar words sorted out

### A.1 Words for bars

| Word | Meaning |
|---|---|
| alternate bars, single-row bars | One row of bars that lie alternately along the left and the right bank |
| double-row bars, multiple-row bars | Two or more rows of bars within the width of the river. When the water falls, the flow becomes braided |
| forced bars | Bars that form at a place that does not change, such as the inside of a bend. In the Alpine Rhine, bars that do not move are seen around bends and the like, and bars that move downstream are seen elsewhere[^adami16] |
| dunes, ripples | Much smaller waves of sand, whose size is set by the depth or by the grain size. Unlike bars, they change the resistance to the flow |

### A.2 Words for banks and levees

| Word | Meaning |
|---|---|
| bank erosion | The bank is eroded, collapses and retreats |
| crest | The flat top of a levee |
| front slope, back slope | The slopes of a levee. The front faces the river, the back faces the land side |
| toe | The lowest part of a slope. In overtopping, the scour starts at the back toe |
| land side, river side | The side protected by the levee, and the side of the river. In Japanese they are called *teinaichi* ("land inside the levee") and *teigaichi* ("land outside the levee"). Seen from the river, this feels the wrong way round, so take care |
| scour hole | The deep hole dug right behind a breach. It can remain as a pond |

### A.3 Terms on this page and in the documents of ENCflow

| Name on this page | Documents and settings of ENCflow |
|---|---|
| correction by which gravity pulls the sand down the slope | bed-slope correction of the bed-load direction (`fluv_slope`) |
| thickness of the slump blocks | talus `Ht` |

## References

[^adami16]: Adami, L., Bertoldi, W. and Zolezzi, G. (2016): Multidecadal dynamics of alternate bars in the Alpine Rhine River. *Water Resources Research*, 52(11), 8938–8955. doi:10.1002/2015WR018228. (from the abstract)
[^redolfi21]: Redolfi, M. (2021): Free alternate bars in rivers: key physical mechanisms and simple formation criterion. *Water Resources Research*, 57(12), e2021WR030617. doi:10.1029/2021WR030617. (from the abstract; the condition for bars is expressed with the ratio of width to depth, the Shields number and the relative depth)
[^kuroki84]: Kuroki, M. and Kishi, T. (1984): Regime criteria on bed forms and flow patterns in alluvial streams. *Bulletin of the Faculty of Engineering, Hokkaido University*, 118, 47–58 (in Japanese). <https://hdl.handle.net/2115/41840> (the classes are from Fig. 8, the length of the bars from Fig. 9, the real rivers from section 2 and Figs. 10–13)
[^bendcalc]: The difference in the level of the surface is velocity² × width ÷ (acceleration of gravity × radius). The angle assumes that the sideways velocity of the flow near the bed is 7 × depth ÷ radius times its downstream velocity. The coefficient 7 is from Engelund, F. (1974): Flow and bed topography in channel bends. *J. Hydraul. Div. ASCE*, 100(HY11), 1631–1648 (the text was not checked; as cited in Asahi et al. 2013, *J. Geophys. Res. Earth Surf.*, 118(4), 2208–2229)
[^bdv10]: Blanckaert, K. and de Vriend, H. J. (2010): Meander dynamics: A nonlinear model without curvature restrictions for flow in open-channel bends. *J. Geophys. Res.*, 115, F04011. doi:10.1029/2009JF001301.
[^struiksma85]: Struiksma, N., Olesen, K. W., Flokstra, C. and de Vriend, H. J. (1985): Bed deformation in curved alluvial channels. *J. Hydraul. Res.*, 23(1), 57–79. doi:10.1080/00221688509499377. (the distance is the value for a Chézy coefficient of 50 m^1/2/s)
[^nilim904]: National Institute for Land and Infrastructure Management (NILIM), Japan (2016): Manual of technical standard for establishing sabo master plan for debris flow and driftwood. *Technical Note of NILIM*, 904 (in Japanese). <https://www.nilim.go.jp/lab/bcg/siryou/tnn/tnn0904pdf/ks0904.pdf> (range of the angle of internal friction of soil and stones; used here as a guide to the angle of repose of loosely deposited material)
[^rifai19]: Rifai, I. et al. (2019): Flow and detailed 3D morphodynamic data from laboratory experiments of fluvial dike breaching. *Scientific Data*, 6, 53. doi:10.1038/s41597-019-0057-y. (the angles were obtained in [breach_flume](../../../examples/breach_flume/en/README.md#when-the-flow-also-erodes-the-levee) from the published data of the terrain)
[^culmann]: Culmann's formula, an upper limit of the height that ignores cracks and the pressure of the water in the soil. We confirmed the formula by solving the balance of a wedge numerically for varying slopes. That it has been used to compute the stability of river banks is taken from a table in Rinaldi and Darby (2008) below
[^rinaldi08]: Rinaldi, M. and Darby, S. E. (2008): Modelling river-bank-erosion processes and mass failure mechanisms: progress towards fully coupled simulations. In: *Gravel-Bed Rivers VI*, Elsevier, 213–239. doi:10.1016/S0928-2025(07)11126-3. (for the idea that the clearing of the toe sets the retreat, it cites Thorne 1982)
[^langhorst23]: Langhorst, T. and Pavelsky, T. (2023): Global observations of riverbank erosion and accretion from Landsat imagery. *J. Geophys. Res. Earth Surf.*, 128(2), e2022JF006774. doi:10.1029/2022JF006774. (from the abstract; 370,000 km of rivers, examined with satellite images of up to 20 years)
[^mlit15]: Ministry of Land, Infrastructure, Transport and Tourism (MLIT), Water and Disaster Management Bureau et al. (2015): Manual for preparing maps of areas expected to be flooded, 4th edition (in Japanese; the title is translated here). <https://www.mlit.go.jp/common/001097665.pdf> (the width of breaches is on pp. 18–19, the width of bank erosion on pp. 25–27)
[^tal07]: Tal, M. and Paola, C. (2007): Dynamic single-thread channels maintained by the interaction of flow and vegetation. *Geology*, 35(4), 347–350. doi:10.1130/G23260A.1. (from the abstract)
[^braudrick09]: Braudrick, C. A., Dietrich, W. E., Leverich, G. T. and Sklar, L. S. (2009): Experimental evidence for the conditions necessary to sustain meandering in coarse-bedded rivers. *Proc. Natl. Acad. Sci. USA*, 106(40), 16936–16941. doi:10.1073/pnas.0909417106. (from the abstract)
[^ielpi20]: Ielpi, A. and Lapôtre, M. G. A. (2020): A tenfold slowdown in river meander migration driven by plant life. *Nature Geoscience*, 13(1), 82–86. doi:10.1038/s41561-019-0491-7. (from the abstract)
[^usgs77]: Brice, J. (1977): Lateral migration of the middle Sacramento River, California. *U.S. Geological Survey Water-Resources Investigations*, 77-43. doi:10.3133/wri7743. (from the abstract; the bank erosion is 15 feet per year)
[^gay98]: Gay, G. R. et al. (1998): Evolution of cutoffs across meander necks in Powder River, Montana, USA. *Earth Surf. Process. Landforms*, 23(7), 651–662. (from the abstract)
[^kinu16]: Kinu River Levee Investigation Committee (2016): Report of the Kinu River Levee Investigation Committee. Kanto Regional Development Bureau, MLIT (in Japanese). <https://www.ktr.mlit.go.jp/ktr_content/content/000643703.pdf> (chapter 3; the breach near km 21.0 of the left bank)
[^mlit20]: Technical committee on river levees in the light of the damage by Typhoon No. 19 of 2019 (2020): Report. MLIT (in Japanese; the title is translated here). <https://www.mlit.go.jp/river/shinngikai_blog/teibou_kentoukai/dai01kai/pdf/sankou1.pdf>
[^shimada11]: Shimada, T., Yokoyama, H., Hirai, Y. and Miyake, H. (2011): Levee breach experiment by overflow at the Chiyoda Experimental Channel. *Civil Engineering Journal (Doboku Gijutsu Shiryo)*, 53(6), 18–21 (in Japanese). <https://www.pwrc.or.jp/thesis_shouroku/thesis_pdf/1106-P018-021_shimada.pdf>
[^rifai17]: Rifai, I. et al. (2017): Overtopping induced failure of noncohesive, homogeneous fluvial dikes. *Water Resources Research*, 53(4), 3373–3386. doi:10.1002/2016WR020053. (from the abstract)
[^sato16]: Sato, Y., Miyachi, Y., Tanabe, S., Komatsubara, J. and Naya, T. (2016): Investigation of flood deposits in Joso City, Ibaraki Prefecture, caused by the Kanto–Tohoku Gouu (Torrential Rain) in September 2015. *GSJ Chishitsu News*, 5(1), 1–6 (in Japanese). <https://www.gsj.jp/data/gcn/gsj_cn_vol5.no1_1-6.pdf>
[^schalk97]: Schalk, G. K. and Jacobson, R. B. (1997): Scour, sedimentation, and sediment characteristics at six levee-break sites in Missouri from the 1993 Missouri River flood. *U.S. Geological Survey Water-Resources Investigations Report*, 97-4110.
[^jacobson97]: Jacobson, R. B. and Oberg, K. A. (1997): Geomorphic changes on the Mississippi River flood plain at Miller City, Illinois, as a result of the flood of 1993. *U.S. Geological Survey Circular*, 1120-J. <https://pubs.usgs.gov/publication/cir1120J>
[^weircalc]: Calculation of the largest discharge of the flow over a wide weir. With H = 3 m as the difference between the water surface and the ground, the depth is two thirds of H, that is 2 m, the velocity is √(9.81 × 2) = 4.4 m/s, and the discharge per metre of width is 8.8 m²/s
[^baar19]: Baar, A. W., Boechat Albernaz, M., van Dijk, W. M. and Kleinhans, M. G. (2019): Critical dependence of morphodynamic models of fluvial and tidal systems on empirical downslope sediment transport. *Nature Communications*, 10, 4903. doi:10.1038/s41467-019-12753-x.
