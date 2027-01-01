# Slope failures and debris flows (primer on sediment disasters)

> English mirror of docs/users_guide/debris_flow.md. The Japanese file is the master copy.

[Back to the sediment and landform chapter](geomorph.md) | [Back to the user's guide index](../users_guide.md) | [Guide map (from the phenomenon to the features)](geomorph_guide.md) | [Debris flow and slope failure (explanation)](massflow.md)

**Why does a slope fail in the rain, and how far does the failed soil come? We take the question in three stages: the
slope fails, the soil flows, and the flow stops.**

This page is a primer for people who want to compute sediment disasters. In heavy rain a mountain slope may fail, and
soil and water may run down the valley as one and reach the houses at its foot. The page explains, in order, what
words such as "factor of safety", "pore water pressure", "equilibrium concentration", "stony type" and "entrainment"
refer to, at which stage each of them matters, and how each is handled on a computer. At the end we look at how
ENCflow computes them.

How the water of a river carries sediment is explained in the [primer on river sediment](river_sediment.md). A debris
flow holds far more sediment: rather than water carrying sediment, soil and water move as a single flow. How to write
the settings is described in the [sediment and landform
chapter](geomorph.md#debris-flow--landslide-f_debris--fn_dbinit--f_slide), and the formulas and the basis of the
defaults in the [explanation](massflow.md).

If you are in a hurry, [the figure of section 1](#forms), the section of the stage you are interested in
([failing](#fail), [flowing](#flow), [stopping](#stop)) and [section 9](#encflow) are enough. Words you do not
know can be looked up in the [glossary](../glossary.md).

> **Not for decisions on evacuation.** The computations on this page are for studying the mechanisms and for comparing
> the effects of different conditions. To find out about the dangers around you, use the maps of sediment disaster
> alert areas published by your local government and the evacuation information issued during heavy rain.

**Contents**

1. [Three kinds of sediment disaster, and three stages](#1-three-kinds-of-sediment-disaster-and-three-stages)
2. [Why does a slope fail in the rain?](#2-why-does-a-slope-fail-in-the-rain)
3. [When does failed soil turn into a flow?](#3-when-does-failed-soil-turn-into-a-flow)
4. [How concentrated and how fast is a debris flow?](#4-how-concentrated-and-how-fast-is-a-debris-flow)
5. [Where does a debris flow stop?](#5-where-does-a-debris-flow-stop)
6. [Relatives of the debris flow](#6-relatives-of-the-debris-flow)
7. [What matters in which situation](#7-what-matters-in-which-situation)
8. [What is difficult on a computer](#8-what-is-difficult-on-a-computer)
9. [ENCflow links failing, flowing and stopping in one computation](#9-encflow-links-failing-flowing-and-stopping-in-one-computation)
10. [Limits of this kind of computation](#10-limits-of-this-kind-of-computation)
11. [Summary](#11-summary)
- [Addendum: similar words sorted out](#addendum-similar-words-sorted-out)

<a id="forms"></a>

## 1. Three kinds of sediment disaster, and three stages

Disasters caused by moving soil on mountains and cliffs are divided into three kinds by the way the soil
moves.[^zencho06]

![How shallow slope failures, landslides and debris flows move, and their numbers in Japan over ten years](../../figs/debrisflow_types_en.svg)

- **Shallow slope failure** (*gake-kuzure*): a steep slope that has been weakened by the rain soaking in suddenly
  gives way. The damage is concentrated right below it.
- **Landslide** (*jisuberi*, in the narrow sense of the word): part of a slope moves slowly downwards under gravity
  and the influence of groundwater. A wide area moves, along a slip surface deep in the ground.
- **Debris flow**: sediment of the slopes and of the valley floor is swept downstream all at once in long or intense
  rain. It reaches houses at the valley mouth, far from the place of the failure.

Of the 15,029 cases that occurred in Japan in the ten years from 2016 to 2025, 73 % were shallow slope failures, 21 %
debris flows and 7 % landslides.[^dosha26]

This page deals with the **shallow failure of slopes**, which lies behind the first kind, and with **debris flows**. A
landslide moves slowly as a mass that keeps its shape, so it does not suit a flow computation ([section 10](#limits)).

### It fails, it flows, it stops

We look at a debris flow in three stages, because both the mechanism at work and the quantities that matter differ
from stage to stage.

![Long section along a valley, with guide values of the slope where a debris flow fails, runs down and deposits](../../figs/debrisflow_zones_en.svg)

| Stage | Question | Quantities that matter | Guide value of the slope of the valley floor[^nilim904] |
|---|---|---|---|
| Fails ([section 2](#fail), [section 3](#mobilise)) | when, where and how deep the slope fails | angle of the slope, thickness (**soil depth**) and strength of the soil, water in the soil | 15° or more |
| Flows ([section 4](#flow)) | how concentrated and how fast it is, and how much it grows on the way | slope of the valley, depth, amount of sediment on the valley floor, amount of water | 10–20° |
| Stops ([section 5](#stop)) | how far it comes and how thick the deposit is | easing of the slope, opening of the valley, volume, grain size | 2–15° |

Where the slope is gentler than 2°, sediment is carried by the ordinary flow of the river. The ranges overlap because,
depending on the volume and the grain size, a debris flow may run or stop on the same slope.

This page uses the following slope and valley as its example. The values are for explanation only; it is not a real
place.

> **The example slope and valley**: on a slope inclined at 35°, a layer of soil 1 m thick lies on rock. The soil
> weighs 18 kN per m³ (when it holds water). The angle that expresses the friction between its grains (the **friction
> angle**) is 35°, and the strength with which its grains stick together (the **cohesion**) is 3 kPa. At the foot of the
> slope runs a valley with a slope of 15°, and beyond the valley mouth spreads a fan with a slope of 5°.

<a id="fail"></a>

## 2. Why does a slope fail in the rain?

### The driving force and the resisting force

Two forces act on the soil of a slope. The **driving force** is the part of the weight of the soil that pulls it down
along the slope. The **resisting force** is the friction on the surface of the rock under the soil (the
**bedrock surface**) and the cohesion of the soil. The friction is proportional to the force with which the soil
presses on the slope. The cohesion is the force that makes the grains stick together; the hold of tree roots on the
soil is counted here as well.

![Forces on the soil of a slope, water in the soil and the factor of safety, and water gathering in hollows](../../figs/debrisflow_slope_en.svg)

The resisting force divided by the driving force is called the **factor of safety** $`F_s`$. Above 1 the soil stays at
rest; below 1 the slope fails.

```math
F_s = \frac{c + (\gamma D - \gamma_w h_w)\cos^2\theta\,\tan\phi}{\gamma D\,\sin\theta\,\cos\theta}
```

$`D`$ is the soil depth, $`\theta`$ the angle of the slope, $`\gamma`$ the unit weight of the soil (when it
holds water), $`\gamma_w`$ the unit weight of water (9.8 kN/m³), $`\phi`$ the friction angle, $`c`$ the cohesion and
$`h_w`$ the depth of the water measured from the base of the soil. The formula assumes a wide slope with the same
angle and the same thickness everywhere.[^montgomery94]

### Water lifts the grains

Rain soaks into the soil and builds up on the rock, which hardly lets water through. Grains under water become lighter
by their buoyancy, and the force that presses on the bedrock surface decreases. The pressure of the water that
fills the spaces between the grains is called the **pore water pressure**; one can also say that the friction
decreases as this pressure rises. The driving force does not decrease, so the factor of safety falls.

For the example slope the result is as follows (trial calculation with the formula above).

| Water in the soil | Factor of safety |
|---|---|
| no water | 1.35 |
| water up to 0.65 m above the rock | 1.00 |
| filled with water to the ground surface | 0.81 |

With the same soil, the amount of water needed for the failure depends on the angle of the slope (b in the figure). A
slope of 25° does not fail even when the soil is filled with water to the surface. At 30° the factor of safety falls
below 1 when 90 % of the soil is filled with water, and at 40° when 38 % is. Soil without cohesion does not fail when
it is dry unless the slope is steeper than the friction angle (35°). When it is filled with water, it fails even on a
slope of 18°, half that angle.

### How many hours of rain does it take?

How much rain is needed to build up 0.65 m of water on the example slope? If the pores that water can enter and leave
make up 20 % of the volume, the answer is 0.65 m × 0.2 = 130 mm. If no water escapes sideways, this takes 13 hours
with rain of 10 mm/h, 4.3 hours with 30 mm/h and 2.6 hours with 50 mm/h.

Real failures tell the same story. If the rain is short, slopes fail when it is strong; if it is long, they fail even
when it is weak. From 2,626 cases around the world, the relation between the intensity and the duration of the rain
has been put into a formula.[^guzzetti08] Many reports put the total rain at which failures begin at 10 to 100 mm, but
there are also values below 10 mm and above 1,000 mm.[^bogaard18] The range is wide because, besides the thickness and
the strength of the soil, **how wet the soil was before the rain** differs. The same paper also points out that a
threshold based only on the amount of rain often predicts a failure where none occurs.

### Where does it fail first?

It fails first in steep places and in **places where water gathers**. In a hollow, a place with the shape of a small
valley, the water in the soil comes together from both sides, so it builds up sooner than on the flat slope around it
(c in the figure).

How much sooner depends on how fast the soil lets water through. We took the example slope with a shallow valley 4 m
deep cut into it (a square with sides of 120 m), let rain of 30 mm/h fall on it, and compared the times at which the
factor of safety falls below 1 (trial calculation with the settings of [section 9](#encflow)).

| How easily the soil lets water through (hydraulic conductivity) | Hollow | Flat slope |
|---|---|---|
| 3 × 10⁻⁵ m/s (hardly) | 4.3 hours | 4.3 hours |
| 3 × 10⁻⁴ m/s | 3.9 hours | 4.4 hours |
| 10⁻³ m/s (easily) | 3.3 hours | 4.8 hours |

In soil that hardly lets water through, there is no difference, because the water hardly moves sideways during the rain.
In soil that lets it through easily, the hollow fails an hour and a half earlier. On a real slope the soil depth and the
strength of the soil also vary from place to place, so the place of the failure cannot be narrowed down to a single
point.

Besides rain, the shaking of an earthquake can also make a slope fail, and so can a river or construction work that
cuts away its foot. This page deals only with shallow failures caused by rain.

<a id="mobilise"></a>

## 3. When does failed soil turn into a flow?

Some failed soil stops at the foot of the slope, and some turns into a debris flow and runs down the valley. The
change of failed soil into a flow is called **fluidisation** (also mobilization). What makes the difference is
**water**.

![Three ways in which a debris flow starts, and the water that soil grains need to become a flow](../../figs/debrisflow_start_en.svg)

### Three ways to start

The ways in which debris flows start are divided into three.[^zencho06]

1. **Failed soil keeps flowing (hillslope failure type).** During the failure the skeleton of soil grains breaks, and
   the grains, carried by the pore water, start to move like a liquid. Two things keep the mass mobile: the pore water
   pressure rises as the soil fails, and the energy of the slide turns into agitation of the grains.[^iverson97a]
2. **A flood sets the sediment of the valley floor in motion (bed movement type).** Water gathers in a steep valley
   and moves the sediment lying on its floor as a whole layer.
3. **A blockage gives way (landslide dam breach type).** Failed soil blocks the valley and holds back water; the water
   overtops it and cuts through it all at once.

### How much water does it take?

Of the volume of deposited soil, about 60 % is grains and 40 % pores. We express how
much sediment a flow holds by the share of the total volume that the soil grains take up (the **volume
concentration**; on this page simply the **concentration**). Soil whose pores are filled with water has a
concentration of 0.6. At this concentration the grains are packed together. On a steep slope the water in the pores
supports them and the soil starts to move, but to keep flowing down to the gentler part of a valley the mixture has to
become thinner.

In Japan, the planning of sabo works (erosion and sediment control) takes the concentration of debris flows to be 0.30
to 0.54.[^nilim904] For 1 m³ of soil (0.6 m³ of grains) to become a flow with a concentration of 0.45, it needs 0.33
m³ of water in addition to the water in its pores. For a concentration of 0.30 it needs 1 m³ (b in the figure).

A debris flow therefore forms easily where soil that has taken up plenty of rain fails and the water of the valley is
added to it. If less water is added, the same amount of failed soil stops nearby (in the trial calculation of [section
9](#encflow), taking away the added water cut the reach nearly in half).

<a id="flow"></a>

## 4. How concentrated and how fast is a debris flow?

### The slope sets the concentration it can carry

In a concentrated flow the grains collide and rub against each other. The more grains there are, the larger the
resistance they cause. The force that pulls the flow down is set by the slope of the valley, so there is a limit to
the concentration at which a flow can keep running down a valley of a given slope. The concentration at which the pull
and the resistance balance is called the **equilibrium concentration**.[^takahashi07]

![Slope of the valley against the equilibrium concentration and the speed of the front](../../figs/debrisflow_conc_en.svg)

```math
c_\infty = \frac{\tan\theta}{s\,(\tan\phi - \tan\theta)}
```

$`\theta`$ is the slope of the valley floor, $`\phi`$ the friction angle of the grains, and $`s = 1.65`$ the weight of
the grains under water divided by the weight of water. In steep valleys the upper limit is 0.9 times the concentration
of deposited soil (0.6).[^tny91] For the example valley the values are as follows (trial calculation).

| Slope of the valley floor | Equilibrium concentration | Speed of a front 2 m deep |
|---|---|---|
| 15° | 0.38 | 8.1 m/s (29 km/h) |
| 10° | 0.20 | 6.6 m/s (24 km/h) |
| 5° | 0.05 | 4.7 m/s (17 km/h) |

The formula above is for a flow whose grains are spread over its whole depth. On slopes gentler than about 8° the
grains gather near the bed, and the concentration that can be carried is smaller than the formula gives.[^tny91] At 5°
it is 0.05, not the 0.09 of the formula (solid line in panel (a) of the figure; the dashed line carries the formula
above on to gentle slopes).

The formula used in sabo planning has the same form, but it takes the water in the pores to be heavier because fine
soil is mixed into it. Its values are therefore higher: 0.53 at 15° and 0.29 at 10° (planning uses 0.30 as the lower
limit).[^nilim904]

**A flow less concentrated than this erodes the valley floor and becomes more concentrated; a flow more concentrated
than this drops the surplus sediment.** This decides both that a debris flow grows on its way down and that it stops
where the slope is gentle.

### It grows on the way

If sediment lies on the valley floor, a debris flow erodes it and takes it in as it runs down. This is called
**entrainment**. In 46 debris flows in basins burned by wildfire, 0.3 to 9.9 m³ of sediment (2.5 m³ on average) was
added per metre of valley.[^santi08]

If an area 20 m wide and 40 m long fails on the example slope, that is 800 m³. If the flow then takes in 2.5 m³ per
metre while it runs down 500 m of valley, it gains 1,250 m³ and becomes 2,050 m³ (trial calculation). Judging the
damage from the failed volume alone may put it too low. In a valley of bare rock there is no sediment to take in, so
the flow does not grow.

### Speed and force

The speeds in the table above come from the following formula, which is used in sabo planning. The resistance
coefficient of the front $`K_n`$ is taken as 0.10, from observations at Yakedake, Namekawa and Sakurajima.[^nilim904]

```math
U = \frac{1}{K_n}\,h^{2/3}\,(\sin\theta)^{1/2}
```

The speed increases with the power 2/3 of the depth and the power 1/2 of the slope. When the depth doubles, the speed
becomes 1.6 times as high.

A flow with a concentration of 0.45 weighs 1.7 times as much as the same volume of water. The force of its impact is
proportional to the weight and to the square of the speed, so it pushes 1.7 times as hard as water of the same depth
and speed.

### The front differs from the rear

A debris flow is not a uniform flow. Large stones gather at the front. There the water in the pores has almost no
pressure, and the friction between the stones acts strongly. The part that follows, rich in fine soil and water, has a
high pore water pressure and moves almost like a liquid.[^iverson97b] The mobile rear pushes the front, which tends to
lag, so the front rises up like a wall.

Debris flows are sometimes divided into the **stony type** and the **mudflow type**, depending on whether stones or
fine soil dominate. The resistance formula differs between the two.

<a id="stop"></a>

## 5. Where does a debris flow stop?

It stops where the slope eases and the valley opens.

![Long section and plan view of the place where a debris flow stops](../../figs/debrisflow_stop_en.svg)

1. **Where the slope eases, the surplus sediment settles.** When the flow leaves the valley of 15° for the fan of 5°,
   the concentration it can carry falls from 0.38 to 0.05. The sediment it can no longer carry settles on the bed.
2. **Spreading makes it thin and slow.** When the flow widens at the valley mouth, its depth decreases. The speed goes
   with the power 2/3 of the depth, so it drops to 0.6 times when the depth is halved.
3. **When the water drains away, it can no longer move.** When the water in the pores runs out ahead, the grains lose
   the support of the water, and the friction between them returns.

The muddy water that remains after the sediment has settled runs on farther. The deposit is in the way of the next
flow, so flows that come later turn aside around it. A fan has the shape of a fan because the direction of the flow
has changed in this way many times.

### How far does the danger reach?

Japanese law sets the following ranges for sediment disaster alert areas.[^keikai]

| Kind | Where it applies | Range of the alert area |
|---|---|---|
| Shallow slope failure | steep slopes of 30° or more with a height of 5 m or more | the slope itself, up to 10 m beyond its upper edge, and from its lower edge as far as twice its height (at most 50 m) |
| Debris flow | downstream of the mouth of a valley where debris flows may occur | where the ground slopes at 2° or more |
| Landslide | an area that is sliding or may slide | the area itself, and beyond it in the direction of the sliding as far as the length of the area (at most 250 m) |

When you try to find by computation how far a debris flow comes, the answer changes greatly with the choice of the
volume, the grain size, the water and the resistance formula. Even when the same amount of soil runs down the same
valley, the choice of the formulas and their coefficients alone changed the reach from 126 m to 585 m (trial
calculation of [section 9](#encflow)). **The line given by a computation must not be used without comparing it with
how far past flows have reached.**

<a id="kin"></a>

## 6. Relatives of the debris flow

There are other phenomena in which sediment or snow comes down a slope as a mass. The table shows how they differ from
a debris flow.

| Phenomenon | How it differs from a debris flow | Quantities that matter most |
|---|---|---|
| **Landslide dam (natural dam) and its breach** | failed soil blocks a river, and water ponds upstream. The water that overtops the blockage cuts through it all at once | height and grain size of the blockage, amount of ponded water |
| **Lahar (volcanic mudflow)** | the material is fine volcanic ash, and it runs far even on gentle slopes. The ash keeps rain from soaking in, so even weak rain can start it | thickness of the ash, how poorly water soaks in, intensity of the rain |
| **Snow avalanche of the flowing type** | it needs no water. Grains of snow flow | amount of snow that breaks loose, angle of the slope it runs on, friction coefficient |
| **Debris avalanche, pyroclastic flow** | the volume is larger by orders of magnitude, and it runs far while dry | volume, friction coefficient |
| **Tsunami caused by a slope failure** | soil that plunges into water pushes up the water surface | volume and speed of the plunge, depth of the water |

With a landslide dam, the time until it gives way is the critical point. Of 63 dams that failed, 22 % gave way within
1 day of forming, and half within 10 days.[^schuster86] If the amount of ponded water and the time until overtopping
are known, one can judge whether there is time for measures such as cutting a channel to drain the water.

<a id="scenes"></a>

## 7. What matters in which situation

| Situation | Main actors | Time span | What to look at |
|---|---|---|---|
| Which slopes become dangerous during the rain | rain soaking in, water gathering in the soil | a few hours to 1 day | where and when the factor of safety falls below 1 |
| How far the failed soil comes | resistance of the flow, deposition at the valley mouth | tens of seconds to 10 minutes | time of arrival, depth, thickness of the deposit |
| How much it grows on its way down the valley | erosion of the valley floor | a few minutes | amount of sediment passing, depth of the erosion of the valley floor |
| Effect of sabo dams (check dams) and of basins that hold back sediment | easing the slope and making more room for deposits | a few minutes to a few hours | amount of sediment that leaves downstream, amount that spills over |
| From the formation of a landslide dam to its breach | blocking, ponding, erosion by the overtopping water | a few hours to a few days | height of the dam, time until it is full, discharge when it gives way |
| The river after the disaster | ordinary sediment transport of a river ([primer on river sediment](river_sediment.md)) | a few days to a few years | how much of the sediment left in the valley moves on downstream |

"Which slopes are dangerous?" and "how far does it come?" are different problems. The first question is answered by
computing how the rain soaks in. The second is answered by computing the flow, after the place and the volume of the
failure have been decided.

<a id="numerics"></a>

## 8. What is difficult on a computer

**1. The thickness and the strength of the soil are not known.** The factor of safety depends on the thickness, the
cohesion, the friction angle and the hydraulic conductivity of the soil. All of these lie underground, vary from place
to place, and can be measured only at a few points. Over a wide area the same values have to be used everywhere, so
the computation only shows "where it is dangerous under these conditions".

**2. The slope is judged one cell at a time.** Computations divide slopes and valleys into small pieces. When they are
divided like a checkerboard, one of the squares is called a **cell** and all of them together the **grid**. The formula
of section 2, on the other hand, is for a wide, uniform slope. A mass that really fails is also held by the soil
around it, so the smaller the mass, the less easily it fails compared with this formula. Failures that slide deep down
along a curved surface cannot be handled with this formula.

**3. When the concentration changes, the nature of the resistance changes.** The front, where stones collide, the
liquid-like rear, and the trailing flow, which is close to water, are all handled in one computation. The speed and
the reach change with the choice of the formulas and of the concentrations at which they are switched.

**4. Stopping is difficult.** In a flow that is stopped by friction, the friction acts against the motion as long as
the flow moves. Once it is at rest, the friction is exactly as large as the pull. If this switch is not handled well,
sediment that should stop keeps moving slowly for ever.

**5. The growth is set by an empirical coefficient.** The coefficient for the rate at which the valley floor is eroded
differs several-fold from soil to soil and cannot be measured in advance. It is chosen to match how much past debris
flows grew.

**6. The valley is narrower than the cells.** When a valley 10 m wide is represented on a grid of 10 m, it becomes a
single row of cells, and an oblique valley zigzags like a staircase. The guide value from the example in section 9 is
3 or more cells across the valley floor.

**7. On steep slopes the depth depends on how it is measured.** At 35°, the depth measured vertically is 1.2 times the
depth measured at right angles to the slope. Unless the depth is the one for which the formula was written, the
friction comes out wrong.

**8. There is little to compare with.** The same debris flow never happens twice in the same valley. Most of the
records that remain are of the extent and the thickness of the deposit; records of the speed and the depth are rare.

<a id="encflow"></a>

## 9. ENCflow links failing, flowing and stopping in one computation

In ENCflow, when debris flow is switched on with `f_debris = 1`, the computation of the water flow becomes a
computation of a flow in which soil and water are mixed. On the ground there are the water $`h`$ and the soil grains
$`h_s`$ (their volume expressed as a thickness), and both are taken to move at the same speed. Where there are no soil
grains, it is the ordinary [shallow water flow](shallow_water.md).

![The chain of calculations from the rain until the sediment stops](../../figs/debrisflow_step_en.svg)

| Step | Feature | Idea |
|---|---|---|
| 1–2 rain soaks in and builds up in the soil | [rain](forcing.md) `fn_precip`, [groundwater](gwflow.md) `fn_gwflow` | rain enters the soil up to the rate at which it can soak in, and the water that builds up on the rock flows to lower places (**lateral flow**, `f_gwlateral`) |
| 3 check for failure | [`f_slide = 2`](geomorph.md#how-to-trigger) | computes the factor of safety of every cell with the formula of section 2. The ground is not moved |
| 4 soil turns into a flow (fluidisation) | `f_slide = 1`, or `fn_dbinit`, which gives the place and the depth of the failure | the soil of the cells whose factor of safety has fallen below 1 is added to the flow together with the water in its pores |
| 5 moves as one | [resistance laws](massflow.md#2-resistance-laws-f_dbres) `f_dbres` | choose from five formulas for debris flows |
| 6 scours and settles | [erosion and deposition laws](massflow.md#3-erosion-and-deposition-laws-f_dbed) `f_dbed` | the exchange with the valley floor follows from the difference between the concentration of the flow and the equilibrium concentration |
| 7 stops | [`f_dbstop = 1`](massflow.md#stopping-f_dbstop-and-pore-water-f_dbwet) | sediment that has become slow, and more concentrated than the flow can carry, goes back to the ground |

You do not have to use all of them. To look only for dangerous slopes, use 1 to 3; to see only where the failed soil
goes, use 4 to 7.

### Symbols, settings and output

| Symbol on this page | Setting or output of ENCflow | Note |
|---|---|---|
| Soil depth $`D`$ | `sd0` (uniform), or `f_sdtype = 1` with `fn_sd` (distribution) | the upper limit both of the depth of the failure and of the depth that can be eroded from the valley floor |
| Cohesion $`c`$ | `slide_c` (Pa) | default 0. For 3 kPa write 3000 |
| Friction angle $`\phi`$ | `slide_phi` for the check of the slope, `db_phi` for the flow (degrees) | defaults 30 and 35. The two are given separately |
| Unit weight of the soil $`\gamma`$ | `slide_gamma` (N/m³) | default 18000 |
| Depth of the water in the soil $`h_w`$ | amount of groundwater `Hg0001…` (`f_out_hg = 1`) ÷ `sy0` | `sy0` is the share of pores that water can enter and leave |
| Factor of safety $`F_s`$ | `Fs0001…`, minimum over the run `Fs9999` (`f_out_fs = 1`) | the slope fails where it falls below 1 |
| Thickness of the soil grains $`h_s`$ | `Hs0001…` (`f_out_hs = 1`) | the concentration is $`h_s/(h + h_s)`$ |
| Depth of the flow | $`h + h_s`$. The maximum over the run is `D9999` (`f_out_dmax = 1`) | not the same as `H`, the depth of the water alone |
| Force of the flow | maximum over the run `F9999` (`f_out_fmax = 1`) | density relative to water × depth × square of the speed |
| Rates of erosion of the valley floor and of deposition on it | `db_delte`, `db_deltd` | coefficients to be fitted to past events |

### Which resistance law goes with which erosion and deposition law

| Pair | Suited to | What decides how it stops |
|---|---|---|
| `f_dbres = 3`, `f_dbed = 3` (Takahashi–Nakagawa) | debris flows rich in stones | the grain size `db_d50` and the coefficient of deposition. Nothing settles while the flow is fast; it settles once the flow slows down. To follow the flow to slopes gentler than about 8°, `f_dbimm = 1` uses the concentration of a flow whose grains gather near the bed |
| `f_dbres = 2`, `f_dbed = 2` (Egashira) | debris flows with stones of a few cm or more | only the concentration and the slope; there is no coefficient to fit |
| `f_dbres = 1`, `f_dbed = 1` (default) | simple estimates | the friction of the grains and the coefficients of erosion and deposition |
| `f_dbres = 4` (Voellmy). `f_dbed` is 1 or 2 for mudflows, 4 for snow avalanches, and 0 or 4 for debris avalanches | mudflows, snow avalanches, debris avalanches | the friction coefficient `db_mu` and the turbulence coefficient `db_xi`[^voellmy55] |
| `f_dbres = 5`, `f_dbed = 0` | pyroclastic flows | a constant retarding force `db_tauy` |

The values for each phenomenon are in the [recommended values](geomorph.md#recommended-values-by-pattern) of the
chapter.

### How the difficulties are dealt with

| Difficulty of section 8 | What ENCflow does | Explanation |
|---|---|---|
| 1 thickness and strength of the soil | nothing. The thickness can be given as a distribution (`f_sdtype = 1` with `fn_sd`). Run computations with different values and look at the range | — |
| 2 judging one cell at a time | the support of the soil around a cell is not counted (the result errs towards failure). For a deep failure, decide its shape and give it with `fn_dbinit` | [Triggering](massflow.md#4-triggering) |
| 3 switching the resistance | the formula is switched according to the concentration and the ratio of the depth to the grain size. Dilute flows go back to the ordinary resistance of water | [Resistance laws](massflow.md#2-resistance-laws-f_dbres) |
| 4 stopping | where the flow is slow, the pull is compared with the friction to decide whether it moves or stays at rest. With `f_dbstop = 1`, sediment that has stopped goes back to the ground | [Rest and onset of motion](massflow.md#2-resistance-laws-f_dbres) |
| 5 growth | fit `db_delte` and `db_deltd` to past events | [Erosion and deposition laws](massflow.md#3-erosion-and-deposition-laws-f_dbed) |
| 6 narrow valleys | the flow also moves diagonally, so even an oblique valley is followed better than in a computation with only 4 directions | [Comparison in the example](../../../examples/debris_fan/en/README.md#valley-orientation-and-grid-coarseness-enc-eight-neighbours-and-four-neighbours) |
| 7 steep slopes | by default, the friction is computed with the speed along the slope and the thickness at right angles to it | [Gravity correction on steep slopes](steep_slope.md) |
| 8 little to compare with | there is an example compared with a flume experiment. No comparison with the survey of a real sediment disaster has been made yet | [debris_fan_flume](../../../examples/debris_fan_flume/en/README.md) |

### Choosing the settings

| Situation | Settings | Reason |
|---|---|---|
| Finding dangerous slopes | `f_debris = 1`, `f_slide = 2`, `f_dbed = 0`, `f_out_fs = 1`, with rain `fn_precip` and groundwater `fn_gwflow` | looks only at the factor of safety, without moving the ground |
| Seeing where failed soil goes | `f_debris = 1`, `fn_dbinit`, a pair of `f_dbres` and `f_dbed`, `f_dbstop = 1`, `f_dbwet = 1` | the place and the volume of the failure are decided first, and only the flow is computed |
| Computing everything from the rain | `f_debris = 1`, `f_slide = 1`, rain and groundwater, a pair of `f_dbres` and `f_dbed`, `f_dbstop = 1`, `f_dbwet = 2` or 3 | the place and the time of the failure, and the water held in the soil, follow from the computation of the rain |
| Breach of a landslide dam | in addition `f_fluvial = 1` | where the overtopping water erodes as a dilute flow, the ordinary sediment transport of rivers handles it |
| Mudflows and lahars | `f_dbres = 4`, `f_dbed = 1` or 2 | for a flow of fine soil, resistance formulas that depend on the grain size cannot be used |

To **find dangerous slopes**, start from the following settings. The table of section 2 was computed with these
settings and with `gw_ksh_mmh` set to 100, 1000 and 3600.

```
&list_sysparam
  fn_precip   = '-'       ! rain (write 30 mm/h in &list_precip)
  fn_gwflow   = '-'       ! groundwater
  fn_geomorph = '-'
  f_out_fs    = 1         ! factor of safety, and its minimum over the run
  …
/
&list_geoinfo
  sd0 = 1.0               ! soil depth (m)
  sy0 = 0.2               ! share of pores that water can enter and leave
  …
/
&list_gwflow
  f_gwvertical = 2        ! compute the infiltration
  f_gwlateral  = 1        ! let the water in the soil flow to lower places
/
&list_gwflow_greenampt
  gw_ksv_mmh = 200        ! rate at which water can soak in (mm/h)
  gw_psif    = 0.0
/
&list_gwflow_lateral
  gw_ksh_mmh = 1000       ! lateral hydraulic conductivity (mm/h). 1000 mm/h is 2.8e-4 m/s
/
&list_geomorph
  f_debris    = 1         ! needed for the check of the slope as well
  f_slide     = 2         ! check only. The ground is not moved
  f_dbed      = 0         ! water flowing on the surface does not erode the soil
  slide_c     = 3000      ! cohesion (Pa)
  slide_phi   = 35        ! friction angle (degrees)
  slide_gamma = 18000     ! unit weight of the soil (N/m3)
/
```

To **see where failed soil goes**, prepare the distribution of the failure depth `dbinit.txt` and start from the
following settings. They are for a debris flow rich in stones. The soil depth must be at least as large as the
depth of the failure. If the valley floor is given a soil depth, it can be eroded too.

```
&list_sysparam
  fn_geomorph = '-'         ! reads &list_geomorph below
  fn_initial  = '-'         ! reads &list_initial below
  f_out_z     = 1           ! writes the ground elevation
  …
/
&list_geoinfo
  f_sdtype = 1
  fn_sd    = 'sd.txt'       ! distribution of the soil depth (m); where it is 0 there is rock and nothing is eroded
  …
/
&list_initial
  f_htype  = 1
  fn_hinit = 'hinit.txt'    ! distribution of the depth of water added to the failed soil (m); without it only the pore water flows
/
&list_geomorph
  f_debris  = 1
  fn_dbinit = 'dbinit.txt'  ! failure depth (m) in every cell; turned into a flow at the start
  f_dbres   = 3             ! resistance of a flow rich in stones
  f_dbed    = 3             ! erosion and deposition; sediment settles when the flow slows down
  db_d50    = 0.3           ! representative size of the stones (m)
  db_delte  = 0.0001        ! coefficient of the rate of erosion
  db_deltd  = 0.5           ! coefficient of the rate of deposition
  f_dbstop  = 1             ! sediment that has stopped goes back to the ground
  f_dbwet   = 1             ! the water in the pores of the valley floor is exchanged as well
/
```

Changing these settings one at a time in the valley of the example
[debris_fan](../../../examples/debris_fan/en/README.md) gives the following results (trial calculation; 10 m grid,
after 10 minutes). 100,000 m³ of soil fails, runs down a valley whose slope eases from 16° to 10°, and comes out onto
a fan that eases from 10° to 2°. The valley floor is rock and cannot be eroded. The added water, 33,000 m³, is given
as the initial depth of water at the place of the failure (`fn_hinit`).

| What is changed | Front of the deposit 10 cm or more thick (distance from the valley mouth) | Houses reached by a flow 1 m or more deep (out of 173) |
|---|---|---|
| The settings above as they are | 248 m | 44 |
| Half the failed volume | 205 m | 13 |
| The failed soil holds only the water in its pores (without the added water) | 135 m | 4 |
| Friction angle `db_phi` of 30 degrees | 249 m | 52 |
| Size of the stones `db_d50` of 0.05 m | 165 m | 20 |
| Default pair of laws (1 and 1), with the default coefficients | 163 m | 0 |
| Pair of Egashira (2 and 2) | 126 m | 23 |
| `f_dbres = 4` and `f_dbed = 0` (`db_mu = 0.2`, `db_xi = 1000`) | 282 m | 52 |
| The same laws with `db_mu = 0.1` and `db_xi = 500` | 585 m | 102 |

- **The choice of the laws and coefficients changes the answer as much as the failed volume does, or more.** Some of
  the differences between the laws are larger than the difference made by halving the volume.
- **Which of them is right cannot be decided from this computation alone.** Choose the one that matches the extent of
  the deposits of past debris flows in that valley or in a similar one.
- **When there is no record to compare with, show a range.** Put computations with different volumes, sizes of the
  stones and laws side by side, and include the one that reaches farthest.

### Seeing it in examples

![Example that runs from slope failure in heavy rain through a debris flow and a landslide dam to the ponding of water](../../../examples/debris_dam/en/figs/sequence.webp)

*An example that links the rain to a landslide dam in one computation
([examples/debris_dam](../../../examples/debris_dam/en/formation.md)). The rain raises the water in the soil (10
minutes), the slope fails and becomes a debris flow (12 minutes), the debris blocks the river (18 minutes), and water
ponds upstream (100 to 200 minutes). The terrain is schematic; the example does not reproduce a particular disaster.*

| Example | When something is changed | What it shows |
|---|---|---|
| Height of a landslide dam ([debris_dam](../../../examples/debris_dam/en/formation.md)) | **A case with a difference.** When the treatment of the water in the pores of the soil is changed, the dam of 13.4 m becomes 8.3–9.1 m high. On a 5 m grid, no setting gives a dam as high as that on the 10 m grid | both the water that the failed soil carries out and the water that enters the pores where the soil stops change the place and the shape of the deposit. A finer grid does not necessarily give a more correct result |
| Breach of a landslide dam ([debris_dam](../../../examples/debris_dam/en/breach.md)) | **A case with a difference.** With different amounts of ponded water, the peak outflow is 307–713 m³/s. When the grain size is raised from 3 cm to 10 cm, it falls from 483 to 223 m³/s | the amount of water and the grain size matter |
| Orientation of the valley and the grid ([debris_fan](../../../examples/debris_fan/en/README.md#valley-orientation-and-grid-coarseness-enc-eight-neighbours-and-four-neighbours)) | **A case with no difference.** When the flow can also move diagonally (the default of ENCflow), the sediment that reaches the fan on a 10 m grid is 0.98–1.02 times that on a 2.5 m grid, whatever the orientation of the valley | with 3 cells across a valley floor 30 m wide, the amount that arrives does not change. When the flow can move only along the rows and columns, it drops to 0.73–0.95 times |
| Mudflow of volcanic ash and a sabo dam ([ashfall_lahar](../../../examples/ashfall_lahar/en/README.md)) | **A case with a difference.** A dam 5 m high just upstream of the valley mouth reduces the sediment deposited on the fan from 1,093 m³ to 306 m³ | the reduction (787 m³) is about half of what the dam holds back upstream (1,648 m³), because about 1,000 m³ stays in the valley even without the dam. The space upstream fills with sediment up to the crest 42 minutes after the rain begins (52 minutes after the start of the run), and after that sediment passes over the dam as well. Unless the deposit is removed, less can be held back in the next rain |
| Fan of a flume experiment ([debris_fan_flume](../../../examples/debris_fan_flume/en/README.md)) | a case compared with an experiment. The amount and the concentration of the flow and the length of the fan (85 cm) agree. The width is 1.3–1.4 times that of the experiment, and the greatest thickness 1.4–1.8 times | even when the reach agrees, the spreading and the thickness do not necessarily agree |

### Limits that remain with this computation

- **Soil and water move at the same speed.** Water that drains ahead, and large stones that come to the front, cannot
  be represented.
- **The pore water pressure is not followed in time.** It is high right after the failure and falls while the soil
  flows. In its place, resistance formulas that depend on the concentration are used.
- **The slope is judged one cell at a time.** Small failures that are held by the soil around them, and failures that
  slide deep down along a curved surface, are not handled. The shaking of earthquakes is not included either.
- **The depth of the failure is the whole soil depth or the upper limit `slide_dmax`.** The computation
  does not search for the depth of the slip surface.
- **The reach is decided by the laws and the coefficients.** As the trial calculation above shows, it changes
  several-fold for the same soil.
- **No comparison with the survey of a real sediment disaster has been made yet.** The valleys and slopes of the
  examples are schematic terrain.

<a id="limits"></a>

## 10. Limits of this kind of computation

As long as the problem is solved as a single depth-averaged flow, the following cannot be represented, whichever
formula is chosen.

- **Slow landslides.** When a mass of soil moves a few cm to a few m per year while it keeps its shape, the
  deformation of the soil has to be computed.
- **The paths of rolling stones.** The path along which a stone fallen from a cliff bounces and rolls is computed as
  the motion of each single stone.
- **Boulders and driftwood that gather at the front.** They can get caught on bridges or on the covers of channels and
  block the flow. The places that become blocked have to be assumed and given by the user.
- **The force of impacts on houses and bridges.** A guide value of the force of the flow can be obtained from the mean
  depth and speed, but the force with which a single stone hits is estimated separately.
- **Flows that billow up like smoke.** Clouds of powder snow, and the thin flow above a pyroclastic flow, take in air
  and spread, so they need other equations.
- **A forecast of when the slope fails.** Neither the amount of water in the soil nor the strength of the soil is
  known exactly. The computed time is the value for the given conditions.

<a id="summary"></a>

## 11. Summary

- A sediment disaster is considered in three stages: **failing, flowing, stopping**. Different quantities matter in
  each stage.
- A slope fails because the water that builds up in the soil lifts the grains and **reduces the resisting force**.
  Steep places, and hollows where water gathers, fail first.
- For failed soil to become a debris flow, it needs **water**. It runs down the valley as a concentrated flow in which
  the grains take up 30 to 50 % of the volume.
- **The slope of the valley sets the concentration the flow can carry.** A flow below it erodes the valley floor and
  grows; a flow above it drops sediment. That is why a debris flow stops where the slope eases and the valley opens.
- How far it reaches changes several-fold with the volume, the water, the grain size and the resistance formula.
  Compare it with the reach of past flows, and show it as a range.
- ENCflow links the check of the slope (`f_slide`) and the debris flow (`f_debris`) to the computation of rain and
  groundwater. You can also use only some of the stages.

[Back to the figure of section 1](#forms) · [Guide map (from the phenomenon to the features)](geomorph_guide.md) ·
[Sediment and landform chapter](geomorph.md) · [Debris flow and slope failure (explanation)](massflow.md) ·
[Applications by phenomenon](geomorph_applications.md) · [Example
debris_fan](../../../examples/debris_fan/en/README.md) · [Example
debris_dam](../../../examples/debris_dam/en/README.md)

---

<a id="words"></a>

## Addendum: similar words sorted out

### A.1 Words for failures

| Word | Meaning |
|---|---|
| shallow slope failure (*gake-kuzure*), failure of a steep slope (*kyūkeisha-chi no hōkai*) | the soil of a steep slope suddenly gives way. The second word is the one used in Japanese law |
| surface failure (*hyōsō hōkai*) | the thin layer of soil at the surface of a slope fails. The subject of section 2 of this page |
| deep-seated failure (*shinsō hōkai*) | the slope fails deep down, together with the bedrock below the soil. The volume is large, and it can form a landslide dam |
| landslide in the narrow sense (*jisuberi*) | a wide area moves slowly along a slip surface |

### A.2 Words for flows that hold sediment

| Word | Meaning |
|---|---|
| debris flow | a concentrated flow in which soil and water have become one. The grains are spread over the whole depth |
| stony type, mudflow type | a debris flow in which large stones collide, and one with much fine soil, in which the muddy water is viscous |
| bedload-like collective flow (immature debris flow) | an intermediate flow found where the slope is somewhat gentler: the sediment gathers near the bed, with a layer of water above it |
| bed-load transport | the ordinary sediment transport of rivers, in which grains roll along the bed ([primer on river sediment](river_sediment.md)) |
| trailing flow | the dilute flow that comes after the front of a debris flow has passed |
| entrainment, growth | taking in the sediment of the valley floor on the way down and becoming larger |

### A.3 Ways of expressing the concentration

| Measure | For a debris flow with a concentration of 0.45 | Where it is used |
|---|---|---|
| volume of the grains ÷ total volume (this page) | 0.45 | formulas |
| weight of the grains ÷ total weight | 0.68 | analysis of samples |
| density of the whole | 1,740 kg/m³ (1.74 times that of water) | computation of forces |

The amount of sediment can mean two things: the volume of the grains alone, or the volume including the pores. The
volume including the pores is 1.7 times that of the grains alone. Before you use the "sediment yield" given in a
report, check which of the two it is.

### A.4 Notation on this page and in the ENCflow documents

| Name on this page | ENCflow documents and settings |
|---|---|
| valley floor | bed |
| cohesion, friction angle | effective cohesion, shear resistance angle (internal friction angle) |
| concentration of deposited soil, 0.6 | $`C_* = 1 - \lambda`$ ($`\lambda`$ is the porosity `fluv_porosity`, default 0.4) |

## References

[^zencho06]: Study group on information about precursors of sediment disasters for warning and evacuation (2006): Use of information about precursors in warning and evacuation for sediment disasters. Ministry of Land, Infrastructure, Transport and Tourism, Japan (in Japanese; title translated). <https://www.mlit.go.jp/common/001021004.pdf> (description of debris flows, slope failures and landslides, and the three types of debris flow)
[^dosha26]: Ministry of Land, Infrastructure, Transport and Tourism, Japan (2026): *River Data Book 2026*, 2-4-2 Occurrence of sediment disasters (in Japanese; title translated). <https://www.mlit.go.jp/river/toukei_chousa/kasen_db/pdf/2026/2-4-2.pdf> (in 2016–2025, 3,127 debris flows and similar cases, 995 landslides and 10,907 slope failures)
[^nilim904]: National Institute for Land and Infrastructure Management (NILIM), Japan (2016): Manual of technical standard for establishing sabo master plan for debris flow and driftwood. *Technical Note of NILIM*, 904 (in Japanese). <https://www.nilim.go.jp/lab/bcg/siryou/tnn/tnn0904pdf/ks0904.pdf> (the guide values of the slope are from Fig. 2, the formula and the range of the concentration from pp. 25–26, and the formula of the speed and the resistance coefficient 0.10 of the front from p. 30. The density of the water is taken as 1,200 kg/m³ and that of the grains as 2,600 kg/m³)
[^montgomery94]: Montgomery, D. R. and Dietrich, W. E. (1994): A physically based model for the topographic control on shallow landsliding. *Water Resources Research*, 30, 1153–1171. doi:10.1029/93WR02979. (combines the factor of safety of a uniform slope with terrain in which water gathers)
[^guzzetti08]: Guzzetti, F., Peruccacci, S., Rossi, M. and Stark, C. P. (2008): The rainfall intensity–duration control of shallow landslides and debris flows: an update. *Landslides*, 5, 3–17. doi:10.1007/s10346-007-0112-1. (from the abstract)
[^bogaard18]: Bogaard, T. and Greco, R. (2018): Invited perspectives: Hydrological perspectives on precipitation intensity-duration thresholds for landslide initiation: proposing hydro-meteorological thresholds. *Natural Hazards and Earth System Sciences*, 18, 31–39. doi:10.5194/nhess-18-31-2018.
[^iverson97a]: Iverson, R. M., Reid, M. E. and LaHusen, R. G. (1997): Debris-flow mobilization from landslides. *Annual Review of Earth and Planetary Sciences*, 25, 85–138. doi:10.1146/annurev.earth.25.1.85. (from the abstract)
[^iverson97b]: Iverson, R. M. (1997): The physics of debris flows. *Reviews of Geophysics*, 35(3), 245–296. doi:10.1029/97RG00426. (from the abstract)
[^takahashi07]: Takahashi, T. (2007): *Debris Flow: Mechanics, Prediction and Countermeasures*. Taylor & Francis, Leiden.
[^tny91]: Takahashi, T., Nakagawa, H. and Yamashiki, Y. (1991): Formation and erosion of debris fan that is composed of sediment mixtures. *Annuals, Disaster Prevention Research Institute, Kyoto University*, 34 B-2, 355–372 (in Japanese). <https://repository.kulib.kyoto-u.ac.jp/dspace/handle/2433/72336> ("on a steep bed, the flow has about 0.9c*"; our translation)
[^santi08]: Santi, P. M., deWolfe, V. G., Higgins, J. D., Cannon, S. H. and Gartner, J. E. (2008): Sources of debris flow material in burned areas. *Geomorphology*, 96, 310–321. doi:10.1016/j.geomorph.2007.02.022. (from the abstract)
[^keikai]: Order for Enforcement of the Act on the Promotion of Measures to Prevent Sediment Disasters in Sediment Disaster Alert Areas (Cabinet Order No. 84 of 2001), Article 2 (in Japanese; title translated). <https://laws.e-gov.go.jp/law/413CO0000000084> (for debris flows, valleys with an area of 5 km² or less upstream of the valley mouth; places that the debris clearly cannot reach because of the terrain are excluded)
[^schuster86]: Schuster, R. L. and Costa, J. E. (1986): A perspective on landslide dams. In: *Landslide Dams: Processes, Risk, and Mitigation*, ASCE Geotechnical Special Publication, 3, 1–20.
[^voellmy55]: Voellmy, A. (1955): Über die Zerstörungskraft von Lawinen. *Schweizerische Bauzeitung*, 73, 159–165, 212–217, 246–249, 280–285. (the original paper was not checked)
