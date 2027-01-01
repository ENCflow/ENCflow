# The advection-dispersion equation: advection, diffusion and dispersion (primer for the water quality chapter)

> English mirror of docs/users_guide/advection_dispersion.md. The Japanese file is the master copy.

[Back to the water quality chapter](wq.md) | [Back to the user's guide index](../users_guide.md) | [How the equation is solved (water-quality models)](wq_models.md#7-horizontal-mixing)

**"When and how far does a substance travel after it enters a river or a lake, and how dilute is it when it arrives?"
We look at this in three parts: advection, diffusion and dispersion.**

This page is a primer for people meeting water quality computation for the first time. Dye poured into a river moves
downstream with the water and becomes longer and paler on the way. The equation that describes this motion and this
spreading is the **advection-dispersion equation**. The page explains, in order, what each of the similar words
"advection", "diffusion", "dispersion", "mixing" and "numerical diffusion" refers to, in which situations each
matters, and how each is handled on a computer. At the end we look at how ENCflow computes them. Equations do appear,
but the notation is explained from the start and no knowledge of fluid mechanics is assumed. How to write the settings
is described in the [water quality chapter](wq.md), and the details of the discretization in
[Water-quality models](wq_models.md#7-horizontal-mixing).

If you are in a hurry, [the figure of section 2](#terms), [section 5](#stages) and [section 9](#encflow) are enough.
Words you do not know can be looked up in the [glossary](../glossary.md).

**Contents**

1. [A substance is carried by the water and spreads on the way](#1-a-substance-is-carried-by-the-water-and-spreads-on-the-way)
2. [The advection-dispersion equation -- an account of the amount of substance](#2-the-advection-dispersion-equation----an-account-of-the-amount-of-substance)
3. [Diffusion -- random motion evens out the concentration](#3-diffusion----random-motion-evens-out-the-concentration)
4. [Dispersion -- velocity differences stretch the substance](#4-dispersion----velocity-differences-stretch-the-substance)
5. [Which kind of spreading matters where](#5-which-kind-of-spreading-matters-where)
6. [The number of dimensions solved changes the meaning of the coefficients](#6-the-number-of-dimensions-solved-changes-the-meaning-of-the-coefficients)
7. [How the concentration peak falls](#7-how-the-concentration-peak-falls)
8. [What is difficult on a computer](#8-what-is-difficult-on-a-computer)
9. [ENCflow carries the substance with the same flows as the water](#9-encflow-carries-the-substance-with-the-same-flows-as-the-water)
10. [Limits of the advection-dispersion equation itself](#10-limits-of-the-advection-dispersion-equation-itself)
11. [Summary](#11-summary)
- [Addendum: similar words sorted out -- the several meanings of "dispersion" and "diffusion"](#addendum-similar-words-sorted-out----the-several-meanings-of-dispersion-and-diffusion)

<a id="concept"></a>

## 1. A substance is carried by the water and spreads on the way

Suppose that dye is released all at once as a band from bank to bank of a river. The band moves downstream with the
water and becomes longer and paler as it goes. Three things are happening.

- **Advection**: the flow of the water carries the substance. If the velocity is the same everywhere, the band moves
  without changing its shape or its strength.
- **Diffusion**: the random motion of molecules and eddies scatters the substance from places of high concentration to
  places of low concentration. The band becomes wider and paler.
- **Dispersion**: the fast water and the slow water in the flow carry the substance ahead or hold it back, and stretch
  the band. Seen in the averaged concentration, the band becomes wider and paler, just as with diffusion.

![How advection, diffusion and dispersion differ](../../figs/advdisp_sketch_en.svg)

Diffusion and dispersion give very similar results and are written with an equation of the same form. Their causes are
different, however, so what sets their strength is different too. This difference is the central topic of this page.

### Concentration, amount and load

The **concentration** $`C`$ is the mass of the substance contained in 1 m³ of water. Measured in g/m³, it is the same
number as in the familiar mg/L. The concentration times the volume of the water is the mass of the substance; the
concentration times the discharge is the mass that passes in one second. The latter is called the **load**. In the
end, the computation of a substance is an account of this mass.

This page uses the following river as its example.

> **The example river**: a gently curving river 30 m wide and 2 m deep with a velocity of 1 m/s (discharge 60 m³/s).
> The shear velocity, which appears in section 3, is taken as 0.08 m/s.

If waste water of 500 mg/L keeps flowing into this river at 0.3 m³ per second, the load is 0.3 × 500 = 150 g/s. After
it has mixed completely with the water of the river (concentration 0), the concentration is 150 ÷ (60 + 0.3) ≈ 2.5
mg/L. **For a substance that keeps entering, the concentration after complete mixing is set by the load and the
discharge alone and does not depend on how the substance spreads.** What a computation of advection and dispersion
answers are the questions that come before this.

- Until the mixing is complete, where is the concentration high, and how high? Is the bank with the water intake on
  the high side or on the low side?
- When a substance enters for a short time only, how much lower is the peak of the concentration by the time it
  arrives?
- When does it arrive, and when has it passed?

### Premises for the rest of the page

We assume that the substance **moves at the same velocity as the water and does not change the flow**. Dissolved
substances and particles too fine to settle are of this kind. Sand that settles, oil that floats on the surface, and
salt water that is heavier than its surroundings are not covered as they stand ([section 10](#limits)).

<a id="equation"></a>

## 2. The advection-dispersion equation -- an account of the amount of substance

Divide the river into short reaches and consider the amount of the substance in one of them.

> increase of the amount in the reach = amount entering from upstream − amount leaving downstream + amount added or
> lost within the reach

The "amount entering and leaving" consists of the part carried along with the water (advection) and the part that
moves because the concentration differs from place to place (diffusion and dispersion). For a river whose velocity
$`u`$ and cross-section are the same everywhere, this gives the following equation.

```math
\frac{\partial C}{\partial t}
 + u\,\frac{\partial C}{\partial x}
 = D\,\frac{\partial^2 C}{\partial x^2} + S
```

This is the simplest form of the **advection-dispersion equation** (also called the advection-diffusion equation).

| Symbol | Meaning | Unit |
|---|---|---|
| $`t`$ | time | s |
| $`x`$ | position along the flow | m |
| $`C`$ | concentration | g/m³ (= mg/L) |
| $`u`$ | velocity | m/s |
| $`D`$ | strength of the spreading (diffusion coefficient, dispersion coefficient, mixing coefficient) | m²/s |
| $`S`$ | rate of addition or loss | g/m³/s |

**How to read the symbols.** $`\partial C/\partial t`$ is "the rate of change in time, seen at one place", and
$`\partial C/\partial x`$ is "the rate of change from place to place, seen at one time (the gradient of the
concentration)". $`\partial^2 C/\partial x^2`$ is "how that gradient changes from place to place"; it is negative at
the top of a peak of the concentration and positive at the bottom of a trough. The term with $`D`$ therefore lowers
peaks and fills troughs. Halfway up a straight slope it is 0: as much enters as leaves, so the concentration does not
change.

<a id="terms"></a>

### Names and meaning of the terms

![The terms of the advection-dispersion equation and what each one does](../../figs/advdisp_terms_en.svg)

| Term | Name (other names) | Meaning | Where it becomes large |
|---|---|---|---|
| $`\dfrac{\partial C}{\partial t}`$ | **rate-of-change term** (unsteady term, storage term) | the concentration at that place changes in time | when the front or the tail of the concentrated water passes |
| $`u\,\dfrac{\partial C}{\partial x}`$ | **advection term** (convective term) | water of a different concentration arrives | where the flow is fast and the concentration changes along the flow |
| $`D\,\dfrac{\partial^2 C}{\partial x^2}`$ | **diffusion and dispersion term** (mixing term) | the substance moves from high to low concentration and is evened out | where the concentration changes abruptly: a narrow band just after the entry, the edge of a plume along a bank |
| $`S`$ | **reaction and source term** (source and sink terms) | added by inflow; lost by decay and settling | at the point of entry; with substances that decay fast; in lakes and ponded areas, where the water stays long |

### When the depth changes from place to place

In real rivers and lakes, both the depth and the velocity change with the place and the time. When the concentration
is represented by its average over the depth and solved in the two horizontal directions (two dimensions in plan), the
equation is written in the following form. $`h`$ is the depth and $`\mathbf{u}`$ the velocity vector.

```math
\frac{\partial (hC)}{\partial t} + \nabla\cdot(h\mathbf{u}\,C)
 = \nabla\cdot(h\,D\,\nabla C) + h\,S
```

$`hC`$ is the amount of the substance under 1 m² of the water surface (g/m²). $`\nabla\cdot`$ stands for "what leaves
minus what enters", and $`\nabla C`$ for "the direction in which the concentration rises most steeply, and its
gradient". The notation has changed, but the content is still "an account of the amount of substance".

This equation is the counterpart of the account of the amount of water (the continuity equation).

```math
\frac{\partial h}{\partial t} + \nabla\cdot(h\mathbf{u}) = 0
```

If the concentration is the same everywhere, the term with $`D`$ is 0 and the equation above reduces to the continuity
equation multiplied by the concentration. In other words, **water of uniform concentration keeps its uniform
concentration when it becomes deeper and when it becomes faster**. That is obvious, but on a computer it breaks down
unless the accounts of the water and of the substance are carefully matched ([section 8](#numerics)). Where rain or
spring water is added, the concentration approaches that of the added water (clean water dilutes it).

<a id="diffusion"></a>

## 3. Diffusion -- random motion evens out the concentration

A drop of ink in still water spreads little by little, even though the water seems to be at rest. The water molecules
are always moving and push the ink particles from all sides. The motion of each particle is random, but a large number
of them together spreads in a definite way.

![Diffusion: random steps, yet the crowd spreads at a fixed rate](../../figs/advdisp_diffusion_en.svg)

*Simulation in which 4000 points placed at one spot take a step in a random direction again and again (trial
calculation; fig_advection_dispersion.py).*

None of the points is trying to move outwards. Where the concentration is high there are many points, so many points
leave. That alone produces a net movement from high to low concentration. Written as an equation, this is **Fick's
law**.[^fick1855]

```math
F = -\,D\,\frac{\partial C}{\partial x}
```

$`F`$ is the amount of the substance that passes through an area of 1 m² in one second. It is proportional to the
gradient of the concentration and directed from high to low concentration. The factor of proportionality $`D`$ is
called the **diffusion coefficient**. The difference of $`F`$ between the two ends of a reach gives the
$`D\,\partial^2 C/\partial x^2`$ of section 2.

### The width of the spreading grows with the square root of time

A substance that starts from one spot spreads as a normal distribution (a bell shape). Measured by the standard
deviation $`\sigma`$, its width is as follows.

```math
\sigma = \sqrt{2\,D\,t}
```

Seen in one direction, about 68 % of the substance lies within $`\sigma`$ on either side of the centre and about 95 %
within $`2\sigma`$. The width is not proportional to the time. Random steps go back and forth, so **spreading twice as
far takes four times as long**. This formula is used many times below. It is almost all that is needed to estimate the
time and the distance of mixing.

### In a river, eddies do the mixing, not molecules

Diffusion by the motion of molecules (**molecular diffusion**) is very slow. The diffusion coefficient of common salt
is about 1.6 × 10⁻⁹ m²/s (at 25 °C),[^haynes12] so by the formula above it takes about 9 hours to spread 1 cm, about
36 days for 10 cm and about 10 years for 1 m.

The water of a river mixes far faster, because large and small eddies in the flow carry the water in whole lumps. This
is called **turbulent diffusion** (eddy diffusion). The motion of the eddies is random as well, so over a sufficiently
long time it can be represented by an equation of the same form as Fick's law with a far larger coefficient.

The strength of the eddies is set by the strength of the friction at the bed. Expressed in the unit of a velocity, it
is called the **shear velocity** $`u_*`$.

```math
u_* = \sqrt{g\,h\,S_f}
```

$`g`$ is the acceleration of gravity and $`S_f`$ the friction slope, which equals the slope of the bed in a flow whose
depth and velocity do not change. The shear velocity is about 3 to 11 % of the mean velocity (trial calculation for
depths of 1 to 10 m and Manning roughness coefficients of 0.015 to 0.035). The size of the eddies is limited by the
depth, so the coefficient of turbulent diffusion in a river is proportional to **depth × shear velocity** and is given
as a multiple of it.

| Direction of the mixing | Guide value of the coefficient | Example river ($`h\,u_*`$ = 0.16 m²/s) |
|---|---|---|
| over the depth | $`0.067\,h\,u_*`$ | 0.011 m²/s |
| across the river (straight channel) | $`0.15\,h\,u_*`$ (±50 %) | 0.024 m²/s |
| across the river (gently curving river) | $`0.6\,h\,u_*`$ (±50 %) | 0.096 m²/s |

*The guide values are from Fischer et al. (1979).[^fischer79] The value for gently curving rivers includes the part
due to the sideways flow that bends and irregular banks produce.*

The 0.011 m²/s over the depth of the example river is about 7 million times the molecular diffusion of salt. The
strength of the mixing across the river differs greatly from river to river. The value measured in a straight sand-bed
canal was $`0.24\,h\,u_*`$,[^fischer67] and the value measured in a reach that consists of one large, severe bend was
$`3.3\,h\,u_*`$.[^lau81]

In lakes and the sea, the size of the eddies that spread a substance horizontally is not limited by the depth. The
larger the patch grows, the larger the eddies that take part in the mixing. In the empirical law compiled from dye
experiments in the sea, the coefficient is about 0.6 m²/s for a patch of 1 km, 8 m²/s for 10 km and 100 m²/s for 100
km.[^okubo71]

<a id="dispersion"></a>

## 4. Dispersion -- velocity differences stretch the substance

The velocity of a river is not the same throughout its cross-section. It is fast near the surface and slow near the
bed, fast in the middle of the river and slow near the banks. These differences spread a substance along the flow far
more strongly than turbulent diffusion does.

![Dispersion: velocity differences plus vertical mixing become a spread along the flow](../../figs/advdisp_shear_en.svg)

*Simulation of 20,000 particles released uniformly from the surface to the bed (trial calculation;
fig_advection_dispersion.py), as seen by an observer who moves at the mean velocity.*

From left to right, the figure shows the following.

1. At first the velocity differences only tilt the band. The particles near the surface shift forwards and those near
   the bed shift backwards.
2. Then the eddies move the particles up and down. A particle that was near the surface moves close to the bed and now
   begins to lag behind.
3. After a long travel, every particle has gone back and forth between the fast layers and the slow layers many times.
   On average, every particle advances at the mean velocity, but it is displaced forwards or backwards at random by
   what it has gained or lost so far.

This "random displacement forwards and backwards" is the same as the motion of the points in section 3. The
concentration averaged over the depth therefore follows **an equation of the same form as diffusion** after a
sufficiently long travel. This is **dispersion** (shear dispersion). Taylor showed it in 1953 for the slow flow in a
thin tube[^taylor53] and extended it to turbulent flow in the following year.[^taylor54] In a flow with a water
surface, such as a river, the logarithmic velocity profile gives the following coefficient for the dispersion due to
the velocity differences over the depth.[^elder59][^fischer68]

```math
D_L = 5.93\,h\,u_*
```

In the example river this is 0.95 m²/s, about 10 times the mixing across the river.

### The faster the mixing, the weaker the dispersion along the flow

With diffusion, the stronger the motion that mixes, the stronger the spreading. With dispersion it is the other way
round. The faster the cross-section mixes, the **weaker** the spreading along the flow, because the fast water and the
slow water change places quickly and are averaged before a difference builds up.

The size can be estimated too. By the formula of section 3, a mixing with the coefficient $`\varepsilon`$ takes a time
of about $`b^2/\varepsilon`$ to cross a section of the width $`b`$. During this time a particle keeps shifting
forwards or backwards at $`\Delta U`$, its difference from the mean velocity. If this shift is regarded as "one step"
of a random motion, the coefficient of the spreading is proportional to "the square of the length of a step ÷ the time
of a step".

```math
K \;\propto\; \frac{\left(\Delta U\; b^2/\varepsilon\right)^2}{b^2/\varepsilon}
 = \frac{\Delta U^2\, b^2}{\varepsilon}
```

The dispersion is stronger the larger the velocity difference and the wider the section that has it, and weaker the
stronger the mixing across the section. A river is usually more than 10 times as wide as it is deep, so **the
dispersion due to the velocity differences across the river is far larger than that due to the velocity differences
over the depth**. The coefficients measured in natural rivers are $`40\,h\,u_*`$ to $`800\,h\,u_*`$.[^fischer68] The
following empirical formula estimates the coefficient from the width of the river $`W`$.[^fischer79]

```math
K = 0.011\,\frac{u^2\,W^2}{h\,u_*}
```

It is the proportionality above, with the velocity difference replaced by the velocity $`u`$ and the mixing across the
river by $`h\,u_*`$. For the example river it gives about 60 m²/s. The error of the estimate is large, however: in a
review that compared the formula with 660 sets of measurements, 31 % of the estimates were within about 0.5 to 2 times
the measured values.[^zhao21]

### Averaging makes the dispersion term appear

Dispersion is not a property of the water itself. **It uses a coefficient to make up for the velocity differences that
averaging has hidden.** If the velocity and the concentration are split into their averages over the section (or over
the depth), $`\overline{u}`$ and $`\overline{C}`$, and the deviations from them, $`u'`$ and $`C'`$, the average of the
transported substance becomes as follows.

```math
\overline{u\,C} = \overline{u}\;\overline{C} \;+\; \overline{u'\,C'},
\qquad
\overline{u'\,C'} \approx -\,K\,\frac{\partial \overline{C}}{\partial x}
```

The first term on the right-hand side is the advection and the second the dispersion. If the concentration differs
between the fast places and the slow places, a transport remains that the mean velocity alone does not count. Once the
section is sufficiently mixed, this remainder can be written as proportional to the gradient of the mean concentration
(the equation on the right).[^taylor53][^aris56] Conversely, in a computation that divides the river into a fine
**grid** (small squares laid out like a checkerboard; one of the squares is called a **cell**) and solves the velocity
differences, their part of the spreading comes out as a result of the computation, and there is no need to add it with
a coefficient ([section 6](#dimensions)).

### It takes a distance to reach the form of diffusion

The equation of dispersion does not hold just after the release. On the left of the figure the band is only tilted,
and the averaged concentration has a long tail on the upstream side. The table compares the width of the simulated
particles with the formula $`\sqrt{2 \times 5.93\,h\,u_*\,t}`$.

| Distance travelled | Width ÷ depth | Ratio to the formula | Asymmetry of the distribution (skewness; 0 if symmetric) |
|---|---|---|---|
| 10 depths | 1.7 | 0.55 | −1.17 |
| 100 depths | 9.0 | 0.93 | −0.56 |
| 1000 depths | 30 | 0.99 | −0.18 |

*Trial calculation with a logarithmic velocity profile, a vertical mixing coefficient of $`0.41\,u_*\,z\,(1 - z/h)`$
($`z`$ is the height above the bed) and $`u_* = 0.08\,u`$.*

The same happens with the velocity differences across the river, over a much longer distance ([section 5](#stages)).

### The three compared

| | Advection | Diffusion (turbulent diffusion) | Dispersion |
|---|---|---|---|
| Cause | the mean flow of the water | the random motion of eddies and molecules | the velocity differences within the section and the mixing that evens them out |
| Concentration peak | moves and keeps its shape | becomes lower and wider; symmetric | becomes lower and longer; at first with a tail on the upstream side |
| Direction | along the flow | in every direction | mainly along the flow |
| What sets the strength | the velocity | the strength and the size of the eddies | the velocity differences and the size of the section; weaker the stronger the mixing |
| Written as | $`u\,\partial C/\partial x`$ | $`D\,\partial^2 C/\partial x^2`$ | the same form as diffusion, with a different coefficient |

<a id="stages"></a>

## 5. Which kind of spreading matters where

### The ratio of carrying to spreading -- the Péclet number

Travelling a distance $`L`$ downstream at the velocity $`u`$ takes the time $`L/u`$. By the formula of section 3, the
width reached in this time is $`\sqrt{2DL/u}`$. The ratio of the two is set by a single number.

```math
\frac{\sigma}{L} = \sqrt{\frac{2}{Pe}},
\qquad
Pe = \frac{u\,L}{D}
```

$`Pe`$ is called the **Péclet number**. The larger it is, the more the substance stays together on its way; the
smaller it is, the more it is scattered by the time it arrives.

| Situation | Distance $`L`$ | Velocity $`u`$ | Coefficient $`D`$ | Time to arrive | Width $`\sigma`$ | $`\sigma/L`$ | $`Pe`$ |
|---|---|---|---|---|---|---|---|
| example river (along the flow) | 10 km | 1 m/s | 60 m²/s | 2.8 hours | 1.1 km | 0.11 | 170 |
| slow current in a lake | 10 km | 0.02 m/s | 8 m²/s | 5.8 days | 2.8 km | 0.28 | 25 |
| groundwater | 10 m | 1 m/day | 1 m²/day | 10 days | 4.5 m | 0.45 | 10 |

*Trial calculation. The coefficient of the example river is from the empirical formula of section 4, and that of the
lake is the value of the empirical law of section 3 at 10 km. In groundwater, the dispersion due to the velocity
differences between the pores of the soil is expressed as "velocity × a length (the dispersivity)";[^freeze79] the
dispersivity is assumed to be 1 m, one tenth of the distance.*

- **When it arrives is set by the advection.** Doubling the coefficient hardly changes the time at which the centre of
  the concentration peak arrives (the dilute front arrives earlier).
- **Across the river there is no mean flow.** However small the coefficient, whether the substance reaches the far
  bank is decided by the mixing alone.
- In lakes, the sea and groundwater, where the flow is weak, a substance is widely scattered by the time it arrives,
  so check both the advection and the spreading.

### The three stages of a substance that entered a river

An ordinary river is far shallower than it is wide, so a substance that enters at the bank first mixes up and down,
then over the full width of the river, and after that keeps growing longer along the flow.

![The three stages of mixing in a river and how far they reach](../../figs/advdisp_stages_en.svg)

1. **Mixing over the depth.** The time in which the $`\sqrt{2Dt}`$ of section 3 reaches the depth is
   $`h^2/(2 \times 0.067\,h\,u_*)`$, and the distance travelled in this time is $`7.5\,h\,u/u_*`$. In the example
   river this is 93 depths, about 190 m. Remember it as **around 100 depths** and you will have the right order of
   magnitude.
2. **Mixing across the river.** By the same reasoning, the distance at which $`\sqrt{2\varepsilon_t t}`$ reaches the
   width of the river $`W`$ is $`0.5\,u W^2/\varepsilon_t`$ ($`\varepsilon_t`$ is the mixing coefficient across the
   river). A calculation that includes the effect of the banks gives about $`0.4\,u W^2/\varepsilon_t`$ as the
   distance at which a substance that entered at the bank is nearly mixed over the full width (the concentration is
   within ±5 % of the mean everywhere). For an entry in the middle of the river the width to be crossed is half as
   large, so the distance is a quarter of this.[^fischer79]
3. **Nearly uniform over the section.** The dispersion due to the velocity differences across the river has taken full
   effect, and the one-dimensional advection-dispersion equation averaged over the section describes the substance.

| River | Width | Depth | Velocity | $`h\,u_*`$ | Mixing across the river ÷ $`(h\,u_*)`$ | End of 1 | End of 2 |
|---|---|---|---|---|---|---|---|
| small stream | 3 m | 0.3 m | 0.4 m/s | 0.018 m²/s | 0.6 | 30 m | 130 m |
| straight canal | 24 m | 1.6 m | 0.66 m/s | 0.064 m²/s | 0.24 | 160 m | 9.9 km |
| example river | 30 m | 2 m | 1 m/s | 0.16 m²/s | 0.6 | 200 m | 3.8 km |
| large river | 190 m | 2.7 m | 1.75 m/s | 0.19 m²/s | 0.6 | 270 m | 220 km |

*Trial calculation. The end of 1 is 100 depths, and the end of 2 is $`0.4\,u W^2/\varepsilon_t`$ (entry at the bank).*

- The wider the river, the longer stage 2, and it grows quickly, because the distance is proportional to the square of
  the width.
- The straight canal is narrower than the example river and yet needs 2.6 times the distance, because its mixing
  across the river is only about one sixth as strong.
- In a large river, stage 2 is estimated to exceed 100 km. In a test on the Missouri River, 150 to 220 m wide, in
  which dye was released continuously, the concentrations at the two banks still differed by a factor of 5 at 10 km
  downstream.[^yotsukura70]

Only in stage 3 may one assume that "the pollution arrives at the fully mixed concentration (load ÷ discharge)".
Before that, one and the same cross-section has places with many times this concentration and places with almost none
of the substance.

<a id="dimensions"></a>

## 6. The number of dimensions solved changes the meaning of the coefficients

If dispersion "makes up for the velocity differences that averaging has hidden", then what has to go into the
coefficient depends on what the computation solves and what it averages.

| Dimensions of the computation | What is solved as velocity | What the coefficient makes up for | Guide value (example river) |
|---|---|---|---|
| three dimensions | the velocity differences over the depth and across the river, and the sideways flow produced by bends | mixing by eddies | over the depth $`0.067\,h\,u_*`$ (0.011 m²/s), across the river $`0.15\,h\,u_*`$ (0.024 m²/s) |
| two dimensions in plan (averaged over the depth) | the velocity differences across the river | in addition, the dispersion due to the velocity differences over the depth and the mixing by the sideways flow | along the flow $`5.93\,h\,u_*`$ (0.95 m²/s), across the river $`0.6\,h\,u_*`$ (0.096 m²/s) |
| one dimension (averaged over the section) | only the mean velocity of the section | in addition, the dispersion due to the velocity differences across the river | along the flow $`40`$ to $`800\,h\,u_*`$ (6 to 130 m²/s; 60 m²/s by the empirical formula of section 4) |

The "coefficient along the flow" of one and the same river differs by a factor of 60 between two dimensions in plan
and one dimension. Neither is wrong; what they solve as velocity is different. Two mistakes that are easy to make
follow from this.

- **Do not put a dispersion coefficient obtained from a tracer test in a river directly into a two-dimensional
  computation.** The value obtained from a test is usually the one-dimensional one. The velocity differences across
  the river would be counted twice, by the velocity distribution and by the coefficient, and the substance would
  spread too much.
- **Even in a two-dimensional computation, a river represented by one cell across its width is the same as a
  one-dimensional computation.** The velocity differences across the river are not solved, so the one-dimensional
  coefficient is needed.

A two-dimensional computation needs one more precaution. The coefficients along the flow and across the river differ
by a factor of 10 (40 in a straight channel), while the direction of the flow changes from place to place. The
coefficient is therefore made a **tensor** (a coefficient whose value depends on the direction) that turns with the
direction of the flow $`\mathbf{e}`$.

```math
\mathbf{D} = D_T\,\mathbf{I} + (D_L - D_T)\,\mathbf{e}\,\mathbf{e}^{T}
```

$`D_L`$ is the coefficient along the flow, $`D_T`$ the one across the river, and $`\mathbf{I}`$ the identity matrix. A
gradient of the concentration along the flow is multiplied by $`D_L`$ and one across the flow by $`D_T`$. Other
two-dimensional models also offer coefficients of this form (the defaults of the Elder option of TELEMAC-2D are
$`6\,h\,u_*`$ and $`0.6\,h\,u_*`$).[^chagdali21] Very few studies, however, have checked the choice of the
coefficients against independent measurements.[^mignot23]

<a id="peak"></a>

## 7. How the concentration peak falls

### A substance that entered all at once

In a uniform flow, the advection-dispersion equation can be solved by hand. When a mass $`M`$ of a substance enters a
river of the cross-sectional area $`A`$ all at once, the concentration is as follows.

```math
C(x,t) = \frac{M}{A\,\sqrt{4\pi D\,t}}\;
 \exp\!\left[-\,\frac{(x - u\,t)^2}{4\,D\,t}\right]
```

The centre of the peak advances at the velocity $`u`$ (advection), and its width grows as $`\sqrt{2Dt}`$ (dispersion).
The height of the peak is inversely proportional to the width, so **after four times the distance the peak is half as
high**. If 1 kg enters the example river all at once, the cross-sectional area of 60 m² and $`D`$ = 60 m²/s give 6.1
μg/L at 10 km downstream and 3.0 μg/L at 40 km. When a substance spreads in the two horizontal directions of a lake,
the peak falls faster, to a quarter in four times the time.

### A substance that keeps entering

When a substance keeps entering for a long time, the peak reaches the "load ÷ discharge" of section 1 and does not
rise above it. How long does it have to last to count as "long"? That is decided by the ratio of the duration of the
inflow $`T`$ to the spread in time $`\sigma_t`$ with which the concentration peak passes one place.

```math
\sigma_t = \frac{\sigma}{u} = \sqrt{\frac{2\,D\,x}{u^3}}
```

| $`T/\sigma_t`$ | 0.5 | 1 | 2 | 3 | 4 | 6 |
|---|---|---|---|---|---|---|
| height of the peak ÷ concentration of an inflow without end | 0.20 | 0.38 | 0.68 | 0.87 | 0.95 | 1.00 |

*A constant concentration of the duration $`T`$, smoothed with a normal distribution of the standard deviation
$`\sigma_t`$ (approximation).*

At 10 km downstream in the example river, $`\sigma_t`$ is about 18 minutes. The peak of a release of 10 minutes falls
to 0.22 times; that of 1 hour falls to 0.90 times, and that of 2 hours does not fall. **If the inflow lasts longer
than 4 times $`\sigma_t`$, the height of the peak changes by only about 5 % even when dispersion is ignored.**
Dispersion decides the result for short inflows, such as accidents and injections.

### A substance that decays

For a substance that decreases in proportion to its concentration ($`S = -kC`$), as by decomposition, die-off or
radioactive decay, everything is multiplied by $`e^{-kt}`$. This hardly depends on how the substance spreads and is
set by the time it takes to arrive, so a good estimate of the velocity is what matters.

### What you want to know, and the estimate by hand

Work out the order of magnitude by hand before starting a detailed computation. It also helps you to notice mistakes
in the results of the computation.

| What you want to know | Mainly set by | Formula of the estimate | At 10 km downstream in the example river |
|---|---|---|---|
| time of arrival | the velocity | $`x/u`$ | 2.8 hours |
| fully mixed concentration of a substance that keeps entering | the load and the discharge | load ÷ discharge | 2.5 mg/L for 150 g/s |
| distance at which the difference between the two banks disappears | the mixing across the river | $`0.4\,u W^2/\varepsilon_t`$ | 3.8 km, so it has already disappeared |
| height of the peak of a substance that entered all at once | the dispersion along the flow | $`M/(A\sqrt{4\pi D x/u})`$ | 6.1 μg/L for 1 kg |
| time that the peak takes to pass | the dispersion along the flow, dead water along the banks | $`4\sigma_t`$ | about 1.2 hours |
| remaining fraction of a substance that decays | the time it takes to arrive | $`e^{-kx/u}`$ | 0.89 for $`k`$ = 1 /day |

<a id="numerics"></a>

## 8. What is difficult on a computer

On a computer, the river or the lake is divided into a grid, and the concentration of every cell is updated in short
time steps. The advection-dispersion equation looks far simpler than the equation of motion of the water, but solving
it correctly involves the following difficulties.

**1. Carrying alone smears the concentration (numerical diffusion).** The simplest way to compute advection is
**first-order upwind**: the water that crosses the boundary between two cells is taken to have the concentration of
the cell on the upstream side. It is stable and produces no negative concentrations. But the concentration is taken to
be the same everywhere within a cell, so a little substance that has just entered from upstream is thinned out over
the whole cell within that one step. As this is repeated, the peak becomes lower although there is no diffusion. This
apparent diffusion is called **numerical diffusion**. In a flow along one direction, its size is as
follows.[^warming74]

```math
D_{num} = \frac{u\,\Delta x}{2}\,(1 - C_n),
\qquad
C_n = \frac{u\,\Delta t}{\Delta x}
```

$`\Delta x`$ is the grid spacing, $`\Delta t`$ the time step and $`C_n`$ the Courant number. A velocity of 1 m/s, cells
of 50 m and a Courant number of 0.2 give 20 m²/s.

**2. Higher accuracy brings ripples and negative concentrations.** If the concentrations on both the upstream side and
the downstream side are used to reach second-order accuracy, the numerical diffusion disappears. Instead, the result
oscillates where the concentration changes abruptly: it exceeds the initial maximum, and negative concentrations
appear. This is not for lack of ingenuity. It has been proved that a scheme that adds up the concentrations of the
cells with fixed weights (a linear scheme) cannot be free of such oscillations and at the same time more than
first-order accurate (**Godunov's theorem**).[^godunov59]

![The same problem solved with three schemes](../../figs/advdisp_numerics_en.svg)

*Trial calculation (fig_advection_dispersion.py). The second-order scheme without a limiter is the Lax–Wendroff
scheme.[^lax60]*

The way out is to give up the "fixed weights". A mechanism called the **limiter** looks at how the concentration
changes and makes the scheme second-order where it is smooth, and close to first-order upwind where it is steep and at
the top of a peak.[^vanleer79][^sweby84] The right panel of the figure shows the result: no ripples and no negative
concentrations, and the height of the peak is kept. Even so, a narrow peak of only a few cells becomes lower. The
table shows the same trial calculation with only the length of the peak changed.

| Length of the peak | First-order upwind | Second order, no limiter | Second order with limiter |
|---|---|---|---|
| 2 cells | 0.06 | 0.23 | 0.28 |
| 4 cells | 0.13 | 0.45 | 0.55 |
| 6 cells | 0.19 | 0.65 | 0.80 |
| 10 cells | 0.31 | 0.96 | 0.99 |
| 20 cells | 0.57 | 1.24 | 1.00 |

*Maximum concentration after travelling 200 cells. The initial concentration is 1, and the correct answer is 1 in
every case.*

**3. A flow oblique to the grid also smears sideways.** When the flow does not follow an axis of the grid, the
numerical diffusion of first-order upwind also acts across the flow. On a square grid its size is
$`\tfrac{1}{2}\,u\,\Delta x\,\sin\theta\cos\theta\,(\sin\theta + \cos\theta)`$, which is $`0.35\,u\,\Delta x`$ when
the angle to the axis $`\theta`$ is 45° (derived with the same analysis of the error as in 1 and checked with a trial
calculation). When the example river is solved with cells of 5 m, it is 1.8 m²/s where the angle is 45°. That is 18
times the actual mixing across the river, 0.096 m²/s; if the river ran at 45° all the way, the distance of mixing over
the full width would shrink from 3.8 km to about 200 m. **The mixing across a river is weak, so it is easily buried in
the numerical diffusion.**

**4. A mixing whose strength depends on the direction easily produces negative concentrations.** Suppose that the
tensor of section 6 is computed from the differences of the concentration to the neighbouring cells. On a square grid,
a sum of the differences to the 8 surrounding cells with positive weights can represent it for every direction of the
flow only when $`D_L/D_T`$ is about 5.8 or less.[^weickert98] In rivers the ratio is 10 to 40, so a naive computation
can move the substance from low to high concentration and create negative concentrations. This, too, is prevented by
limiting the flux.[^sharma07]

**5. Diffusion restricts the time step.** In a computation that obtains the values of the next time directly from the
present ones (an explicit method), $`D\,\Delta t/\Delta x^2`$ is kept below 1/2 in one dimension, and below 1/4 on a
square grid that mixes with the 4 neighbours on the left, on the right, above and below. When the grid spacing is halved,
the time step has to be a quarter.

**6. If the accounts of the water and the substance do not match, differences of concentration appear out of
nothing.** If the computation of the depth and the computation of the substance differ even slightly in the amount of
water that crosses the boundaries of the cells, the "uniform concentration stays uniform" of section 2 breaks down. A
consistent discretization of the two is a necessary condition for keeping a uniform concentration.[^gross02] When the
results of a flow computation are stored and a separate computation carries only the substance, one has to check that
this condition is met.

**7. In shallow water the division becomes unsafe.** The concentration is "the amount of substance ÷ the amount of
water". In the thin water at the waterline the denominator approaches 0, and a slight error turns into a large
concentration. In a cell that has lost its water, the concentration is not defined.

### Before choosing the coefficients, compare them with the numerical diffusion

Whatever model you use, there is one thing to check before choosing the mixing coefficients in detail: **is the mixing
you want to put in larger than the numerical diffusion of the grid?** If it is smaller, changing the coefficient does
not change the result, while changing the grid spacing does. For first-order upwind, the ratio of the two is as follows.

```math
\frac{D_{num}}{D} = \frac{1}{2}\,\frac{u\,\Delta x}{D}\,(1 - C_n)
```

$`u\,\Delta x/D`$ is the Péclet number of section 5 with the grid spacing as the distance, and is called the **grid
Péclet number**. If it is far above 2 in a first-order upwind computation, it is the grid, not the river, that decides
how the concentration spreads.

<a id="encflow"></a>

## 9. ENCflow carries the substance with the same flows as the water

ENCflow solves the depth-averaged concentration in two dimensions in plan. It takes the velocity and the depth from
the computation of the shallow water equations ([primer on the shallow water equations](shallow_water.md)) and
advances the water and the substance one step at a time, on the same grid and with the same time step.

```math
\frac{\partial (hC)}{\partial t} + \nabla\cdot(h\mathbf{u}\,C)
 = \nabla\cdot\left[\,h\left(D\,\mathbf{I} + \mathbf{D}_d\right)\nabla C\,\right]
 + (\text{exchange and reactions})
```

There are two terms for the spreading, to be chosen as needed.

- **Constant mixing** $`D`$: the same size over the whole domain and the same strength in every direction. It is for
  lakes and the sea, where wind and large eddies do the mixing.
- **River dispersion** $`\mathbf{D}_d`$: the strengths along the flow and across it are given as multiples of depth ×
  shear velocity (the tensor of section 6). The shear velocity is obtained from the depth, the velocity and the
  roughness during the computation, so the strength follows the flow when the discharge changes.

The river dispersion is the following tensor. $`\alpha_L`$ (along the flow) and $`\alpha_T`$ (across it) are the
multiples given in the settings.

```math
\mathbf{D}_d = h\,u_*\left[\alpha_T\,\mathbf{I} + (\alpha_L - \alpha_T)\,\mathbf{e}\,\mathbf{e}^{T}\right]
```

**Neither the constant mixing nor the river dispersion is computed unless it is given.** The spreading then consists
only of the part due to the velocity differences solved by the computation and the numerical diffusion of the grid.

### Symbols, settings and output

| Symbol on this page | Setting or output of ENCflow | Note |
|---|---|---|
| $`C`$ | field output `C0001`... (mg/L) | 0 in dry cells (depth at or below the threshold depth) |
| $`hC`$ | the quantity that the computation carries (g/m²) | its total is `mass_surface_g` of the ledger `result/wq.csv` |
| $`h`$, $`\mathbf{u}`$ | depth and velocity of the shallow water computation (H, u, v) | in cells with a cross-section shape, $`h`$ is the rectangular-equivalent depth |
| $`D`$ | `wq_diff` (m²/s) | 0 if omitted |
| $`\alpha_L = D_L/(h\,u_*)`$ | `wq_disp_l` | along the flow; same as `wq_disp_t` if omitted |
| $`\alpha_T = D_T/(h\,u_*)`$ | `wq_disp_t` | across the flow; 0 if omitted |
| $`u_*`$ | (not set) | obtained from the depth, the velocity and the roughness with the Manning formula |
| $`S`$, losses | `wq_k20`, `wq_thalf` (decay), `wq_vs` (settling) | [Substance properties](wq.md#substance-properties) |
| $`S`$, additions | point sources, area sources, rain, segment inflows and others | [How loads are given](wq.md#how-loads-are-given-superposable) |
| scheme of the advection | `f_scalar_scheme` (`&list_enc`) | 1: first-order upwind, 3 (default): second order with a limiter |
| sharing of the discharge that carries the substance | `f_scalar_flux` (`&list_enc`) | default: rearranged onto the links along the flow (1), which reduces the smearing sideways, 0: the discharge of the water computation |

### How the difficulties are dealt with

| Difficulty of section 8 | What ENCflow does | Explanation |
|---|---|---|
| 1 and 2, numerical diffusion and ripples | second order with a limiter (MUSCL on each link; the limiter is van Leer's). It falls back to first-order upwind at the top of a peak, next to dry cells and at the faces of segment inflows | [Advection schemes](advection.md#7-advection-scheme-of-the-scalar-transport-f_scalar_scheme) §7 |
| 3, oblique flow | carries the substance along links in 8 directions, the four sides and the four diagonals, and sets the face concentration along each of them. The discharge that carries the substance is rearranged onto the links along the flow, so the numerical diffusion across the flow is 0 for flow along an axis and at 45° ([test/tracer](../../../test/tracer/en/README.md), [test/scalarflux](../../../test/scalarflux/en/README.md)); between these directions part of it remains | [Numerical diffusion by diagonal-edge fluxes](diagonal_diffusion.md#scalar-mechanism), [Rearranging the carrying discharge](diagonal_diffusion.md#scalar-flux) |
| 4, mixing whose strength depends on the direction | represents it with weights on the 8 links and, where a negative weight is needed, limits the flux with the neighbouring differences of the concentration. No negative concentrations arise, but in places the spreading across the flow becomes larger than the given value | [Water-quality models](wq_models.md#72-what-encflow-computes) §7.2 |
| 5, restriction of the time step | uses the same time step as the water. If `wq_diff` exceeds the stability limit, the run stops at initialization. In cells where the dispersion exceeds the limit, it is reduced to the limit with a warning | same as above |
| 6, accounts of the water and the substance | multiplies the flow on the same links that update the depth by the face concentration. A uniform concentration stays uniform, and the mass is conserved to rounding | [Advection schemes](advection.md#7-advection-scheme-of-the-scalar-transport-f_scalar_scheme) §7 |
| 7, shallow water | carries not the concentration but the amount of substance in the water column. The amount remains in a cell that has become dry | [water quality chapter](wq.md#fields) |

### Order within one step

![In ENCflow the links that carry the water also carry the substance](../../figs/advdisp_enc_en.svg)

1. **Solve the water.** The flows on the links and the new depth are obtained.
2. **Move the substance.** The flows that updated the depth in 1 are used as they are, multiplied by the face
   concentrations, to move the substance to the neighbouring cells. The fluxes of the mixing and the dispersion are
   added here as well.
3. **Exchange with the ground.** The substance goes along with the water that infiltrates and the water that seeps out
   (when a groundwater model is used). The substance brought by rain is also added here.
4. **Add and remove.** The loads of the point and area sources are added, and the decay and the settling are
   subtracted.
5. **Obtain the concentration.** The amount of substance is divided by the depth.

Step 2 is the heart of the computation. Written side by side for one cell, the update of the water and the update of
the substance are as follows.

```math
h^{\mathrm{new}} = h^{\mathrm{old}} - \frac{\Delta t}{\Delta x\,\Delta y}\sum_{k=1}^{8} Q_k,
\qquad
(hC)^{\mathrm{new}} = (hC)^{\mathrm{old}} - \frac{\Delta t}{\Delta x\,\Delta y}\sum_{k=1}^{8}\left(Q_k\,C_k + J_k\right)
```

$`Q_k`$ is the amount of water that leaves through link $`k`$ (m³/s; negative when it enters), $`C_k`$ the
concentration at the face of that link (panel (b) of the figure), and $`J_k`$ the amount of substance that leaves by
mixing and dispersion (g/s). $`\Delta x\,\Delta y`$ is the area of the cell (in cells with buildings and in cells
wider than the river, the division is by the area that the water can occupy). Because the two equations **use the same
$`Q_k`$**, two things hold.

- **A uniform concentration stays uniform.** If the concentration is $`C_0`$ everywhere, then $`C_k = C_0`$ and
  $`J_k = 0`$, and the equation on the right is $`C_0`$ times the one on the left. The pairing with the continuity
  equation seen in section 2 is kept in the computation, and the mismatch of difficulty 6 of section 8 does not occur.
- **The total amount of substance does not change.** The neighbouring cell counts the same $`Q_k\,C_k + J_k`$ with the
  opposite sign. What leaves one cell enters the next one as it is.

### Choosing the settings

| Situation | Setting of the mixing | Reason |
|---|---|---|
| a substance that enters for a short time, in a river divided into many cells across its width | `wq_disp_l = 5.93` and `wq_disp_t` (0.15 to 0.24 in straight channels, 0.6 in gently curving rivers) | the height of the peak is set by the dispersion along the flow, and the difference between the banks by the mixing across it (sections 5 to 7) |
| a substance that keeps entering for a long time, in the same river | `wq_disp_t` alone is enough | the peak of a long inflow is not lowered by the dispersion along the flow (section 7) |
| a river represented by one cell across its width (catchment computations and the like) | 40 to 800 for `wq_disp_l`; leave out `wq_disp_t` | it is the same as a one-dimensional computation (section 6). Estimate the value with the empirical formula of section 4, run 2 or 3 values and show the range of the results |
| lakes and bays | `wq_diff` of 0.6 for a patch of 1 km, 8 for 10 km and 100 m²/s for 100 km | the mixing is set by wind and large eddies and cannot be expressed with the shear velocity (section 3) |
| computations that look only at the time of arrival, or at loads that last long and come from the whole catchment | none | the time of arrival and the fully mixed concentration are not set by the mixing (sections 1 and 5) |

To compute a substance that entered the example river for a short time in an accident, write the following two lines
in the file given by `fn_wq`.

```
&list_wq
  wq_disp_l = 5.93    ! dispersion along the flow (multiple of depth x shear velocity)
  wq_disp_t = 0.6     ! mixing across the flow (same; gently curving river)
/
```

The grid spacing is decided by the following two points.

- **When the mixing across the river matters**: in a river that follows neither an axis of the grid nor 45°, a numerical
  diffusion across the flow of about 0.01 to 0.02 times velocity × grid spacing remains. It equals the mixing of a gently
  curving river when the grid spacing is about $`100\,n`$ times the depth ($`n`$ is the Manning roughness coefficient;
  [Water-quality models](wq_models.md#73-how-to-use-it) §7.3). In the example river ($`n`$ = 0.029) this is about 6 m.
  The river would then be only 5 cells wide, however, and the difference between the velocities at the banks and in the
  middle would become too small. Also divide the width into 10 cells or more (our own guide). In the example river this
  gives 3 m.
- **When the height of the peak of a short inflow matters**: make the duration of the inflow × the velocity at least
  10 cells (our own guide, chosen from the table of section 8). A substance that enters the example river for 10
  minutes is 600 m long, so use cells finer than 60 m.

When both matter, use the finer of the two. Then, with the dispersion turned on, compare with a run of half the grid
spacing to check the result. Without the dispersion, the height of the peak does not come closer to the measurement when
the grid is refined ([Water-quality models](wq_models.md#73-how-to-use-it) §7.3).

### Seeing it in examples

![Example of a spill into a river. Concentration fields 20 to 120 minutes after the start of the spill](../../../examples/spill_intake/en/figs/maps.webp)

*Concentration of a substance that entered a meandering river (64 m wide, 3 m deep) from the right bank
([examples/spill_intake](../../../examples/spill_intake/en/README.md)). This is stage 2 of section 5: the substance
forms a plume along the right bank and is not mixed over the full width even 2 km downstream.*

| Example | When something is changed | What it shows |
|---|---|---|
| Time of arrival 2 km downstream of a spill into a river ([examples/spill_intake](../../../examples/spill_intake/en/README.md#sensitivity)) | **A case with no difference.** When the coefficient of the mixing across the river is raised from 0.3 to 1.0, the mean time of arrival of the substance is 68 and 66 minutes | the time of arrival is set by the advection |
| Concentrations at the two banks of the same river (same example) | **A case with a difference.** The same change makes the concentration at the far bank 9.3 times as high and lowers that at the bank of the spill to 0.51 times | how much reaches the far bank is set by the mixing across the river alone |
| Tracer released for 1 minute into a canal ([examples/canal_tracer](../../../examples/canal_tracer/en/README.md#computations-with-other-dispersion-and-transport)) | **A case with a difference.** Without the dispersion, the peaks at 0.9 to 2.7 km are 1.52–2.25 times the measured ones on every grid. With it they lie at 0.96–1.11 times | the peak of a short inflow is set by the dispersion along the flow. Refining the grid does not make up for leaving it out |
| Release lasting 30 minutes in the same canal (trial calculation in [Water-quality models](wq_models.md#71-how-a-substance-spreads-in-rivers-and-lakes) §7.1) | **A case with no difference.** Leaving out the dispersion does not change the peak (1.00 times) | when the inflow is long, dispersion does not affect the height of the peak |
| Dye in a large, gently curving river ([examples/missouri_dye](../../../examples/missouri_dye/en/README.md)) | **A case with a difference.** With $`0.15\,h\,u_*`$, the guide value for straight channels, as the mixing across the river, the width of the plume is only 0.47 times the measured one. With $`0.6\,h\,u_*`$, the guide value for gently curving rivers, it is 0.89 times | choose the coefficient by the shape of the river. The guide value of 0.6 is itself based partly on this test, however, so this is not an independent prediction |
| Shrinking salt lake ([examples/terminal_lake](../../../examples/terminal_lake/en/README.md)) | **A case with a difference.** Without the mixing, 97 % of the salt is left behind on the lake bed that has become land in year 8. With it, 1 % | in a lake with weak flow, the horizontal mixing plays the leading part |
| Scheme of the advection ([test/tracer](../../../test/tracer/en/README.md)) | **A case with a difference.** With first-order upwind, the width of the plume 3 km downstream (standard deviation) grows from 38 m to 128 m | even without any physical mixing, the scheme alone changes the spreading |

![Tracer experiment in a canal. Concentration over time and peaks for each grid, without and with the dispersion](../../../examples/canal_tracer/en/figs/disp.svg)

*Measurements (circles) and computations of the tracer experiment in the canal. The upper row shows the concentration
over time, and the lower row the peaks for each grid spacing as ratios to the measured ones. The computation does not
match the measurements exactly even with the dispersion; at 5.5 km the ratio is 1.26. The reasons are given in the
README of the example.*

### Limits that remain with the dispersion

- **The substance is always taken to be fully mixed over the depth.** The first 100 depths or so from the point of
  entry (stage 1 of section 5) cannot be represented.
- **The numerical diffusion does not disappear.** The numerical diffusion along the flow remains (in flow near 45° the
  rearrangement that reduces the smearing sideways increases it). Part of the smearing sideways also remains in flow that
  follows neither an axis of the grid nor 45°, at the water's edge and around structures
  ([Rearranging the carrying discharge](diagonal_diffusion.md#scalar-flux)). It is large where a river one cell wide bends
  on the grid: in one case the peak 10 km downstream fell to 0.82 times the analytical solution
  ([test/wqdisp](../../../test/wqdisp/en/README.md)).
- **The guide values have a range, and there is one set of values for the whole domain.** The 0.6 for gently curving
  rivers has a range of ±50 %, and the concentration at the far bank changes strongly within it. Compute both ends of
  the range and show the range of the results. A river represented by one cell across its width and its floodplain
  cannot be given different values.
- **The comparisons with measurements are two: a straight canal and a large, gently curving river.** Rivers with sharp
  bends have not been compared yet.
- **The settings of this section act only on the water quality of surface water.** For suspended sediment, the same
  form of dispersion is given with settings of its own
  ([`susp_disp_l`, `susp_disp_t`](sediment.md#dispersion-of-suspended-sediment-susp_disp_l-susp_disp_t)). The salt water
  layer and driftwood have neither the dispersion nor the mixing. A substance underground only moves with the
  groundwater; the dispersion in groundwater that appears in the table of section 5 is not included.
- **One run handles one substance.** Reactions among several substances are not computed.

<a id="limits"></a>

## 10. Limits of the advection-dispersion equation itself

However the scheme and the coefficients are chosen, phenomena outside the premises of the advection-dispersion
equation cannot be represented. The premises of section 1, and the fact that an average has been taken, lead to the
following limits.

- **Water separated into layers.** Salt water and fresh water, or cold water and warm water, differ in weight and
  separate into layers (stratification). The difference in concentration drives a flow, and the vertical mixing
  becomes weaker. A depth-averaged concentration cannot represent this. One way is to solve two layers, an upper and a
  lower one, as for the salt wedge of an estuary ([Fresh and salt water layers](salt.md)).
- **Close to the point of entry.** Where waste water jets out with force, and within the first 100 depths or so after
  the entry, the phenomenon is three-dimensional.
- **Long tails.** A substance that has entered the dead water of pools or the pores of a gravel bed comes out again
  little by little. The concentration therefore falls more slowly than the equation of dispersion says. In a test in a
  small mountain stream, the standard advection and dispersion alone could not explain the measurements, and a model
  with an exchange with the dead water was used.[^bencala83] If the shapes of the pools and embayments are represented
  on the grid, their part of the tail appears in the computation through the velocity distribution.
- **Momentary concentrations.** The concentration in this equation is an average in which the fluctuations due to
  eddies have been smoothed out. The concentration at one moment and one point can be higher or lower.
- **Substances that do not move like the water.** Particles that settle, oil that floats, gases that escape from the
  surface and organisms that grow do not move together with the water. Some of this can be added as a gain or a loss,
  as with settling and decay, but the motion of oil drifting on the surface cannot be represented by this equation.
- **Uncertainty of the coefficients.** Only about 30 % of the estimates of the empirical formula for the
  one-dimensional dispersion coefficient were within half to twice the measured values ([section 4](#dispersion)).
  When you use the results, show the range of the coefficients as a range of the results.

<a id="summary"></a>

## 11. Summary

- A substance is carried by **advection** and spreads by **diffusion** and **dispersion**. The cause of diffusion is
  the random motion of eddies and molecules. The cause of dispersion is the velocity differences within the
  cross-section.
- The width of the spreading is $`\sqrt{2Dt}`$. The time and the distance of mixing and the height of the
  concentration peak can be estimated by hand from this formula.
- **When it arrives** is set by the advection, **the difference between the banks** by the mixing across the river,
  and **the height of the peak of a short inflow** by the dispersion along the flow. For a substance that keeps
  entering, the fully mixed concentration is load ÷ discharge.
- The values of the coefficients depend on what the computation solves and what it averages. The coefficient of a
  one-dimensional computation must not be put into a two-dimensional one.
- On a computer, the **numerical diffusion** hides the actual mixing. Compare with the numerical diffusion of the grid
  before choosing the coefficients.
- ENCflow carries the substance with the same flows as the water, and computes the mixing and the dispersion only when
  they are given.

[Back to the names and meaning of the terms](#terms) · [The water quality chapter](wq.md) · [Water-quality models](wq_models.md) · [Example spill_intake](../../../examples/spill_intake/en/README.md) · [Example canal_tracer](../../../examples/canal_tracer/en/README.md)

---

<a id="words"></a>

## Addendum: similar words sorted out -- the several meanings of "dispersion" and "diffusion"

In the field of water, "dispersion" and "diffusion" refer to different things depending on the context.

### A.1 "Dispersion"

| Term | Field | Meaning |
|---|---|---|
| dispersion of a substance (shear dispersion) | transport of substances | velocity differences and mixing stretch a substance. The "dispersion" of this page |
| dispersion of waves | waves | waves travel at different speeds depending on their wavelength, and the shape of the wave falls apart ([primer on the shallow water equations](shallow_water.md#hydrostatic), section 10) |
| variance | statistics | the size of the scatter; the square of the standard deviation $`\sigma`$. Japanese uses the same word for "variance" and "dispersion" |
| numerical dispersion | computation | the ripples that the error of a scheme makes before and after an abrupt change of the concentration or the water surface (difficulty 2 of section 8) |

The first and the third appear side by side in the same discussion. The formula of section 3 can also be written as
"for a substance with the diffusion coefficient $`D`$, the variance of the distribution grows by $`2Dt`$".

### A.2 "Diffusion"

| Term | What spreads | Cause |
|---|---|---|
| molecular diffusion | a substance | the motion of molecules |
| turbulent diffusion, eddy diffusion | a substance | eddies |
| numerical diffusion | the quantities in the computation (concentration, velocity, depth) | the error of the scheme |
| diffusion of momentum (eddy viscosity) | the velocity | eddies. The diffusion term of the shallow water equations ([The diffusion term of the momentum equation](diffusion.md)) |
| diffusion wave | a flood wave (the depth) | the slope of the water surface. It has nothing to do with the spreading of a substance ([primer on the shallow water equations](shallow_water.md#wave-models), section 6) |

### A.3 Names of the equation and of the coefficients

| Name | Content |
|---|---|
| advection–dispersion equation (ADE) | the equation of section 2. Often used in fields where dispersion is the main spreading, such as rivers and groundwater |
| advection–diffusion equation | an equation of the same form |
| convection–diffusion equation | an equation of the same form. Also used for the transfer of heat |
| diffusion coefficient, eddy diffusivity | the $`D`$ of molecular diffusion and turbulent diffusion |
| dispersion coefficient | the $`D`$ of the spreading due to velocity differences |
| mixing coefficient | a $`D`$ that does not distinguish the causes. Across a river, turbulent diffusion and the part due to the sideways flow are often put together under this name |

### A.4 Notation in the ENCflow documents

| Name on this page | ENCflow documents and settings |
|---|---|
| constant mixing | horizontal mixing (`wq_diff`) |
| dispersion along the flow | river dispersion (`wq_disp_l`) |
| mixing across the river | mixing across the flow, transverse mixing (`wq_disp_t`); the part of the river dispersion that acts across the flow |
| height of the peak | peak concentration |

`f_diffusion_term` is the setting of the diffusion of momentum. It acts on the spreading of a substance only through
the velocity distribution.

## References

[^fick1855]: Fick, A. (1855): Ueber Diffusion. *Annalen der Physik*, 170(1), 59–86. doi:10.1002/andp.18551700105. (the law of diffusion; only the bibliographic data were confirmed, the text was not checked)
[^haynes12]: Haynes, W. M. (ed.) (2012): *CRC Handbook of Chemistry and Physics*, 93rd ed. CRC Press. (diffusion coefficients in dilute aqueous solution at 25 °C: 1.334 × 10⁻⁹ m²/s for the sodium ion and 2.032 × 10⁻⁹ m²/s for the chloride ion; the value for salt is their harmonic mean, 1.6 × 10⁻⁹ m²/s. The original was not checked; the values are as quoted in the course material of the Pennsylvania State University <https://courses.ems.psu.edu/ce574/book/export/html/817>)
[^fischer79]: Fischer, H. B., List, E. J., Koh, R. C. Y., Imberger, J. and Brooks, N. H. (1979): *Mixing in Inland and Coastal Waters*. Academic Press. (mixing coefficients over the depth and across the river, the distance to complete mixing, the empirical formula for the dispersion coefficient along the flow. The book itself was not checked. The coefficients and the empirical formula were confirmed from citations in later literature and in the university lecture notes <https://cushman.host.dartmouth.edu/courses/engs43/Rivers.pdf>, and the distance with the exact solution for diffusion between two reflecting banks)
[^fischer67]: Fischer, H. B. (1967): Transverse mixing in a sand-bed channel. *U.S. Geological Survey Professional Paper*, 575-D, D267–D272. <https://pubs.usgs.gov/pp/0575d/report.pdf> (measurements in a canal about 0.6 m deep and 18 m wide)
[^lau81]: Lau, Y. L. (1981): Dispersion coefficient for natural streams. *National Water Research Institute, Environment Canada* (manuscript). <https://publications.gc.ca/collections/collection_2021/eccc/en36-539/En36-539-89-1981-eng.pdf> (mixing coefficients across rivers; the 3.3 of the severe bend is the value of Sayre and Yeh 1973 for the Missouri River, quoted there)
[^okubo71]: Okubo, A. (1971): Oceanic diffusion diagrams. *Deep-Sea Res.*, 18, 789–802. (empirical law between the size of the patch $`\ell`$ and the apparent diffusivity, $`0.0103\,\ell^{1.15}`$; cm²/s, $`\ell`$ in cm. The original was not checked. The exponent 1.15 was confirmed from the citation in Choi et al. (2015) *Limnol. Oceanogr.*, 60, 2222–2235, doi:10.1002/lno.10163; the coefficient 0.0103 has not been confirmed from a citation yet)
[^taylor53]: Taylor, G. I. (1953): Dispersion of soluble matter in solvent flowing slowly through a tube. *Proceedings of the Royal Society of London, Series A*, 219(1137), 186–203. doi:10.1098/rspa.1953.0139. (dispersion by shear; from the abstract)
[^taylor54]: Taylor, G. I. (1954): The dispersion of matter in turbulent flow through a pipe. *Proceedings of the Royal Society of London, Series A*, 223(1155), 446–468. doi:10.1098/rspa.1954.0130. (extension to turbulent flow; from the abstract)
[^aris56]: Aris, R. (1956): On the dispersion of a solute in a fluid flowing through a tube. *Proceedings of the Royal Society of London, Series A*, 235(1200), 67–77. doi:10.1098/rspa.1956.0065. (derivation from the growth of the mean and the variance of the distribution; from the abstract)
[^elder59]: Elder, J. W. (1959): The dispersion of marked fluid in turbulent shear flow. *J. Fluid Mech.*, 5, 544–560. (dispersion due to the velocity differences over the depth; from the abstract and the citation in Fischer 1968)
[^fischer68]: Fischer, H. B. (1968): Methods for predicting dispersion coefficients in natural streams, with applications to lower reaches of the Green and Duwamish Rivers, Washington. *U.S. Geological Survey Professional Paper*, 582-A. <https://pubs.usgs.gov/pp/0582a/report.pdf> (citation of Elder's value, and the range of the dispersion coefficients of natural rivers)
[^zhao21]: Zhao, Y., Liu, Z., Zhang, P., Galindo-Torres, S. A. and Li, S. Z. (2021): A data-based comparative review and AI-driven symbolic model for longitudinal dispersion coefficient in natural streams. arXiv:2106.11026. <https://arxiv.org/abs/2106.11026> (empirical formulas compared with 660 sets of measurements; we read the index of agreement as the share of estimates whose ratio to the measurement has a common logarithm within ±0.3)
[^freeze79]: Freeze, R. A. and Cherry, J. A. (1979): *Groundwater*. Prentice-Hall. (dispersion in groundwater expressed as the sum of velocity × dispersivity and molecular diffusion; the original was not checked, from citations in later literature)
[^yotsukura70]: Yotsukura, N., Fischer, H. B. and Sayre, W. W. (1970): Measurement of mixing characteristics of the Missouri River between Sioux City, Iowa, and Plattsmouth, Nebraska. *U.S. Geological Survey Water-Supply Paper*, 1899-G. <https://pubs.usgs.gov/wsp/1899g/report.pdf> (a test in which dye was released at a constant rate and the concentration across the river was measured down to 10 km)
[^chagdali21]: Chagdali, E. M., Goeury, C., Fontaine, J., Secher, M., Erpicum, S., Dewals, B. and El Kadi Abderrezzak, K. (2021): Two and three-dimensional numerical modelling of flow patterns in shallow rectangular reservoirs. *TELEMAC User Conference 2021*. <https://orbi.uliege.be/bitstream/2268/308762/1/24_TUC_2021_EL_MEHDI_CHAGDALI.pdf> (defaults of the Elder option of TELEMAC-2D)
[^mignot23]: Mignot, E., Riviere, N. and Dewals, B. (2023): Formulations and diffusivity coefficients of the 2D depth-averaged advection-diffusion models: a literature review. *Water Resources Research*, 59(12), e2023WR035053. doi:10.1029/2023WR035053. (review of how the mixing and dispersion coefficients of depth-averaged computations are given)
[^warming74]: Warming, R. F. and Hyett, B. J. (1974): The modified equation approach to the stability and accuracy analysis of finite-difference methods. *J. Comput. Phys.*, 14(2), 159–179. doi:10.1016/0021-9991(74)90011-4. (reading the error of a scheme as terms added to the equation being solved; only the bibliographic data were confirmed, the text was not checked. The formula was derived again with the same method and confirmed with a numerical computation)
[^godunov59]: Godunov, S. K. (1959): A difference method for numerical calculation of discontinuous solutions of the equations of hydrodynamics (in Russian). *Matematicheskii Sbornik*, 47(89), 271–306. (linear schemes free of oscillations are at most first-order accurate; the original was not checked, from citations in later literature)
[^lax60]: Lax, P. and Wendroff, B. (1960): Systems of conservation laws. *Communications on Pure and Applied Mathematics*, 13(2), 217–237. doi:10.1002/cpa.3160130205. (second-order scheme; only the bibliographic data were confirmed, the text was not checked)
[^vanleer79]: van Leer, B. (1979): Towards the ultimate conservative difference scheme. V. A second-order sequel to Godunov's method. *J. Comput. Phys.*, 32(1), 101–136. doi:10.1016/0021-9991(79)90145-1. (MUSCL and the limiter; only the bibliographic data were confirmed, the text was not checked)
[^sweby84]: Sweby, P. K. (1984): High resolution schemes using flux limiters for hyperbolic conservation laws. *SIAM Journal on Numerical Analysis*, 21(5), 995–1011. doi:10.1137/0721062. (adding a limited correction to first-order upwind gives a second-order scheme without oscillations; from the abstract)
[^weickert98]: Weickert, J. (1998): *Anisotropic Diffusion in Image Processing*. Teubner, Stuttgart. <https://www.mia.uni-saarland.de/weickert/Papers/book.pdf> (condition for non-negative weights on 3 × 3 cells: a ratio of the coefficients of at most 3 + 2√2)
[^sharma07]: Sharma, P. and Hammett, G. W. (2007): Preserving monotonicity in anisotropic diffusion. *J. Comput. Phys.*, 227(1), 123–142. <https://arxiv.org/abs/0707.2616> (the computation of a diffusion that depends on the direction produces negative values; the remedy by limiting the flux)
[^gross02]: Gross, E. S., Bonaventura, L. and Rosatti, G. (2002): Consistency with continuity in conservative advection schemes for free-surface models. *International Journal for Numerical Methods in Fluids*, 38(4), 307–327. doi:10.1002/fld.222. (a consistent discretization of the free-surface equation and the transport equation is necessary to keep a uniform concentration; from the abstract)
[^bencala83]: Bencala, K. E. and Walters, R. A. (1983): Simulation of solute transport in a mountain pool-and-riffle stream: a transient storage model. *Water Resources Research*, 19(3), 718–724. doi:10.1029/WR019i003p00718. (chloride injection test in a small mountain stream with pools and riffles; from the abstract)
