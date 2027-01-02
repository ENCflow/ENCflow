# Overview of ENCflow (primer)

> English mirror of docs/users_guide/overview.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md) | [Tutorial](../tutorial.md) | [Examples](../../../examples/README.en.md) | [Glossary](../glossary.md)

**"Heavy rain makes a slope fail, the debris flow blocks a river, and the water that collects behind it spills over and
strikes a town downstream. How does a computer follow such a chain of events in a single computation?" This question
leads us through the whole of ENCflow.**

This page is the entry point for people who are new to ENCflow. It is also a map for specialists of each field who want
to see quickly what is computed and how, and for people who read the program. It covers how a flow is computed on a
computer, how several phenomena are solved together, the equations and simplifications of each phenomenon, how the
results are checked, the structure of the program, how ENCflow differs from other models, and what it cannot do. You can
read it on its own.

| Reader | Where to read |
|---|---|
| New to the numerical computation of flows | [Section 1](#what), [section 2](#flow), [the example in section 4](#chain), [section 11](#start) |
| Specialist in rivers, the sea, groundwater, sediment or another field | [Sections 3](#coupling) to [7](#check), [section 9](#position), [section 10](#limits) |
| Reading the program, or adding a feature | [Section 4](#encflow), [section 6](#time), [section 8](#program) |

If you are in a hurry, [Fig. 1](#what), [Fig. 6](#step) and [Fig. 7](#chain) alone show the skeleton of what is computed
and how. Terms are explained where they first appear. If you meet a word you do not know, see the [addendum](#words) or
the [glossary](../glossary.md).

**Contents**

1. [What does the program compute?](#1-what-does-the-program-compute)
2. [Computing a flow on a computer](#2-computing-a-flow-on-a-computer)
3. [Four ways to couple several processes](#3-four-ways-to-couple-several-processes)
4. [How ENCflow couples: one grid, one set of quantities, a fixed order](#4-how-encflow-couples-one-grid-one-set-of-quantities-a-fixed-order)
5. [The computation of each process](#5-the-computation-of-each-process)
6. [Advancing processes of different speeds together](#6-advancing-processes-of-different-speeds-together)
7. [How the results are checked](#7-how-the-results-are-checked)
8. [The structure of the program](#8-the-structure-of-the-program)
9. [How it differs from other models, and what it is good for](#9-how-it-differs-from-other-models-and-what-it-is-good-for)
10. [What it cannot do, and the limits of accuracy](#10-what-it-cannot-do-and-the-limits-of-accuracy)
11. [How to start, and what to read next](#11-how-to-start-and-what-to-read-next)
12. [Summary](#12-summary)
- [Addendum: similar words sorted out](#addendum-similar-words-sorted-out)

<a id="what"></a>

## 1. What does the program compute?

ENCflow computes the movement of water from the time it falls as rain until it reaches the sea, together with the
sediment, solutes and floating objects that the water moves. The land is divided into small squares like those of a
checkerboard, and the depth of the water and the height of the ground are computed for every square. One square is a
**cell**, all of them together are the **grid**, and the length of one side of a cell is the **grid spacing**.

![Cross-section from the mountains to the sea, the phenomena that can be computed, and examples of chains of events](../../figs/overview_scope_en.svg)

**Fig. 1:** Phenomena that can be computed. (a) A schematic view from the side, from the mountains to the sea (the
vertical scale is exaggerated). (b) The phenomena, arranged by place (across) and by kind (down). (c) Examples of chains
of events that cross the kinds. The colours are those of the kinds in (b).

In nature these do not happen separately. Heavy rain makes a slope fail, the failed soil blocks a river, and the blocked
water spills into a town. If you compute only the water, or only the soil, the links between them fall outside the
computation. ENCflow puts **following a chain of events without cutting it** before reproducing each phenomenon in fine
detail. It has three purposes ([project policy](../policy.md)).

1. **Express the links in one computation.** Rain, runoff, erosion, inundation and so on are joined on the same grid and
   in the same flow of time. Each of them is an approximation.
2. **Be a laboratory.** "What happens under this condition?" "What changes if I add this?" You can try such questions
   even on a laptop, by changing a few lines of a settings file.
3. **Help people step into the field next to their own.** A river specialist can compute groundwater once, and a
   groundwater specialist can compute sediment once, to estimate how much it matters. What is lowered is the barrier to
   *trying*. Reading the results needs knowledge of the field.

You choose the size of a computation to suit the question. The examples range from a model channel less than 1 m long
(grid spacing 1 cm) to a sea 300 km across (450 m). In time, they range from a channel experiment of a few seconds to
the fresh groundwater that builds up under an island over 60 years, and to about one million years in the computations
that accelerate the change of landforms (Fig. 2).

![Length of the computational domain and simulated time of the examples](../../figs/overview_range_en.svg)

**Fig. 2:** The size and duration of the examples. Each marker is one of the [examples](../../../examples/README.en.md).
Filled markers are examples compared with experiments or observations; open markers are examples without measurements to
compare with. The arrows show the period represented by computations that accelerate changes of landform or salt
([section 6](#time)).

You need terrain data (an elevation for each cell; not needed for a flat place) and a settings file with the conditions.
Depending on the processes you use, you add rain, river discharge, tide level, soil properties and so on. ENCflow is not
software with buttons on a screen. You write a settings file and start it with a command. Maps of the results are drawn
with tools such as GIS (software for maps) or Python ([input and output formats](io.md)).

The results come in three forms.

- **Maps**: water depth, velocity, **ground elevation** (the height of the ground or of a river bed) and other
  quantities, written for all cells. There are values at chosen times and maxima over the computation.
- **Time series**: the water level at chosen points and the discharge through chosen lines, recorded in time.
- **Ledgers**: records of how much water and sediment came in, went out and stayed. They are used to check that water
  does not vanish or appear inside the computation ([section 7](#check)).

<a id="flow"></a>

## 2. Computing a flow on a computer

This section applies to any model. If you are used to computing flows, go on to [section 3](#coupling).

### Adding and subtracting, again and again in short steps

At its core, computing a flow is addition and subtraction. For each cell, count "water in − water out", and update the
depth after each short time. Repeat this until the end of the computation.

![Divide into cells, count what enters and leaves, repeat in short steps](../../figs/overview_balance_en.svg)

**Fig. 3:** How a flow is computed. (a) Divide the land into cells and consider the exchange of water with the
neighbouring cells. (b) The water that enters and leaves one cell. (c) Repeat the same computation for each short step
of time.

Let us check the numbers of Fig. 3(b). Suppose that 2.0 m³ of water per second enters a cell of 10 m by 10 m, and that
1.5 m³ per second leaves it. In one second the water in the cell increases by 0.5 m³. The area of the cell is 100 m², so
the depth increases by 0.5 ÷ 100 = 0.005 m, that is, 5 mm. The length of time advanced in each repetition is the **time
step**. In this example it is one second.

What decides how much water flows to the next cell? What moves the water is the difference in the height of the water
surface. Water is pushed from where the surface is high to where it is low, and speeds up. Friction with the ground or
the river bed slows it down. And moving water tends to keep moving as it is. These three together give the speed of the
water between the cells.

Written as equations, the balance of the amount of water and the balance of its momentum are the **shallow water
equations**. They hold when a flow extends over a distance much longer than its depth, and they are widely used for
floods, inundation, tsunamis and storm surges.

```math
\frac{\partial h}{\partial t} + \nabla\cdot\mathbf{q} = S
```

```math
\frac{\partial \mathbf{q}}{\partial t}
 + \nabla\cdot\left(\frac{\mathbf{q}\otimes\mathbf{q}}{h}\right)
 = -\,g\,h\,\nabla(z + h) \;-\; \frac{g\,n^2\,|\mathbf{q}|\,\mathbf{q}}{h^{7/3}} \;+\; \mathbf{F}
```

$`h`$ is the water depth, $`z`$ the ground elevation, $`\mathbf{q}`$ the discharge per metre of width (depth ×
velocity), $`g`$ the acceleration of gravity, and $`n`$ the roughness coefficient, which expresses how rough the ground
is. The first equation is the addition and subtraction of Fig. 3(b); $`S`$ stands for what enters and leaves, such as
rain, infiltration and seepage. The second equation is the balance of momentum. On its right-hand side, the first term
is the push from the difference in the water surface, the second is friction, and $`\mathbf{F}`$ is a force that pushes
the flow, such as that of sea waves. The second term on the left is the tendency to keep moving. The meaning of each
term is explained in the [primer on the shallow water equations](shallow_water.md).

### The grid spacing and the time step set the cost of a computation

A change of the water surface travels as a wave. The speed of the wave is $`\sqrt{g h}`$, about 10 m per second where
the water is 10 m deep. In a method that obtains the next values directly from the values of the previous time (an
**explicit method**; ENCflow uses this), the computation breaks down if a wave jumps over the neighbouring cell within
one time step. With a grid spacing of 10 m, the time step has to be shorter than one second. The number that expresses
how many cells a wave or a flow advances in one time step is the **Courant number**
([primer on the Courant number](courant.md)).

Divide an area of 10 km by 10 km into cells of 10 m, and you have one million cells. Computing one day in steps of one
second takes 86,400 repetitions, or about 86 billion cell computations in all. Halving the grid spacing makes four times
as many cells and halves the time step, so the work grows by a factor of eight. Finer is not always better. The first
job in any computation is to choose a resolution that is good enough for what you want to know.

### A cell holds only one value

The depth in a cell is a single value. A ditch or a step smaller than a cell, or a narrow flow between two houses,
cannot be represented as it is. The effect of such fine shapes is put in through coefficients. The roughness of grass
and pebbles goes into the roughness coefficient, densely built houses into "the fraction of the area that water can
enter", and a river narrower than a cell into "a channel width and a cross-section". Representing shapes smaller than a
cell by values that the cell holds is called a **sub-grid** representation.

The result of a computation always mixes three errors: the simplification of the equations, the coarseness of the grid
and the time step, and the errors of the input data. Only by taking the trouble to change the grid and the time step, to
compare with measurements, and to change the input a little can you find out how much each of them matters.

<a id="coupling"></a>

## 3. Four ways to couple several processes

This section, too, applies to any model.

Each of the parts that make up a phenomenon, such as rain, groundwater, surface flow or the movement of sediment, is
called a **process**. Phenomena that arise because several processes influence each other are called **compound
phenomena**. Natural disasters are full of them. A review that examined the relations among 21 kinds of natural hazards
lists 90 combinations in which one hazard triggers another or makes it more likely[^gill14].

The ways of coupling the computations of the processes fall into four groups, by how often influences pass between the
processes.

![Schematics of the four ways of coupling, with examples, strengths and costs](../../figs/overview_coupling_en.svg)

**Fig. 4:** Four ways to compute several processes together. Towards the right, influences pass between the processes
with less delay and at shorter intervals.

The four groups follow the classification in a review of computations of compound coastal flooding[^santiago19].

| Way of coupling | How influences travel | Name in the review |
|---|---|---|
| Pass the results | One way. When the earlier computation has finished, its results are put into the next one | one-way |
| Couple while running | Both ways. Separate programs exchange values as they advance | loosely coupled |
| Share the state | Both ways. Within one program, the processes use each other's values at every time step | tightly coupled |
| Solve simultaneously | Both ways. All equations are solved as one system of simultaneous equations | fully coupled |

None of them is always the best. If influences travel in one direction only, passing the results is enough. If you want
to compute one process in great detail, it is better to couple a specialised model while it runs. For water that is
exchanged all the time, like surface water and groundwater, there is the method of solving simultaneously[^kollet06].

### Computing in turn brings an error from the order

When processes share the state, things that happen at the same time in nature are computed one after another within one
time step. The error that arises from this rearrangement is called the **splitting error**. Let us check its size by
hand.

Rain keeps falling at 10 mm per hour into a hollow. The collected water drains at a rate proportional to its depth: at a
depth of 10 mm it drains at 10 mm per hour. Rain and drainage balance at a depth of 10 mm. If we repeat "add the rain →
subtract what drains" in this order, the depth settles at the following values (a trial calculation; the decrease during
the drainage is solved exactly).

| Time step | Just after adding the rain | Just after the drainage | Difference from the correct value (10 mm) |
|---|---|---|---|
| 1 hour | 15.8 mm | 5.8 mm | +58 %, −42 % |
| 10 minutes | 10.9 mm | 9.2 mm | +9 %, −8 % |
| 1 minute | 10.08 mm | 9.92 mm | ±0.8 % |
| 1 second | 10.001 mm | 9.999 mm | ±0.01 % |

A time step ten times shorter makes the difference about ten times smaller. All methods that compute each process once
in turn share this property. Between processes that give the same result when their order is swapped, there is no
splitting error[^santillana16].

The size of the error is set by the ratio of the time step to the time over which the processes change. In a computation
that advances in steps of about one second to follow a flood, the splitting error of processes that change over tens of
minutes to days is very small. On the other hand, if processes that influence each other quickly are coupled only at
long intervals, the error becomes visible ([section 6](#time) has an example).

<a id="encflow"></a>

## 4. How ENCflow couples: one grid, one set of quantities, a fixed order

ENCflow uses the method "share the state" of Fig. 4. There are three rules.

1. **There is one grid.** Rain, groundwater and sediment are computed on the same cells. Values never have to be moved
   from one grid to another between processes. (When finer grids are nested in part of the area, the same is done on
   each grid.)
2. **Each quantity is kept in one place only.** There is only one set of water depths and one set of ground elevations
   in the program. Every process reads the same values and rewrites the same values. This set of quantities, which
   changes as the computation goes on, is called the **state**.
3. **The processes are computed one by one in a fixed order.** The order is the same in every computation. Processes
   that are not used are skipped, so they cost no computing time.

![The quantities one cell holds, the processes that add to them, and the processes that take from them](../../figs/overview_cell_en.svg)

**Fig. 5:** The quantities that one cell holds. The numbers correspond to the table on the right. The grey symbols are
the names used in the program.

Adding a process takes one line of the settings file. The following are the main lines taken from the settings of the
example described below. The lines that begin with `fn_` say what is used. `'-'` means "the detailed settings are
written further down in this file". The last four of them (rain, groundwater, sediment, houses) choose the processes. A
process whose line you do not write does not enter the computation. When another setting needs a process that you have
not written, the program tells you what is missing and stops before the computation starts.

```fortran
&list_sysparam
  dt = 0.1               ! time step (s)
  tt = 12000             ! end of the computation (s): the first run, 200 minutes
  fn_geoinfo    = '-'    ! terrain, roughness of the ground, thickness of the soil
  fn_precip     = '-'    ! rain
  fn_gwflow     = '-'    ! groundwater
  fn_geomorph   = '-'    ! sediment and change of landform
  fn_bldgdebris = '-'    ! destruction of houses, and debris
/
```

<a id="step"></a>

### The order within one time step

![Table of the order of the processes, and the quantities each process reads and updates](../../figs/overview_step_en.svg)

**Fig. 6:** The order in which the processes are computed within one time step. A filled circle marks a quantity that
the process updates, an open circle one that it only reads. Only the surface flow is always computed; the other
processes are computed only when you set them. The circle for the ground at number 5 is the sea level: in sea cells, the
height of the sea surface is expressed by raising and lowering the ground elevation.

The order follows the path of the water. First, the displacement of the ground, rain and snow, the water entering from
outside and the sea level, and the force of the waves are prepared (1 to 6 in Fig. 6). Next, the surface flow is
computed (7), water is exchanged between the surface and the ground by infiltration, seepage and evapotranspiration, and
the changes of salt and water quality are obtained (8 to 12). Finally, the strength of the flow is used to move
sediment, driftwood and houses (13 and 14), lava is advanced (15), and the budgets are recorded (16). A value written by
one process is read by the processes below it within the same time step. The ground elevation changed by sediment is
read by the flow of the next time step.

### The coupling written as equations

In the equations, the processes are linked by the terms they have in common. Written with the main terms only, the
equations of the surface water depth $`h`$, the water in the soil $`h_g`$, the sediment in the flow $`h_s`$ and the
ground elevation $`z`$ are as follows.

```math
\begin{aligned}
\frac{\partial h}{\partial t} + \nabla\cdot\mathbf{q} &= R - I + G - E \\
\frac{\partial h_g}{\partial t} + \nabla\cdot\mathbf{q}_g &= I - G - E_g \\
\frac{\partial h_s}{\partial t} + \nabla\cdot(c\,\mathbf{q}) &= E_s - D_s \\
(1-\lambda)\,\frac{\partial z}{\partial t} + \nabla\cdot\mathbf{q}_b &= D_s - E_s
\end{aligned}
```

$`R`$ is rain and snowmelt, $`I`$ infiltration, $`G`$ seepage, $`E`$ and $`E_g`$ evapotranspiration from the surface and
from the soil, $`E_s`$ erosion and $`D_s`$ deposition. $`\mathbf{q}_g`$ is the discharge of groundwater, $`c`$ the
concentration of sediment in the flow (volume of grains per volume of water, $`h_s/h`$), $`\mathbf{q}_b`$ the discharge
of sediment moving along the bed, and $`\lambda`$ the porosity of deposited sediment. $`h_g`$ counts only the water, and
$`h_s`$ only the grains of the sediment, each as a volume divided by the area of the cell, that is, as a thickness.

$`I`$ and $`G`$, and $`E_s`$ and $`D_s`$, **appear in two equations with opposite signs**, because what one side loses
the other side receives. The changed $`h`$ and $`z`$ alter the slope of the water surface in the momentum equation of
[section 2](#flow).

ENCflow solves these equations in turn within one time step. It applies the computations of the processes,
$`P_1, P_2, \dots`$, to the state $`\mathbf{s}`$ in the order of Fig. 6.

```math
\mathbf{s}^{\,n+1} = \left(P_{15}\circ P_{14}\circ\cdots\circ P_{2}\circ P_{1}\right)\!\left(\mathbf{s}^{\,n}\right)
```

In the language of numerical analysis this is (sequential) **operator splitting**, and it is first-order accurate in
time. As we saw in [section 3](#coupling), the splitting error becomes smaller roughly in proportion to the time step.

Solving in turn does not break the totals of water and sediment, because in every exchange the amount taken from one
side is added as it is to the other (the exceptions are, for example, suspended load in the accelerated computations of
[section 6](#time)). Take infiltration as an example. The depth of water $`\Delta h_I`$ that infiltrates in one go is
the smallest of three values.

```math
\Delta h_I = \min\left(f\,\Delta t,\;\; h,\;\; r\right),\qquad
h \leftarrow h - \Delta h_I,\qquad
h_g \leftarrow h_g + \Delta h_I
```

$`f`$ is the rate at which the soil can take in water, $`\Delta t`$ the time step (or the interval, when the process is
computed at intervals), and $`r`$ the space left in the soil. Water that is not on the surface does not infiltrate, and
water that does not fit into the soil stays on the surface. With a coarse time step the time of infiltration shifts, but
the total of the water does not change.

Things that influence each other quickly do not wait for their turn. They are built directly into the computation of the
flow.

- **What moves with the water** (sediment in the flow, solutes, salt, driftwood and so on) is transported together with
  the water, using the discharge of the water. The water never moves ahead and leaves behind what it carries. Sand that
  rolls along the bed is transported after the flow, by a separate formula.
- **Forces that push or hold back the flow** (the push of the waves, the resistance of trees and buildings, the
  resistance of flows with much sediment) are solved as terms of the momentum equation, together with the slope of the
  water surface and friction.

### One process changes another

Because all processes read and write the same quantities, the result of one process enters the computation of the others
as it is. No work is needed to connect them. Some effects, such as the action of waves on currents and sand, enter only
when you choose them in the settings.

| Quantity that changes | Processes that change it | What its value changes |
|---|---|---|
| Water depth, velocity | Surface flow, rain, seepage | The power to carry sediment, the amount of infiltration, the start of driftwood, the destruction of houses, where waves break |
| Ground elevation | Erosion and deposition, slope failure, displacement by an earthquake, lava | The direction and depth of the flow, the amount of ponded water, the slope of hillsides |
| Water in the soil | Infiltration, groundwater flow, evapotranspiration | The amount of seepage, the amount that can infiltrate, the stability of slopes |
| Sediment in the flow | Erosion, failure, deposition | The resistance of the flow (debris flow), the force on houses |
| What remains of houses and trees | Destruction of houses, loss of trees | How easily water passes, the resistance of the flow |

<a id="chain"></a>

### An example: from heavy rain to damaged houses downstream

This is the computation of the example [debris_dam](../../../examples/debris_dam/en/README.md). In a valley 3 km long
and 800 m wide, rain of 80 mm per hour falls for 60 minutes on a tributary and the slope above it. The terrain and the
conditions are schematic, chosen to show the mechanism, and do not reproduce a particular disaster. The run is stopped
once at 200 minutes to save the state, and continued from there to 270 minutes. Computing 24,000 cells (grid spacing 10
m) in steps of 0.1 s takes about 40 minutes in all on three cores of a four-core computer.

![Course of heavy rain, debris flow, landslide dam, breach and downstream flood, and the processes at work](../../../examples/debris_dam/en/figs/chain.webp)

**Fig. 7:** What happens in succession in one computation. (a) Maps at four times. (b) The height of the top of the dam
and the water level just upstream; the discharge just below the dam and at the village. The black numbered circles mark
the times of the maps in (a). (c) The periods in which each process was at work. The numbers in parentheses are those of
Fig. 6.

| Time | What happens | Processes mainly at work (numbers of Fig. 6) |
|---|---|---|
| 0–10 min | Rain infiltrates the soil of the slope, and the water in the soil increases | Rainfall (2), groundwater (9) |
| 10.5 min | The slope fails, and about 150,000 m³ of sediment runs down the valley as a debris flow, at up to 22 m/s | Sediment and landform (13), surface flow (7) |
| 16 min | The sediment blocks the river, and a **landslide dam** 13.4 m high forms | Sediment and landform (13), surface flow (7) |
| Until 200 min | The 40 m³/s of the river collects behind the dam, and the water level rises to 0.18 m below its top | Boundary conditions: inflow of the river (5), surface flow (7) |
| 207–224 min | Water passes over the top of the dam, and the flow erodes it. The discharge rises steeply from 216 min and reaches 483 m³/s at 224 min, 12 times the inflow | Surface flow (7), sediment and landform (13) |
| From 223 min | The flood reaches the village 1.5 km downstream, and the two rows of houses nearest the river are destroyed | Surface flow (7), houses and debris (14) |

What was given is the terrain, the thickness, strength and initial wetness of the soil, the rain, the discharge of the
river, and the positions and strength of the houses. Neither the time of the failure, nor the height of the dam, nor the
time of the breach was given. All of them result from processes influencing each other through the quantities they
share.

The same computation also shows the weak points.

- **The time of the failure** depends strongly on how wet the soil is at the start.
- **The height of the dam** changes with the settings that judge the stability of slopes, and with the grid spacing.
  With a grid spacing of 5 m, no setting gives a dam of the same size.
- **The discharge of the breach** ranges from 407 to 607 m³/s, depending on the choice of the sediment formulas.
- **The time step** has a smaller influence than these. Doubling or halving it changed the height of the dam by 0.1 m
  and the largest discharge by about 2 % (a trial). During the breach, however, how far the dam has been eroded can
  differ between the runs by more than 2 m at a given time. Shorter time steps did not make the results approach one
  value steadily, probably because the computation includes sudden changes such as the failure and the breach.

Computations of this kind are better suited to comparing what changes under different conditions than to naming a single
value.

### When things happen together, the effects do not simply add up

Influences appear not only when events follow one another, but also when they overlap. The example
[estuary_compound](../../../examples/estuary_compound/en/README.md) puts a flood, a storm surge, high waves and a
tsunami into one river mouth, one at a time or together.

- When the flood, the surge and the waves overlap, the water level 1.5 km upstream of the mouth is 2.0 m. This is
  **lower** than the 2.9 m estimated by adding the separate rises.
- When a tsunami meets a flood and high tide, the highest level 3 km upstream is 3.8 m. This is **higher** than the 3.0
  m estimated by adding.

When the sea stands high, the river becomes deeper, so the flood passes more easily and the tsunami runs further up. In
which direction, and by how much, the result departs from the sum of separate computations becomes a number only when
you compute them together.

<a id="process"></a>

## 5. The computation of each process

Here the computations of the processes are listed by kind, under the same headings. All of them use equations with
restrained detail, because the data available are limited and the links are to be seen first. The basis of the equations
and coefficients, and how to write the settings, are on the pages under "More".

### Rain, snow and ice

- **What is represented**: rain (varying in time and space), rain held by leaves and branches, evapotranspiration, snow
  cover and melt, glaciers.
- **How it is computed**: rain and snow are separated by the air temperature. Snow melts in proportion to how far the
  temperature is above a threshold (degree-day method). Evapotranspiration is estimated from the temperature and the
  length of the day, or given as values. Glacier ice flows at a speed set by its thickness and the slope of its surface
  (shallow-ice approximation).
- **Exchange**: rain and meltwater are added to the surface water depth. Frozen ground weakens infiltration. Ice that
  slides on its bed erodes the ground.
- **What is simplified**: solar radiation, wind and humidity are not used.
- **More**: [Rainfall and meteorology](forcing.md), [Glaciers](glacier.md).

### Surface water

- **What is represented**: flow on slopes, river floods, inundation, reservoirs, flows from dam breaches.
- **How it is computed**: the shallow water equations of [section 2](#flow) are solved without dropping terms (**dynamic
  wave**). A cell exchanges water with the eight cells around it (the **ENC grid**)[^tada26]. A river narrower than a
  cell is represented by a channel width and a cross-section that the cell holds.
- **Exchange**: this is the centre of all processes. It receives water from rain, seepage and structures, passes it on
  to the ground and the air, and carries sediment, solutes and floating objects.
- **What is simplified**: the velocity is one average over the depth. Differences of the flow between top and bottom are
  not computed (only sea water creeping along a river bed can be computed, as a separate layer).
- **More**: [Shallow water flow computation](swflow.md), [Channels](channel.md),
  [primer on the shallow water equations](shallow_water.md).

### Subsurface water

- **What is represented**: infiltration, groundwater in the soil and in the rock below it, seepage, wells, underground
  cut-off walls, sewers.
- **How it is computed**: the rate of infiltration is obtained from the properties of the soil and the amount of water
  already in it (the Green–Ampt equation and others). Lateral flow is proportional to the slope of the groundwater level
  (Darcy's law). Sewers are computed not pipe by pipe but as a layer averaged over each cell.
- **Exchange**: water that does not fit into the soil seeps out to the surface. When the water in the soil increases,
  slopes fail more easily.
- **What is simplified**: the distribution of water with depth in the soil is not solved (there is another method that
  solves it in representative soil columns). Nor is the effect that deeper ponded water infiltrates faster. Several
  aquifers one above another deep underground are not represented.
- **More**: [Groundwater](gwflow.md), [Vertical unsaturated flow](vz.md), [primer on rainfall-runoff](runoff_guide.md).

### Sea and waves

- **What is represented**: tides, storm surges, the propagation and run-up of tsunamis, waves on the coast and the
  currents they make.
- **How it is computed**: tides and surges are given as the level of the sea. For tsunamis, the movement of the sea
  floor by the earthquake is given, and the sea is solved with the same shallow water equations. For waves on the coast,
  the balance of wave energy is solved for each direction, not the shape of each wave (with one representative period).
- **Exchange**: breaking waves push water towards the shore, drive currents along it and stir up sand. Depth and
  currents change the height and direction of the waves (the interactions of waves with currents and with sand are each
  chosen in the settings).
- **What is simplified**: the surge is not computed from the wind and pressure of a typhoon, nor are waves grown by the
  wind. Values from other models or observations are received at the offshore edge.
- **More**: [Tide level and sea surface](tide.md), [Coastal wave field](wavefield.md),
  [primer on waves and currents on the coast](coastal_waves.md).

### Sediment, landforms and lava

- **What is represented**: sediment in rivers, erosion and failure of slopes, debris flows, sand moved by waves,
  weathering and uplift of rock, lava flows.
- **How it is computed**: the amount of sediment that can be carried is obtained from the force with which the flow rubs
  the bed, and the ground elevation is updated from the difference between what enters a cell and what leaves it. A
  slope fails when the force that holds it falls below the force that pulls it down. A debris flow is computed as a
  single layer in which water and sediment move at the same speed. Lava is computed as a viscous flow that moves once
  the driving force exceeds a certain strength.
- **Exchange**: when the ground elevation changes, the direction and depth of the flow change. Rain falls and water
  flows on solidified lava, too.
- **What is simplified**: the difference between the speeds of water and sediment in a debris flow is not represented.
  The layering of the bed sediment is limited to a surface layer and a uniform layer below it (differences in the
  hardness of the rock of slopes can be given as horizontal layers).
- **More**: [Sediment and landform change](geomorph.md), [primer on slope failures and debris flows](debris_flow.md),
  [Lava flows](lavaflow.md).

### Solutes and salt

- **What is represented**: pollution, constituents of fertilizer, heavy metals, salt, sea water that intrudes into the
  ground or along the bottom of a river.
- **How it is computed**: they are transported with the water, and what decays, settles or attaches to soil grains on
  the way is added and subtracted. Sea water is treated as a layer that lies below the fresh water without mixing, and
  its thickness is followed.
- **Exchange**: they move with the water between the surface, the ground and reservoirs. Heavy sea water changes the
  flow of groundwater.
- **What is simplified**: one computation follows one substance. Water temperature, and vertical mixing caused by
  differences in weight, are not computed. Changes that proceed through linked biological or chemical reactions are not
  represented.
- **More**: [Water quality and load runoff](wq.md), [Fresh and salt water layers](salt.md),
  [primer on the advection-dispersion equation](advection_dispersion.md).

### Floating objects

- **What is represented**: driftwood, trees washed out or overturned, destroyed houses and their debris, where ships and
  containers go.
- **How it is computed**: they are transported with the water not one by one but as an amount in each cell. They start
  to move when the depth or velocity exceeds a condition, and stop when it falls below. For ships and containers, a map
  shows where they are likely to go.
- **Exchange**: if you give the fraction of driftwood that is caught at a bridge or weir, the accumulated wood raises
  the water level upstream. Where houses are destroyed, water passes more easily.
- **What is simplified**: orientation, collisions and piling up are not represented. To move objects one by one, you
  connect an external program ([section 8](#program)).
- **More**: [Driftwood](driftwood.md), [Building destruction and debris](bldgdebris.md),
  [Where drifting objects go](drifters.md).

### Structures and facilities

- **What is represented**: levees and their breaches, dams, weirs, pumps, gates, culverts (waterways that pass under
  roads and the like), rice paddies, underground malls.
- **How it is computed**: levees and paddy ridges thinner than a cell are placed as walls between cells, and the amount
  of water that passes over them is set by weir formulas. Water that passes over a levee, weir or dam represented by the
  ground elevation of cells is solved with the shallow water equations as they are. For culverts, the discharge is set
  by the difference of the water levels on both sides. Dams are operated by given rules.
- **Exchange**: structures also move water between cells that are far apart. Solutes move with it (salt, when you set
  it).
- **What is simplified**: sediment, driftwood and debris do not pass through pumps and culverts. The detailed shapes and
  detailed operating procedures of structures are not represented.
- **More**: [Internal hydraulic structures](structure.md), [Channels](channel.md), [Paddy-field storage](paddy.md).

<a id="solvers"></a>

### Equations and solution methods at a glance (for specialists)

| Process | Equations solved | In space | In time |
|---|---|---|---|
| Surface flow | Two-dimensional shallow water equations | Depth at cell centres, velocity on edges in eight directions | Explicit, with semi-implicit friction. Only edges where the discharge has changed suddenly are solved again with a four-stage Runge–Kutta method |
| Dispersive waves (optional) | One-layer non-hydrostatic correction | The same grid | Within the flow computation, before the depth is updated, by an iterative method (the preconditioned conjugate gradient method, or BiCGStab with the bottom-slope terms) |
| Infiltration | Green–Ampt equation, or a constant infiltration capacity | Cell by cell | At each update interval |
| Vertical movement of soil water (optional) | One-dimensional Richards equation | Representative soil columns | Implicit, with a step chosen automatically from the error |
| Lateral groundwater flow | Nonlinear Boussinesq equation (diffusion, one equation) | Edges in eight directions | Explicit. Only the sewer layer is automatically divided into finer steps |
| Waves on the coast | Phase-averaged balance of wave energy for each direction (wave action when there is a current) | Upwind; implicit in direction | A steady solution at intervals, or advanced at every time step |
| Sediment of rivers and coasts | Transport formulas, advection of suspended load, balance of the ground elevation (Exner equation) | Edges in eight directions | Suspended load is transported within the flow; the ground elevation is updated after it |
| Debris flow | One-layer mixture of water and sediment (the shallow water equations plus equations for concentration and resistance) | Same as the flow | Transported within the flow; the exchange with the valley bed follows it |
| Solutes | Advection-dispersion equation, with decay, settling and sorption | Uses the discharge on the edges, rearranged onto the edges along the flow | Transported within the flow |
| Salt | Two layers of fresh and salt water (sharp interface) | Follows the thickness of the salt-water layer | The surface part is transported within the flow; creeping along the bed and the subsurface part are solved after the groundwater |
| Glaciers, lava | Shallow-ice approximation of ice, lubrication approximation of a Bingham fluid | Edges in eight directions | Explicit, automatically divided into finer steps |
| Driftwood, debris | Advection of a volume per unit area, with conditions for starting and stopping | Same as the solutes | Transported within the flow |

An "edge" is the line that joins the centres of neighbouring cells. All processes use the same grid and edges, so no
interpolation is needed between them even though their equations differ. "Rearranged" in the table refers to a device
that reduces the artificial spreading, across the flow, of what is transported. It does not change the water entering
and leaving each cell ([explanation of numerical diffusion](diagonal_diffusion.md#scalar-flux)).

<a id="time"></a>

## 6. Advancing processes of different speeds together

A flood wave crosses a cell in seconds, groundwater changes over days, and the shape of a mountain over tens of
thousands of years. If everything were divided into steps as short as the fastest process needs, computations of long
periods would never end. ENCflow uses four ways of advancing, according to speed.

| Way of advancing | When it is used | Examples (names of settings) |
|---|---|---|
| Advance with the same time step | Processes that influence each other quickly | Surface flow with rain, sediment, driftwood and solutes |
| Divide one process into finer steps | When only one process is fast | Flow in the sewer layer, lava, sea water creeping along a river bed (sub-cycling) |
| Update at intervals | Processes that change slowly, and processes that are costly to compute | Groundwater (`dt_gwflow`), waves on the coast (`dt_wave`), glaciers (`dt_glacier_c`) |
| Accelerate | Changes over years to about a million years | Landform (`morfac`), glaciers (`gl_morfac`), long-term balances of water and salt ([time compression](time.md#time-compression-long-term-water-and-salt-balances), which rescales the input) |

The base time step is constant from the start to the end of a computation. This keeps the order of the processes and the
exchange of water and sediment simple, and makes the results easy to trace. The flow of water is solved explicitly
([section 2](#flow)); only friction includes the velocity at the next time. Where the discharge has changed suddenly,
the computation is repeated in four stages without changing the time step (adaptive Runge–Kutta). The reasons for this
choice, and how it differs from other methods, are in the [design policy of the time step](timestep_policy.md).

If the intervals are too long, the splitting error of [section 3](#coupling) becomes visible. In the example of the
river mouth, when the waves were solved again every 300 seconds, the water level at the mouth swung by 0.09 m with a
period of 10 minutes. With 60 seconds, the swing died out in about 40 minutes. Acceleration is an approximation, too.
Because it speeds up only the change on the side of the bed, the total of the sediment no longer closes for suspended
load, which moves back and forth between the flow and the bed. When you change an interval or an acceleration factor,
check that halving it does not change the result.

<a id="check"></a>

## 7. How the results are checked

When many processes are coupled, a mistake somewhere spreads to the whole. ENCflow separates what has to be checked into
four.

| What is checked | How |
|---|---|
| Do water and sediment vanish or appear inside the computation? | **Ledgers.** For each of the main processes, the amounts that came in, went out and stayed are recorded, and we see whether they add up |
| Are the equations solved correctly? | **Verification.** Problems with a known answer (analytical solutions, theory) are solved and compared |
| Can the equations represent real phenomena? | **Validation.** Comparison with channel experiments and with field observations |
| Does repeating the computation give the same result? | With the same input and a program compiled in the same way, the results agree to the last digit whatever number of CPU cores or computers is used (**bit-identical**). A restart from a saved state also gives, with most settings, the same results as an uninterrupted computation ([conditions and exceptions](restart.md#agreement-with-an-uninterrupted-run)) |

The results of verification and validation, including where they did not agree, are collected field by field in
[Verification and validation](../validation.md). Two things are worth knowing when you read it.

- **Most of the comparisons are with laboratory experiments and scale models.** Only 11 examples are compared directly
  with field observations: among them the flood from a dam breach, a levee breach on a large river, a tide travelling up
  a river, a tsunami at an island, snow cover in mountains, runoff from a forest, and a pumping test.
- **Some fields have not been compared yet.** The computations of catchment floods from rain or snowmelt, urban
  inundation, debris flows, volcanoes and glaciers have not been compared with field records.

When the program is changed, the verification cases are computed again and compared, to the last digit, with the results
checked before. This is how unintended changes are found.

<a id="program"></a>

## 8. The structure of the program

This section is a short explanation for people who read the source code, add a feature or connect ENCflow to another
program. If you only run computations, you can go on to [section 9](#position). The containers of the data, the
switching of solution methods, the parallelization, and a worked example of adding a process are explained in detail in
[Program structure](program_structure.md).

The core of the computation is written in Fortran only. No external libraries are used. All you need is a Fortran
compiler and `make`, which runs the build, and the same source is used from a laptop to a supercomputer (to divide a
computation among several computers, you also need MPI).

![Four layers: the driver, the process modules, the shared state and the base](../../figs/overview_program_en.svg)

**Fig. 8:** The structure of the program. The coloured boxes are the modules in charge of the processes, and the numbers
are the order of Fig. 6 (`meteo` has no number because it is a part that provides the air temperature to other
processes). A module is found in `m_<name>.f90` in `src/`.

### The part that drives the run is short

As a whole, a computation only makes its preparations, advances step by step, and cleans up at the end. The following is
the actual procedure in `src/m_main.f90` (without the check for abnormal ends).

```fortran
subroutine m_main_all()
  call m_main_initialize()               ! read the settings and the terrain, prepare the state
  do while (.not. m_main_finished())
    call m_main_update()                 ! advance one step: the processes in the order of Fig. 6
    if (stop_requested()) exit
  end do
  call m_main_finalize()                 ! write the results and clean up
end subroutine
```

Inside `m_main_update`, `run_step` calls the 16 stages of Fig. 6 from top to bottom. **The order in which the processes
are coupled is written in this one procedure only.**

### One module per process, one type for what is shared

- Most **process modules** have the same three parts: preparation (`_init`), the computation of one step (`_calc`) and
  clean-up (`_dispose`). The part that only reads the settings is usually separated into another module, `list_<name>`.
- The **shared state** is held in the components of the derived type `t_state`: arrays such as the ground elevation `z`,
  the water depth `h`, the velocities `u` and `v`, the water in the ground `hg` and the sediment in the flow `hs`.
- **What does not change during the run** is kept in separate types. Settings such as the time step are in `t_sysparam`,
  and the information on the terrain that has been read (initial terrain, roughness coefficient, area to compute) is in
  `t_geoinfo` (only the roughness coefficient can be changed during the run, by an outside program).
- Quantities that only one process uses (the amount of trees still standing, of houses not yet destroyed, the wave
  energy of each direction and so on) are placed in the type of that process, and other processes do not rewrite them
  directly.

Processes pass values to each other through `t_state`. In addition, there are functions that ask a process for a value,
such as the water level of a reservoir or the width of flow set by a channel width, and procedures that hand over
settings during the preparation. Apart from updating the air temperature, a process changes values held by another
during the computation in only three places; they are listed in
[section 2 of Program structure](program_structure.md#layers).

### How the features of Fortran are used

| Feature | How it is used | Aim |
|---|---|---|
| Modules and `use …, only:` | Only the names that are used are taken in | A reader can trace where a name comes from |
| Derived types and `intent` | `run_step` receives the type of each process as an argument, and types that are only read are `intent(in)` | The list of arguments shows what changes what, and the compiler checks it |
| Procedure pointers | Where one of several is chosen, such as the kind of grid or the infiltration model, the choice is made once during the preparation | No branches that choose again inside the time loop |
| Submodules | Large modules (flow, sediment) separate the declarations of their interfaces from their contents | The contents can be changed without recompiling the modules that use them |
| Two modules with the same interface | `m_parallel`, the base of the parallelization, has a serial version and an MPI version, with the same names and arguments | Both are built without writing cases in the computation |
| Arrays of a type | Everything one grid needs is put together in the type `t_encflow`, and there are as many of them as there are grids | The same procedures are reused for computations with a fine grid inside a coarse one (**nesting**) |

**Parallelization** has two levels. The grid is divided into bands that lie one after another from north to south. A
**rank** (MPI) takes charge of one band, and **threads** (OpenMP) share the rows within a band. Several ranks can run on
one computer or be spread over many computers. Sums such as the total amount of water are formed by adding the subtotals
of the rows always in the same order. This prevents the last digits from changing with the order of addition, and keeps
the results bit-identical ([Parallel execution](parallel.md)).

### Steps for adding a process

1. Write `list_<name>`, which reads the settings, and `m_<name>`, which computes (preparation, computation, clean-up).
   Add `fn_<name>` to the overall settings (`t_sysparam`), and the name of the settings group to the table in
   `m_nmlfile`.
2. Add the arrays: to `t_state` if other processes use the quantity too, otherwise to the type of your own module.
3. In `m_main`, call the preparation and the clean-up, and add one call of the computation at the right stage of
   `run_step`. Make it return without doing anything when `fn_<name>` is empty.
4. Add the ledger, and the output for saving and restarting.
5. Check that, when it is not switched on, the results are the same as before to the last digit. Add a verification case
   that compares the answer, when it is switched on, with an analytical solution or a conservation law.

[Section 8 of Program structure](program_structure.md#example) has a worked example that was compiled and run. The
detailed map for people who take part in the development is [architecture.md](../../architecture.md), and the record of
the rules is [developer.md](../../developer.md) (both in Japanese only).

### Connecting to other programs

ENCflow can also be a part in the method "couple while running" of Fig. 4. It has a **BMI** (Basic Model
Interface)[^hutton20], a common interface for coupling models of the geosciences. From Python and other languages you
can advance the computation step by step, read the water depth or the ground elevation on the way, and write the rain or
the ground elevation ([external coupling](../../../bmi/README.en.md); rain can be written when it is not given in the
settings, the ground elevation when no process that changes the terrain is used). For example, there is a sample that
couples the flow with a Python program that moves ships and containers one by one. The core of the computation runs
without this facility.

<a id="position"></a>

## 9. How it differs from other models, and what it is good for

Models of surface phenomena have grown deep in each field. River-hydraulics models compute flow and sediment in detail,
but few of them include snow or groundwater flow. Catchment-hydrology models are the reverse. Tsunamis, groundwater,
debris flows and the evolution of landforms each have excellent specialised models, too.

Other models also couple many processes. Some solve everything from rainfall to debris flow in succession; others suit
floods in which a storm surge and heavy rain overlap. The widest range in detail is covered by product suites that combine
one program per field, such as flow, waves, sediment and water quality. The suites call these programs modules (they are not
the Fortran modules of [section 8](#program)). Some suites are open (TELEMAC, and the computational part of Delft3D FM);
others have to be paid for, and their source code is not open (MIKE).

![Table of how closely each type of model computes each phenomenon](../../figs/overview_position_en.svg)

**Fig. 9:** Types of models and the phenomena they compute. A filled circle marks detailed equations or many options, an
open circle simple equations or only some of the processes, and a dash what is usually not included (what a model only
receives as input also gets a dash). Each mark is set by the example model of the row that computes the phenomenon in most
detail, so a single model does not necessarily have all the marks of its row. Where the equations are about equally
detailed, ENCflow and the other models get the same mark. Wells and underground cut-off walls count as subsurface water, as
in [section 5](#process). The marks are a rough classification that the ENCflow side read from public documents. For the
functions of each model, see [Comparison with other models](../comparison.md) and the manuals of the models.

ENCflow keeps the detail low and computes a wide range with one open program, on one grid and in one time loop. It does not
compete on accuracy with the specialised models of each field.

| Questions that suit ENCflow | Questions that suit a specialised model |
|---|---|
| What happens when many processes are linked? | I want to determine one process with the accuracy that a design needs |
| When conditions and processes are switched on and off, which of them matters? | I want to know the three-dimensional shape of a flow, layers caused by differences in the weight of the water, turbulence |
| Does the phenomenon next to my field affect my results? | I want to determine each pipe of a sewer network, or the operation of each gate |
| I want to learn the mechanisms by running them on my own computer | I want to predict a storm surge or waves from a typhoon |

What we recommend is to use them in sequence. First, couple the whole with ENCflow and get an idea of which processes
control the result. Then examine in detail only the processes that matter, with specialised models and observations.

<a id="limits"></a>

## 10. What it cannot do, and the limits of accuracy

- **Each process is an approximation.** For the same phenomenon, a specialised model has more detailed equations and a
  longer record of use.
- **Flows are averaged over the depth.** Three-dimensional eddies, flow directions that differ between top and bottom,
  and movements caused by differences in temperature or turbidity are not computed (only salt water is treated, as a
  separate layer below the fresh water).
- **Some phenomena are not computed.** Among them are the generation of a storm surge by a typhoon, the growth of waves
  by the wind, the dilute, hot surges that accompany pyroclastic flows, eruption plumes, several aquifers deep
  underground, and the flow in each pipe of a sewer network. Lists are in [Use cases](usecases.md) and the
  [README](../../../README.md).
- **The answer changes with the grid spacing.** Shapes smaller than a cell enter only through coefficients. In some
  phenomena, like the landslide dam of [section 4](#chain), a different grid changes the height greatly.
- **The more you couple, the more values you have to decide.** Values that are not known, such as the strength of the
  soil, the rate of infiltration and the size of the grains, pile up. Results that look real are no evidence that they
  are right. Do not decide from one computation; give the values a range and compare.
- **There is an error from the order.** For processes that influence each other quickly, halve the time step and check
  that the result does not change ([section 3](#coupling)).
- **The area is limited, too.** ENCflow is meant for areas in which the roundness of the earth can be neglected (areas
  that a projected coordinate system can represent). It is not meant for continents.

For disaster prevention or design, check the results against records of the site in question, and have a specialist of
the field read them.

<a id="start"></a>

## 11. How to start, and what to read next

If you are new, the following order prepares you to start your own computations.

1. Build the program with the [installation guide](../install.md).
2. [Tutorial wave](../../../tutorials/wave/en/README.md): a wave spreading on a water surface. How to run, how to read
   the results, how to choose the time step.
3. [Tutorial chichibu](../../../tutorials/chichibu/en/README.md): rain on a catchment with real terrain. Terrain data,
   rain, groundwater, the water balance.
4. [Tutorial new_case](../../../tutorials/new_case/en/README.md): copy the teaching material and turn it into a
   computation of your own.

After that, look things up by what you want to know.

| What you want to know | Pages |
|---|---|
| Which features to combine for your phenomenon | [Use cases](usecases.md), [Examples](../../../examples/README.en.md) |
| How to write a settings file | [User's Guide, Part I](../users_guide.md) |
| Basics of computing flows | Primers: [shallow water equations](shallow_water.md), [Courant number](courant.md), [eight and four neighbours](connectivity.md) |
| Basics of each phenomenon | Primers: [rainfall-runoff](runoff_guide.md), [sediment and landform change](geomorph_guide.md), [slope failures and debris flows](debris_flow.md), [waves and currents on the coast](coastal_waves.md), [advection-dispersion equation](advection_dispersion.md) |
| How far the results can be trusted | [Verification and validation](../validation.md) |
| How it differs from other models | [Comparison with other models](../comparison.md) |
| How to add a feature or connect a program | [Section 8](#program), [Program structure](program_structure.md), [external coupling](../../../bmi/README.en.md) |

## 12. Summary

- Computing a flow means adding and subtracting the water of each cell, again and again in short steps. The grid spacing
  and the time step set the detail and the cost.
- There are four ways to couple several processes: pass the results, couple while running, share the state, and solve
  simultaneously. Each has its strengths and weaknesses.
- ENCflow places one set of state quantities on one grid and computes the processes in a fixed order. The next process
  uses what one process has changed as it is, so a chain of events can be followed without cutting it.
- The error of computing in turn normally becomes smaller with the time step. Slow processes are updated at intervals or
  accelerated.
- The program has the same shape: one module per process, one type for the shared quantities, one procedure for the
  order of coupling.
- Each process is an approximation, and some fields have not yet been compared with field observations. ENCflow suits a
  way of working in which you couple the whole to get an idea, and then settle what matters with specialised models and
  observations.

<a id="words"></a>

## Addendum: similar words sorted out

| Word | Meaning on this page | How it differs from similar words |
|---|---|---|
| Process | Each of the parts that make up a phenomenon, such as rain, groundwater or surface flow | A compound phenomenon arises when several processes influence each other |
| State | The set of quantities that change during the computation (depth, ground elevation and so on) | Forcing is rain or a tide level given from outside. Parameters are values decided beforehand, such as the roughness coefficient |
| Cell, grid | A cell is one square, the grid is all of them | The line that joins the centres of neighbouring cells is called an edge. The discharge of water is computed for each edge |
| Time step | The length of time advanced in each repetition | An update interval is the interval at which a slow process is computed again. It is longer than the time step |
| Coupling | Linking the computations of processes | The way of coupling is distinguished by the four methods, from passing results to solving simultaneously |
| Model, program | A model expresses a phenomenon by equations. A program solves them on a computer | The term numerical model often means both together |
| Verification, validation | Are the equations solved correctly? Do the equations fit reality? | In everyday English the two words are often used interchangeably |

## References

[^gill14]: Gill, J. C. and Malamud, B. D. (2014): Reviewing and visualizing the interactions of natural hazards. *Reviews of Geophysics*, 52(4), 680–722. doi:10.1002/2013RG000445 (from the abstract)
[^santiago19]: Santiago-Collazo, F. L., Bilskie, M. V. and Hagen, S. C. (2019): A comprehensive review of compound inundation models in low-gradient coastal watersheds. *Environmental Modelling & Software*, 119, 166–181. doi:10.1016/j.envsoft.2019.06.002 (the four terms are defined in its Table 1; checked in the accepted manuscript. The examples, strengths and costs in Fig. 4 were arranged for this page)
[^kollet06]: Kollet, S. J. and Maxwell, R. M. (2006): Integrated surface–groundwater flow modeling: A free-surface overland flow boundary condition in a parallel groundwater flow model. *Advances in Water Resources*, 29(7), 945–958. doi:10.1016/j.advwatres.2005.08.006 (builds the surface flow into a three-dimensional groundwater computation as the condition at its upper boundary; from the abstract)
[^santillana16]: Santillana, M., Zhang, L. and Yantosca, R. (2016): Estimating numerical errors due to operator splitting in global atmospheric chemistry models: Transport and chemistry. *Journal of Computational Physics*, 305, 372–386. doi:10.1016/j.jcp.2015.10.052 (Sect. 2.1 sets out the splitting error for linear problems: computing in turn is first-order accurate, and there is no error if swapping the order of two computations gives the same result; checked in the arXiv version)
[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052
[^hutton20]: Hutton, E. W. H., Piper, M. D. and Tucker, G. E. (2020): The Basic Model Interface 2.0: A standard interface for coupling numerical models in the geosciences. *Journal of Open Source Software*, 5(51), 2317. doi:10.21105/joss.02317
