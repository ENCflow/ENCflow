# Where drifting objects go, explained (why one run cannot tell, and how to answer with probabilities)

> English mirror of docs/users_guide/drift_prediction.md. The Japanese file is the master copy.

[To the chapter on where drifting objects go](drifters.md) | [To the building destruction and debris chapter](bldgdebris.md) | [To the driftwood chapter](driftwood.md) | [Back to the user's guide index](../users_guide.md)

This page is about estimating where ships, containers, cars, logs and debris carried by a tsunami or a flood end up. It explains, from
experiments and computations in the literature, why the destination differs every time even under the same conditions, how to give it as a
probability distribution, how large the spread is, and which conditions decide the result. It then sums up what ENCflow can do and how to use
it. The settings of the function that makes the probability maps are in the [chapter on where drifting objects go](drifters.md). How far
drifting objects lag behind the water is in
[building destruction and debris models explained](bldgdebris_models.md#6-how-fast-debris-is-carried-and-its-lag-behind-the-water) §6, and the
depth at which logs start to move is in [driftwood models explained](driftwood_models.md).

**Key points**

- Even in basin experiments repeated under the same conditions, a drifting object ends up in a different place each time. Even for a single
  object, the answer is not one track but a distribution: "around where, and in what share of the cases" (§1).
- There are three ways to obtain the distribution: many runs, particles with added turbulence, and an equation for the density. As long as the
  objects do not affect each other, the probability for one object and the shares when many are released are the same distribution (§2).
- The part of the lateral spread that comes from the turbulence of the flow grows with the square root of the distance travelled. The part that
  comes from differences that last for each object, such as heading, size and the unevenness of the bed, grows in proportion to the distance.
  The farther the objects are carried, the more the latter dominates (§3).
- The destination is decided mainly by the computed flow, the initial position and heading, the condition for starting to move, and buildings
  and terrain. Many studies report that changing the way turbulence is represented changes the result little. If the computed flow is wrong,
  widening the distribution does not make it right (§4).
- The function for drifting objects in ENCflow (`fn_drifters`) solves the equation for the density with a spread and with grounding, and gives a
  probability map from one computation. The BMI sample, which moves ships and boxes one by one, makes maps of the shares from many trials with
  varied starting points, headings and coefficients. Debris and driftwood are distributions of an amount that moves with the water, without a
  spread (§5).
- In use, first check the flow against measurements or traces, then give a range to each condition you do not know, and set the maps for
  different flows side by side (§6).
- Compared with an experiment with model ships in a bay, the tendency agrees in the shallow case. In the deep case the share of ships that went
  out to sea is far off. Do not read an uncoloured part of a map as "a place where nothing comes" (§5.4, §7).

**Contents**

1. [Why the destination is not one place](#1-why-the-destination-is-not-one-place)
2. [How to obtain the distribution](#2-how-to-obtain-the-distribution)
3. [Size and shape of the spread](#3-size-and-shape-of-the-spread)
4. [What decides the result](#4-what-decides-the-result)
5. [How ENCflow treats it](#5-how-encflow-treats-it)
6. [How to use it](#6-how-to-use-it)
7. [What it cannot do, and limits of accuracy](#7-what-it-cannot-do-and-limits-of-accuracy)
- [Related documents](#related-documents)

## 1. Why the destination is not one place

### 1.1 Experiments repeated under the same conditions

When the same wave or flow is made in a basin or a flume and the same object is put in the same place, the place where the object ends up
still differs every time.

Table 1. Experiments repeated under the same conditions

| Experiment | Repetitions | Finding |
|---|---|---|
| Ship floating in a model harbour (scale 1:100)[^fujii07] | 10 | Almost no scatter as long as the waves do not break. When a broken wave hits the ship, the scatter suddenly becomes large |
| Boxes on land carried by a broken wave[^morita21] | 30 | The direction of travel scatters within about ±4° of straight inland. The distance travelled also differs much from one run to the next |
| Model containers on a floor (scale 1:40) carried by a bore[^stolle19] | 14 or more | The lateral position follows a normal distribution around its mean. The standard deviation grows with the distance travelled |
| Logs in a flume[^goto82] | 100 (2 headings at release × 50) | The lateral positions follow a normal distribution |

The scatter comes from the turbulence of breaking waves, small unevenness and slopes of the bed, and slight differences in the way the object
is placed. None of these can be known in advance as input to a computation. Even if one run gives one track, it is only one of many
possible results.

### 1.2 Kinds of things we do not know

In the field, much more is unknown than in a repeated experiment.

Table 2. Unknowns that change the destination of a drifting object

| Unknown | Example | Computations that examined it |
|---|---|---|
| Initial position and heading | Where and in which direction it was moored. Whether it was on its way to sea to evacuate | [^hashimoto10] [^suga12] [^shigihara16] |
| Properties of the object | Size, mass, draft, coefficients of drag and added mass | [^suga12] [^kihara13] [^sakuraba16] |
| Condition for starting to move | Depth at which it floats, friction with the bed, time at which the moorings break | [^sakuraba16] |
| Turbulence that the grid does not resolve | Eddies, breaking waves | [^goto82] [^fujii07] [^kihara13] [^tomita16] |
| The computed flow itself | Source of the tsunami, size of the flood, terrain, presence of buildings, coarseness of the grid | [^kihara13] [^shigihara16] |

The first four can be included in the distribution by varying the values within one computed flow. The last one is not included unless the
flow is computed again.

### 1.3 Probability, share and density

Let $`p`$ be the probability that one drifting object is in a certain block of the map. If $`N`$ objects are released from the same place, that
block holds $`N p`$ of them on average. The probability of where one object goes and the share (density) when many are released therefore come
from the same computation.

This holds only as long as the objects do not affect each other. When they collide, jam in a narrow place or dam the flow, the distribution
depends on their number. In a flume experiment with logs, the logs moved one by one when they covered less than 10 % of the water surface, and
moved as one mass when they covered more than 33 %[^braudrick97].

## 2. How to obtain the distribution

### 2.1 Three methods

Table 3. Methods to obtain the distribution of the destinations

| Method | How it is computed | Good for | Weak point |
|---|---|---|---|
| Many runs (Monte Carlo method) | Vary the unknown conditions at random, compute the motion of each object hundreds to thousands of times, and count by block | Size, heading, grounding and mooring can be handled for each object. It shows which condition matters | Needs many runs. The turbulence of the flow has to be added separately |
| Particles with added turbulence (random walk) | Add a random motion at every time step to particles that move with the mean flow | Represents the spread by eddies that the grid does not resolve | The strength of the spread (diffusion coefficient) has to be given |
| Equation for the density | Solve the density of the drifting objects on the grid with the same advection and diffusion equation as the concentration of a substance | One computation gives a smooth distribution. The effort does not grow with the number of objects | Size, heading and contact can be handled only as averages. The apparent spread caused by the grid is added |

- **Many runs**: For the large power barge that the 2004 Indian Ocean tsunami carried about 2.4 km inland in Banda Aceh, one study computed
  1,000 runs with the initial position shifted in steps of 0.05 m to the west and 0.10 m to the north, and mapped the share of the runs in which
  the barge passed each block. Even such small shifts made the tracks spread widely once the barge hit buildings[^hashimoto10]. For Kesennuma Bay in the 2011
  tsunami, 6,776 runs with varied initial positions, types of ship, drafts and headings gave the probability that a ship drifts ashore or runs
  aground in each block of 50 m by 50 m[^suga12].
- **Particles with added turbulence**: The spread was compared with experiments on a ship in a model harbour[^fujii07] and on model
  debris[^tomita16]. A turbulent velocity can also be added in the equation of motion of each object[^kihara13]. For search and rescue at sea, a
  computation that predicts the search area up to 60 hours ahead is in operational use. It uses about 500 particles with varied wind, current,
  initial position and drift properties[^breivik08]. Open tools that track particles are also available[^dagestad18].
- **Equation for the density**: For logs in rivers, an advection and diffusion equation has been derived from the probability density of position
  and orientation[^persi21]. For tsunami debris, equations that solve the density and the mean velocity on a grid have been
  proposed[^devuyst21]. Their author shows computed examples only, without a comparison with an experiment. For search at sea, there is a
  computation that plans the path of the search while it advances the probability density of the searched object with an advection and diffusion
  equation[^lanca25].

### 2.2 How many runs are needed

When a share $`p`$ is estimated from $`N`$ runs, the error due to chance (standard error) is

```math
\sqrt{\frac{p\,(1 - p)}{N}}
```

Table 4. Standard error of a share (percentage points; estimates with the formula above)

| Share | 100 runs | 400 runs | 1,000 runs |
|---|---|---|---|
| 50 % | 5.0 | 2.5 | 1.6 |
| 10 % | 3.0 | 1.5 | 0.9 |
| 1 % | 1.0 | 0.5 | 0.3 |

A block with a share of 1 % is reached only once on average in 100 runs. The smaller the share you want to tell apart, and the finer the
blocks, the more runs you need. A study of the probability that a ship in a harbour hits a seawall compared 108, 243, 486 and 1,026 runs, and
the results with 486 and 1,026 runs were almost the same[^kihara13].

## 3. Size and shape of the spread

### 3.1 Shaking that changes every moment, and differences that last

The lateral spread has two causes that grow in different ways (the arrangement of this section and Figure 1 are our own).

- **Shaking that changes every moment**: The turbulence of the flow pushes a drifting object to the right and to the left at random. The pushes
  cancel each other, so the spread grows with the square root of the distance. With the diffusion coefficient $`K`$, the speed of the flow
  $`U`$ and the distance travelled $`X`$, the standard deviation of the spread is $`\sigma = \sqrt{2 K X / U}`$.
- **Differences that last**: Differences in heading, size, mass and the unevenness of the bed belong to each object and hardly change while it
  drifts. It keeps being pushed to the same side, so the spread grows in proportion to the distance. The angle of the spread (fan) measured in
  experiments is of this kind.

![What sets the lateral spread: shaking that changes every moment, and differences that last](../../figs/drift_spread_en.svg)

**Figure 1:** The two causes of the lateral spread. (a) and (b) are simulations in which 12 drifting objects are moved with random numbers. (c) is
an estimate for a flow of 2 m/s and 5 m depth with a Manning roughness of 0.025 (friction velocity $`u_*`$ = 0.12 m/s). Half the angle of the
fan is taken as twice the standard deviation. The sources of $`K`$ and of the angles are in 3.2 and 3.3.

After 1 km in the flow of Figure 1 (c), the spread is 4 m with $`K = 0.03\,u_* h`$ and 35 m with $`2.0\,u_* h`$, which is almost 70 times
larger ($`h`$ is the depth). It is 35 m for a fan of ±4° and 207 m for a fan of ±22.5°. Shaking matters at short distances, and lasting
differences at long ones.

The same is reported for search and rescue at sea. The spread by the random variations added to the wind and the current was negligible compared
with the spread by the different drift properties of the objects, because the drift properties stay the same for one particle[^breivik08].

### 3.2 Strength of the shaking (diffusion coefficient)

Table 5. Diffusion coefficient $`K`$ of drifting objects, divided by friction velocity × depth

| Object | Value | Source |
|---|---|---|
| Logs (flume experiment, lateral) | 0.032 | Goto et al. (1982), value cited from [^fujii07] |
| Logs (flume experiment, lateral) | 0.208 | Nakagawa et al. (1993), value cited from [^fujii07] |
| Model ship floating in a harbour, before the waves break | 0.001–0.01 | [^fujii07] |
| Model ship floating in a harbour, after the waves broke | 0.1–2.0 | [^fujii07] |
| Value used in a two-dimensional computation of model debris | 0.064 | [^tomita16] |

The values range over three orders of magnitude, and even for the same ship they differ by two orders between before and after breaking. For a
dissolved substance that mixes across a straight channel the coefficient is 0.15–0.24
([introduction to advection and dispersion](advection_dispersion.md)); the values for logs are the same or somewhat smaller.

### 3.3 Size of the lasting differences (angle of the fan)

- About ±4° in an experiment in which boxes on land were carried 30 times[^morita21]. The lateral spread was proportional to the distance
  travelled.
- In the 2011 Tohoku tsunami, most of the containers and ships that drifted out of ports ended up within ±22.5° of the direction normal to the
  shore (Naito et al. 2014, cited from a review[^nistor17]). This value also contains the effects of buildings, terrain, the return flow and
  different initial positions. The US design standard ASCE/SEI 7-16 also requires the impact of debris to be considered within an area that
  spreads at 22.5° from the source of the debris[^takabatake21].

### 3.4 Shape of the distribution

- **Where objects drift one by one over a flat area without obstacles, the lateral position is close to a normal
  distribution**[^goto82] [^matsutomi06] [^stolle19].
- **When objects placed side by side are carried away, the distribution can have two peaks**[^morita21] [^stolle19].
- **Behind an obstacle, drifting objects come round to its back**[^morita21].
- **Where the flow divides, the distribution divides as well.** At the entrance of a harbour or where a river branches, one object goes out to
  sea and another goes further in. The mean position is then a place in between where almost nothing comes. Do not sum up such a result by a
  mean and a standard deviation; look at a map or at the shares by area.

## 4. What decides the result

### 4.1 The computed flow is the foundation

- A study that compared four computational models of tsunami debris with the same experiment found that the results differed much between the
  models. It concludes that computing the flow, and above all the front of the tsunami, correctly is important for the motion of the
  debris[^takabatake21].
- In a study that computed a ship in a model harbour 1,000 times with varied turbulence and coefficients, the tendency to move clockwise agreed
  with the experiment, but the position of the centre of the rotation was off, because the centre of the eddy in the computed flow was
  off[^kihara13].
- In computations of 35 ships in Kesennuma Bay, the extent of the grounding changed much with the treatment of the buildings on land. Without
  buildings the ships were carried farther inland than in reality; with all the buildings that stood before the tsunami they could not enter the
  town; and with only the buildings that remained after the tsunami the result was closest to reality[^shigihara16].

However much the initial position and the coefficients are varied within one flow, the error of the flow does not enter the distribution. All the
runs miss in the same direction.

### 4.2 Initial position, heading and the condition for starting to move

- In the 6,776 runs for Kesennuma Bay, the heading of the ship had a large influence on the direction in which it drifted. In one of the three
  areas of the bay, the places with a high probability did not agree with the places where ships actually ran aground. As possible causes, the
  authors name that few ships were moored in that area and that the ships moored there were smaller than those computed[^suga12].
- The range of the places reached changes with whether the ships are still moored at the quay or are on their way out to sea to evacuate.
  Collisions between ships also influence the result strongly[^shigihara16].
- In computations of containers on land, varying the depth at which they start to move gave the widest spread, and varying the drag and
  added-mass coefficients gave a smaller one. With a large bore, the influence of the starting depth remained and the other influences became
  small[^sakuraba16].
- In the experiment with boxes on land, the boxes placed near the shoreline came to rest within a range of about 1.5 m along the flow, and those
  placed farther away within about half of that. The explanation given is that the breaking wave acts strongly near the shoreline[^morita21].

### 4.3 The way turbulence is represented often matters little

- In an experiment with model debris placed side by side, the standard deviation of the final position (along and normal to the shore) was 0.61 m
  and 0.31 m. The computation gave 0.62 m and 0.29 m with added turbulence, and 0.63 m and 0.26 m without it, which is almost the
  same[^tomita16].
- In the computations for search and rescue at sea, a more elaborate probability model of the random variations hardly changed the growth of the
  search area[^breivik08].
- Places with strong turbulence, such as a ship in broken waves, are different. A computation with added diffusion reproduced the tendency of the
  spread in the experiment[^fujii07].
- Instead of writing an equation for each cause of the spread, all of them can be represented together by a stronger diffusion, with a range given
  to its strength. This is reported to predict well the spread in experiments and the probability of the impact speed[^kihara20].

### 4.4 How to judge a predicted distribution

A prediction given as a distribution cannot be judged only by whether one result fell inside the range, because a wide enough range always
contains it. Meteorology, which has long experience with probability forecasts, looks at the following two points[^jwgfvr].

- **How high a probability was given to what actually happened.** The worst miss is an event at a place that was given 0 %.
- **Whether it is better than a simple prediction.** It is compared with a baseline such as choosing at random or always answering with the usual
  distribution.

## 5. How ENCflow treats it

### 5.1 Where drifting objects go, as probabilities (computational core)

The [function for drifting objects](drifters.md) (`fn_drifters`) solves the equation for the density of 2.1 with a spread and with grounding.
Objects with the same starting point and draft form one group. For each group, the density $`N`$ of the part that is drifting (number per 1 m²)
and the part $`S`$ that is at rest where it stopped are computed. With one ship, the number per cell is the probability that the ship is in that
cell (1.3).

```math
\frac{\partial N}{\partial t} + \nabla\cdot(N\boldsymbol{u}) = \nabla\cdot\left(K h\,\nabla\frac{N}{h}\right) - G + R,
\qquad
\frac{\partial S}{\partial t} = G - R,
\qquad
K = \alpha\,u_* h + K_0
```

$`\boldsymbol{u}`$ is the depth-averaged velocity, $`h`$ the depth, $`u_*`$ the friction velocity, $`G`$ the stranding, and $`R`$ the start of the
motion and the refloating. $`\alpha`$ is `df_disp` (default 20) and $`K_0`$ is `df_diff` (default 0).

- **The spread is decided by differences of $`N/h`$.** When eddies exchange equal amounts of water between neighbouring places, the objects are
  carried with the water, so the number per 1 m³ of water, $`N/h`$, decides the net exchange. In a pool without a current, the distribution in the
  end is proportional to the depth. This is the same form as the mixing of a dissolved substance.
- **Objects stop where the water is shallower than the draft.** Everything in a cell whose depth falls below the draft stops there, and drifts
  again when the depth returns to the draft or more. There is no coefficient for how fast they stop (a simplification of ENCflow).
- **Shallow shores and thin overflows are not passed.** Where the higher of the two water levels is less than the draft above the higher of the
  ground and the crest of a levee at the boundary, neither advection nor the spread passes that edge (a simplification of ENCflow). The fall of the
  water depth over the crest of an overflow is not counted, so the depth is taken somewhat larger than the real one.
- **How it is solved**: The objects are carried by the discharge that the water computation used, with the same
  [advection scheme](advection.md) as water quality. The spread is solved explicitly as a diffusion of the same strength in every direction. The sum
  of the numbers does not change, within the rounding error.
- **Unlike many runs, there is no error due to the number of runs (2.2).** Small shares also come out of one computation. In return, the size, the
  heading, the lag behind the water, the friction on the bed and contacts are not included. A small apparent spread caused by the grid is added.

**Basis of the coefficient**: The default $`\alpha = 20`$ is a guide value chosen from the single experiment of 5.4 (a choice of ENCflow). It is one
order of magnitude larger than the values of Table 5 because it also has to stand for the differences that last for each object (3.1) and for the
small errors of the computed flow, not only for the shaking that changes every time. It is an example of the method that stands for all sources of
the spread with a stronger diffusion (4.3). The spread by diffusion, however, grows with the square root of the distance, so its shape differs from
a fan, which grows in proportion to the distance. At a depth of 5 m, it is wider than the fan of ±22.5° closer than about 300 m, and narrower
farther away (an estimate with a roughness coefficient of 0.025 and the fan treated as in Figure 1).

### 5.2 Debris and driftwood (computational core)

Drifting debris and driftwood are carried with the discharge of the water, as a distribution of the volume of wood per unit area
([building destruction and debris](bldgdebris.md), [driftwood](driftwood.md)). This is the simplest form of the equation for the density in 2.1.

- If the amount placed at the starting point is counted as 1, the resulting distribution can be read as the shares of the destinations of objects
  that move with the water.
- The spread by turbulence, the differences between objects, the lag behind the water and the lateral spread are not included. The only mixing
  is the apparent spread caused by the grid.
- They stop where the depth becomes smaller than the draft or the flow becomes slow. They start to move again only if you set it so
  ([driftwood models explained](driftwood_models.md) §1).
- These functions compute the amount produced by destroyed houses and uprooted trees, the capture at structures and the effect on the flow. To know
  only the probability of the destinations, use the function of 5.1.

### 5.3 Ships and boxes (BMI sample)

Ships and rectangular boxes are moved one by one outside the computational core. The sample `bmi/python/drift_ships.py`, which is connected to the core from
Python, does the many runs of 2.1 ([how to use it](../../../bmi/README.en.md#sample-for-drifting-and-moored-ships)).

- With a number after `--trials`, the starting point (within a circle of radius `spread`), the heading (±`turn` degrees), and the drag, added
  mass, wind force and friction coefficient of the bed (by a fraction of ±`vary`) are varied in each trial with uniform random numbers. The flow
  has to be computed only once.
- With `--map`, the share of the trials in which a ship passed over a cell and the share in which it was aground at the end are written as
  distributions on the grid.
- Turbulence that the grid does not resolve is not added. Ships of different trials do not collide, and the effect of the ships on the flow is
  not included.
- Python and the BMI library are needed. The core alone cannot move ships one by one.

### 5.4 Comparison with an experiment

The computation was compared with an experiment in which model ships floating in a bay (scale 1:100) were carried by a tsunami (example
[drifting_ships](../../../examples/drifting_ships/en/README.md)). Figure 2 and Table 6 show the results of the sample of 5.3. The results of the
function of 5.1 are in the last item.

![Share of the trials in which a ship passed, and share of the trials in which a ship was aground at the end](../../../examples/drifting_ships/en/figs/place.webp)

**Figure 2:** Maps of the shares from a computation in which a model fishing boat was put in each of three circles and carried 200 times with
varied starting points, headings and force coefficients.

Table 6. Destinations of the ships in the 200 trials and in the experiment, from the same circles (%; out at sea / in the bay / in the inner
channel)

| Condition | Circle of departure | Computed | Experiment |
|---|---|---|---|
| Deep (ships do not run aground) | A (behind the breakwater) | 1 / 99 / 0 | 23 / 77 / 0 |
| Deep (ships do not run aground) | B (middle of the bay) | 0 / 91 / 9 | 34 / 63 / 3 |
| Deep (ships do not run aground) | C (opposite side) | 0 / 100 / 0 | 93 / 7 / 0 |
| Shallow (ships run aground) | A (behind the breakwater) | 22 / 78 / 0 | 14 / 57 / 29 |
| Shallow (ships run aground) | B (middle of the bay) | 0 / 74 / 26 | 0 / 84 / 16 |
| Shallow (ships run aground) | C (opposite side) | 80 / 10 / 10 | 60 / 20 / 20 |

- **In the shallow case, the tendency of the destinations agrees.** For all three circles, the most frequent destination is the same as in the
  experiment.
- **In the deep case, far too few ships go out to sea.** Of the ships that left circle C, 93 % went out to sea in the experiment, but none of the
  200 trials did so in the computation. The reason lies in the computed flow, not in the equations of the ship. On a coarse grid, the flow along
  the shore towards the sea comes out too weak
  ([comparison in the example](../../../examples/drifting_ships/en/README.md#why-too-few-ships-go-out-to-sea-in-case-1)). This is an example of
  4.1: an error of the flow does not enter the distribution.
- **With the function of 5.1, the deep case does not agree either.** With the default spread, the probability of going out to sea from the three
  circles (A, B, C) is 36, 17 and 48 % in the deep case (23, 34 and 93 % in the experiment) and 29, 3 and 49 % in the shallow case (14, 0 and
  60 % in the experiment). The spread makes an answer of 0 % less likely, but the answer depends strongly on the coefficient: between 2 and 50
  times, C in the deep case changes from 2 to 69 %
  ([section of the example](../../../examples/drifting_ships/en/README.md#probability-maps-with-encflow-alone)). The default coefficient was
  chosen from this experiment, so this is not an independent check.

## 6. How to use it

1. **Check the flow first.** Compare not only water levels and inundation depths but also the direction and size of the velocity, the return flow
   and the position of eddies with measurements, videos and traces. Also run the case with the grid halved, and confirm that the destinations do
   not change. In the deep case of 5.4, the difference from the measured water levels was almost the same for all grids, so it did not reveal the
   difference in the flow.
2. **Choose the method.** The function of 5.1 is enough if you want a map of the destinations and the probability of reaching a place where drifting
   objects would cause trouble. If the heading, mooring lines, contacts, or ships that slide over the bed and ride up onto it decide the destination,
   compute many trials with the sample of 5.3. You can also run both and look at the difference.
3. **Give a range to the conditions you do not know.** Start from Table 7 and narrow it with what you know. With the function of 5.1, set groups
   with different conditions side by side and compute them in one run. With the sample of 5.3, first see the tendency with 100–200 trials, then add
   trials until the standard error (Table 4) of the share you want to know is small enough for your decision.
4. **Set the maps for different flows side by side.** Compute the flow with different tsunami sources, tide levels, sizes of the flood, with
   buildings that remain or are washed away, and with different grid spacings, and make a map for each. Average them into one map only when you can
   say how likely each case is. Even then, a flow that is in none of the cases does not appear in the average.
5. **Sum up by area.** Read the share for places where drifting objects would cause trouble, such as shipping lanes, quays, evacuation routes and
   the surroundings of tanks.
6. **Keep a margin also where the share is small.** Where the tsunami runs up onto land, lay the fan of ±22.5° (3.3) over the map.

Table 7. Guide to the values to vary. — means that the method does not handle the value

| Value | Guide to the range | Setting of 5.1 | Column of `ships.csv` of 5.3 | Basis |
|---|---|---|---|---|
| Initial position | The quay where it was moored, the extent of the anchorage | `df_x`, `df_y`, `df_radius` | `x`, `y`, `spread` | If unknown, divide the area and compute the parts separately |
| Heading | ±180° if unknown. At a quay, two cases: parallel and normal to the shore | — | `angle`, `turn` | The two cases at a quay are from [^suga12] |
| Type of ship | List small and large ships, empty and loaded, as different ships | Groups with different `df_draft` | `length`, `width`, `mass`, `draft` | The draft decides the depth at which it starts to move and grounds |
| Coefficient of the spread | 2, 20 and 50 times the friction velocity × depth | `df_disp` | — | Guide values of 5.1 (a choice of ENCflow) |
| Drag coefficient | Mean 1.5, standard deviation 0.3 (20 % of the mean) | — | `vary` | [^kihara13] |
| Inertia coefficient | Mean 0.75, standard deviation 0.2 (27 % of the mean) | — | `vary` | [^kihara13] |

`vary` is a uniform random number that changes all the coefficients within the same fraction. The range that gives a standard deviation of 20 % of
the mean is ±35 %, and ±46 % gives 27 % (the range divided by $`\sqrt{3}`$ is the standard deviation). The sample obtains the forces on a ship from
formulas that depend on the heading and the depth, so it does not use the mean values of the table themselves.

In computations of debris and driftwood, read the shares of the destinations as a central estimate for objects that move with the water. The
arrival comes out early and the reach far. The lateral spread does not appear, so either add it with the fan
([building destruction and debris models explained](bldgdebris_models.md#6-how-fast-debris-is-carried-and-its-lag-behind-the-water) §6.3) or let a
group with the same draft as the debris drift with the function of 5.1.

## 7. What it cannot do, and limits of accuracy

- **An error of the computed flow does not show in the distribution.** As in the deep case of 5.4, the answer can be 0 % for a place where nine
  out of ten actually go.
- **The coefficient of the spread is a guide value.** The default of 5.1 was chosen from a single experiment at a scale of 1:100. Debris and
  driftwood have no spreading term, and the sample for ships and boxes does not include the shaking by the turbulence of the flow either.
- **Collisions and jams of ships, and ships that dam the flow, are not in the maps of the shares.** Where ships cover more than about one tenth
  of the water surface, the distribution can depend on their number, as in 1.3.
- **The guide values have a wide range.** The diffusion coefficients and the angles of the fan come from models in basins and flumes and from
  surveys of the 2011 tsunami. They change with the terrain, the flow and the kind of object.
- **It has not been compared with where objects went in a real tsunami or flood.** The only comparisons are with basin models at scales of about
  1:20 and 1:100.

## Related documents

- [Where drifting objects go](drifters.md) — settings of the function of 5.1, output, and how to read the results. Its test is
  [test/drifters](../../../test/drifters/en/README.md)
- [Building destruction and debris models explained](bldgdebris_models.md) — equation and guide values of the lag behind the water, comparison with
  the experiment on boxes
- [Driftwood models explained](driftwood_models.md) — conditions for starting and stopping, capture at structures
- [Introduction to advection and dispersion](advection_dispersion.md) — the difference between advection, diffusion and dispersion, diffusion
  coefficients, the apparent spread caused by the grid
- [BMI](../../../bmi/README.en.md#sample-for-drifting-and-moored-ships) — how to use the sample for ships and boxes
- [Use cases](usecases.md) — find chapters and examples from phenomena such as drifting objects, ships and driftwood
- Examples [drifting_ships](../../../examples/drifting_ships/en/README.md) (a group of ships in a bay),
  [tsunami_debris](../../../examples/tsunami_debris/en/README.md) (boxes carried by a tsunami) and
  [moored_ship](../../../examples/moored_ship/en/README.md) (a moored ship)

## References

[^fujii07]: Fujii, N., Fukuyama, T., Inagaki, S., Ikeya, T., Yanagisawa, K. and Ohmori, M. (2007): Experimental study on variability in drifting behavior due to tsunami and its evaluation method. *Proceedings of Coastal Engineering, JSCE*, 54, 241–245 (in Japanese). https://www.jstage.jst.go.jp/article/proce1989/54/0/54_0_241/_article
[^morita21]: Morita, R., Watanabe, M. and Arikawa, T. (2021): Study on uncertainty of tsunami debris motion by initial arrangement uncertainty in drift motion. *Journal of JSCE, Ser. B2 (Coastal Engineering)*, 77(2), I_313–I_318 (in Japanese). https://www.jstage.jst.go.jp/article/kaigan/77/2/77_I_313/_article
[^stolle19]: Stolle, J. (2019): *Debris Hazard Assessment in Extreme Flooding Events*. PhD thesis, University of Ottawa. doi:10.20381/ruor-23864 (the spread of the model containers is in chapter 3)
[^goto82]: Goto, C. et al. (1982): [Motion of timber carried by a tsunami] (in Japanese). *Proceedings of the 29th Japanese Conference on Coastal Engineering*, 491–495.
[^hashimoto10]: Hashimoto, T., Koshimura, S., Kobayashi, E., Fujii, N. and Takao, M. (2010): Development of hazard map in waterfront area by ship drifting and grounding model in tsunami. *Journal of JSCE, Ser. B2 (Coastal Engineering)*, 66(1), 236–240 (in Japanese). https://www.jstage.jst.go.jp/article/kaigan/66/1/66_1_236/_article
[^suga12]: Suga, Y., Koshimura, S. and Kobayashi, E. (2012): Analysis of large ship drifting motion by the 2011 Tohoku earthquake tsunami in Kesennuma Harbor, Miyagi Prefecture. *Journal of JSCE, Ser. B2 (Coastal Engineering)*, 68(2), I_251–I_255 (in Japanese). https://www.jstage.jst.go.jp/article/kaigan/68/2/68_I_251/_article
[^kihara13]: Kihara, N., Matsuyama, M. and Fujii, N. (2013): A probabilistic approach for debris impact risk with numerical simulations of debris behaviors. *Journal of JSCE, Ser. B2 (Coastal Engineering)*, 69(2), I_341–I_345 (in Japanese). https://www.jstage.jst.go.jp/article/kaigan/69/2/69_I_341/_article (the means and standard deviations of the drag and inertia coefficients are assumed from the range in the experiments of Mizutani et al. 2006)
[^kihara20]: Kihara, N. and Kaida, H. (2020): Applicability of tracking simulations for probabilistic assessment of floating debris collision in tsunami inundation flow. *Coastal Engineering Journal*, 62(1), 69–84. doi:10.1080/21664250.2019.1706221 (from the abstract; the full text has not been checked)
[^shigihara16]: Shigihara, Y., Heo, S. and Tada, T. (2016): Applicability of objects drifting model by tsunami for practical problems. *Journal of JSCE, Ser. B2 (Coastal Engineering)*, 72(2), I_427–I_432 (in Japanese). https://www.jstage.jst.go.jp/article/kaigan/72/2/72_I_427/_article
[^sakuraba16]: Sakuraba, M., Nojima, K. and Kozono, Y. (2016): Development of tsunami drifts damage-forecasting method considering indeterminacy and building effects. *Journal of JSCE, Ser. B2 (Coastal Engineering)*, 72(2), I_445–I_450 (in Japanese). https://www.jstage.jst.go.jp/article/kaigan/72/2/72_I_445/_article
[^tomita16]: Tomita, T. and Chida, Y. (2016): Development of numerical simulation method for debris movement and fire incidence induced by tsunamis. *Journal of JSCE, Ser. B2 (Coastal Engineering)*, 72(2), I_421–I_426 (in Japanese). https://www.jstage.jst.go.jp/article/kaigan/72/2/72_I_421/_article
[^matsutomi06]: Matsutomi, H. et al. (2006): [Experiments on the lateral diffusion and the advective dispersion of logs: probability of impact of several logs] (in Japanese). *Proceedings of Coastal Engineering, JSCE*, 53, 186–190.
[^braudrick97]: Braudrick, C. A., Grant, G. E., Ishikawa, Y. and Ikeda, H. (1997): Dynamics of wood transport in streams: a flume experiment. *Earth Surface Processes and Landforms*, 22(7), 669–683. https://andrewsforest.oregonstate.edu/pubs/pdf/pub2197.pdf
[^breivik08]: Breivik, Ø. and Allen, A. A. (2008): An operational search and rescue model for the Norwegian Sea and the North Sea. *Journal of Marine Systems*, 69(1–2), 99–113. doi:10.1016/j.jmarsys.2007.02.010 (https://arxiv.org/abs/1111.1102)
[^dagestad18]: Dagestad, K.-F., Röhrs, J., Breivik, Ø. and Ådlandsvik, B. (2018): OpenDrift v1.0: a generic framework for trajectory modelling. *Geoscientific Model Development*, 11, 1405–1420. doi:10.5194/gmd-11-1405-2018
[^persi21]: Persi, E., Petaccia, G., Sibilla, S., Bentivoglio, R. and Armanini, A. (2021): A one-way coupled hydrodynamic advection-diffusion model to simulate congested large wood transport. *Hydrology*, 8(1), 21. doi:10.3390/hydrology8010021 (https://www.mdpi.com/2306-5338/8/1/21)
[^devuyst21]: De Vuyst, F. (2021): Efficient solvers for shallow-water Saint-Venant equations and debris transportation-deposition models. arXiv:2102.07457. https://arxiv.org/abs/2102.07457
[^lanca25]: Lanča, L., Jakac, K., Calinon, S. and Ivić, S. (2025): Ergodic exploration of dynamic distribution. arXiv:2503.11235. https://arxiv.org/abs/2503.11235
[^takabatake21]: Takabatake, T., Stolle, J., Hiraishi, K., Kihara, N., Nojima, K., Shigihara, Y., Arikawa, T. and Nistor, I. (2021): Inter-Model Comparison for Tsunami Debris Simulation. *J. Disaster Res.*, 16(7), 1030–1044. doi:10.20965/jdr.2021.p1030 (what this page cites is from the abstract)
[^nistor17]: Nistor, I., Goseberg, N. and Stolle, J. (2017): Tsunami-Driven Debris Motion and Loads: A Critical Review. *Front. Built Environ.*, 3:2. doi:10.3389/fbuil.2017.00002 (review of the motion and the loads of tsunami debris)
[^jwgfvr]: WWRP/WGNE Joint Working Group on Forecast Verification Research: *Forecast verification – methods, issues and FAQ*. https://www.cawcr.gov.au/projects/verification/ (explains skill and the logarithmic scoring rule)
